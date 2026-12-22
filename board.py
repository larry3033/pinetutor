"""MaixPy v4 adapter for PineTutor. No device access at import time."""

import io
import os
import time
import wave
from pathlib import Path

import numpy as np


class Board:
    def __init__(self):
        from maix import app, camera, display, image, touchscreen

        self._app, self._image = app, image
        self._cam = self._screen = self._touch = self._hand = None
        self._pressed = False
        try:
            self._cam = camera.Camera(640, 480, image.Format.FMT_RGB888)
            self._screen = display.Display()
            self._touch = touchscreen.TouchScreen()
        except Exception:
            self.close()
            raise

    def read(self):
        frame = self._cam.read()
        if frame is None:
            raise RuntimeError("松果 CAM 未获取到摄像头画面")
        bgr = self._image.image2cv(frame, ensure_bgr=True, copy=True)
        if bgr.shape != (480, 640, 3) or bgr.dtype != np.uint8:
            raise RuntimeError(f"摄像头输出异常：{bgr.shape} {bgr.dtype}")
        return bgr

    def _to_image(self, bgr):
        return self._image.cv2image(np.ascontiguousarray(bgr), bgr=True, copy=True)

    def show(self, bgr):
        self._screen.show(self._to_image(bgr))

    def touch(self):
        x, y, down = self._touch.read()
        new = down and not self._pressed
        self._pressed = bool(down)
        if new and 0 <= x < 640 and 0 <= y < 480:
            return int(x), int(y)
        return None

    @staticmethod
    def _load_hand():
        custom = os.getenv("PINETUTOR_HAND_MODEL")
        paths = (
            [Path(custom)]
            if custom
            else [
                Path("/root/models/hand_landmarks.mud"),
                Path("/root/models/hand_landmarks_bf16.mud"),
            ]
        )
        path = next((p for p in paths if p.is_file()), None)
        if path is None:
            raise RuntimeError(
                "缺少 MaixCAM2 手部模型："
                + " 或 ".join(map(str, paths))
                + "；可设置 PINETUTOR_HAND_MODEL 指向配套 .mud"
            )
        try:
            from maix import nn

            return nn.HandLandmarks(model=str(path))
        except Exception as exc:
            raise RuntimeError(
                f"手部模型加载失败：{path}，请检查固件和配套权重：{exc}"
            ) from exc

    def point(self, bgr):
        if self._hand is None:
            self._hand = self._load_hand()
        img = self._to_image(bgr)
        fmt = self._hand.input_format()
        if img.format() != fmt:
            img = img.to_format(fmt)
        hands = self._hand.detect(
            img, conf_th=0.7, iou_th=0.45, conf_th2=0.8, landmarks_rel=False
        )
        # Four bounding corners (xy), then 21 xyz triples. Index finger tip = 8.
        offset = 4 * 2 + 8 * 3
        for hand in sorted(hands, key=lambda obj: obj.score, reverse=True):
            points = hand.points
            if len(points) < offset + 2:
                continue
            x, y = points[offset], points[offset + 1]
            if 0 <= x < bgr.shape[1] and 0 <= y < bgr.shape[0]:
                return int(x), int(y)
        return None

    def record(self, seconds):
        from maix import audio

        if not 0.1 <= seconds <= 60:
            raise ValueError("录音时长应在 0.1 至 60 秒之间")
        recorder = audio.Recorder(sample_rate=16000, channel=1, block=True)
        try:
            pcm = bytes(recorder.record(round(seconds * 1000)))
        finally:
            recorder.finish()
        if not pcm or len(pcm) % 2:
            raise RuntimeError("麦克风未返回有效的 PCM16 数据")
        buf = io.BytesIO()
        with wave.open(buf, "wb") as out:
            out.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            out.writeframes(pcm)
        return buf.getvalue()

    def play(self, wav_bytes):
        from maix import audio, err

        with wave.open(io.BytesIO(wav_bytes), "rb") as src:
            channels, width, rate, count = src.getparams()[:4]
            if channels not in (1, 2) or width != 2 or not 8000 <= rate <= 96000:
                raise ValueError("仅支持 8–96 kHz 单声道或双声道 PCM16 WAV")
            pcm = src.readframes(count)
        if not pcm or len(pcm) % (channels * 2):
            raise ValueError("音频数据为空或帧不完整")
        # Use the documented 48 kHz mono output even for 24 kHz TTS responses.
        samples = np.frombuffer(pcm, dtype="<i2")
        if channels == 2:
            samples = samples.reshape(-1, 2).mean(axis=1)
        if rate != 48000:
            positions = np.arange(round(len(samples) * 48000 / rate)) * (rate / 48000)
            samples = np.interp(positions, np.arange(len(samples)), samples)
        player = audio.Player(sample_rate=48000, channel=1, block=True)
        deadline = time.monotonic() + len(samples) / 48000 + 0.1
        result = player.play(samples.astype("<i2", copy=False).tobytes())
        if result != err.Err.ERR_NONE:
            raise RuntimeError(f"音频播放失败：{result}")
        # MaixCAM2 does not support get_remaining_frames(). Keep Player alive.
        while not self.exiting() and time.monotonic() < deadline:
            time.sleep(0.02)

    def exiting(self):
        return self._cam is None or bool(self._app.need_exit())

    def close(self):
        self._hand = None
        for name in ("_touch", "_screen", "_cam"):
            device = getattr(self, name)
            setattr(self, name, None)
            close = getattr(device, "close", None)
            if callable(close):
                close()
