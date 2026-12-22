# 松果 CAM 板端适配

目标是 [松果 CAM（MaixCAM2）](https://openbmb.cn/docs/hardware/pineacam/introduction) 自带的 Python 3、MaixPy v4 和 NumPy，横屏 640×480。先退出其他占用摄像头或音频的应用。普通桌面 Python 不能驱动这套硬件。适配器不依赖网络，不上传或保存画面、录音；上层模型调用另计。

## 板上检查

在应用目录运行以下 Python 片段。应显示彩色实时画面，点按屏幕打印一次坐标，长按不重复。用系统退出动作离开；仅在确认周围人同意时测试录音。

```python
from board import Board

b = Board()
try:
    while not b.exiting():
        frame = b.read()
        b.show(frame)
        tap = b.touch()
        if tap is not None:
            print("触点", tap)
            # 分别取消注释测试食指定位、录音回放：
            # print('食指尖', b.point(frame))
            # b.play(b.record(2))
finally:
    b.close()
```

## 接口与兼容性

- `read()` 返回独立的 `uint8` BGR 数组，形状 `(480, 640, 3)`。`show(bgr)` 接收同尺寸画面。`touch()` 仅在按下沿返回屏幕 `(x, y)`，其余返回 `None`；应持续轮询。预览若缩放或裁剪，触点须由上层反算到原图。参考 Sipeed [相机](https://wiki.sipeed.com/maixpy/doc/zh/vision/camera.html)、[图像转换和显示](https://wiki.sipeed.com/maixpy/doc/zh/vision/opencv.html)、[触屏](https://wiki.sipeed.com/maixpy/doc/zh/vision/touchscreen.html)。
- `point(bgr)` 首次调用才初始化 `nn.HandLandmarks`。按 [官方关键点说明](https://wiki.sipeed.com/maixpy/doc/zh/vision/hand_landmarks.html)，固件至少 4.9.3，且需板上实际提供此 API 和 **MaixCAM2 兼容的完整模型包**；不保证定制固件预装。默认依次检查 `/root/models/hand_landmarks.mud`、`/root/models/hand_landmarks_bf16.mud`；自定义路径用环境变量 `PINETUTOR_HAND_MODEL`，并保留描述文件引用的全部权重。缺失或加载失败抛 `RuntimeError`，上层可切换触屏。方法返回最高分有效手的食指尖**原图像素**或 `None`，不判定指向意图、是否接触纸面或停留时长。以单只手测试，画面应包括手掌。
- `record(seconds)` 同步录制 0.1–60 秒，返回单声道 16 kHz PCM16 WAV 字节。`play(wav_bytes)` 接收未压缩 PCM16 WAV（单/双声道，8–96 kHz），转至 48 kHz 单声道后播放。两者都阻塞，建议在同一音频工作线程串行使用。MaixCAM2 不支持通过 `get_remaining_frames()` 确认扬声器排空，因此播放结束按音频时长估算。参见 [录音](https://wiki.sipeed.com/maixpy/doc/zh/audio/record.html)、[播放](https://wiki.sipeed.com/maixpy/doc/zh/audio/play.html)、[音频 API](https://wiki.sipeed.com/maixpy/api/maix/audio.html)。
- `exiting()` 查询系统退出标志；退出时在 `finally` 中调用 `close()` 释放资源。请在目标固件上验证触点方向、镜头朝向、音量、手部模型和采样率，不能以桌面模拟代替实机验收。
