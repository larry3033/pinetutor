"""Offline transport and model-output contract tests."""

import base64
import io
import json
import os
import unittest
import wave
from unittest.mock import patch
from urllib.error import HTTPError

from cloud import Cloud, CloudError


def wav():
    buf = io.BytesIO()
    with wave.open(buf, "wb") as audio:
        audio.setparams((1, 2, 16000, 0, "NONE", "NONE"))
        audio.writeframes(bytes(320))
    return buf.getvalue()


class TestCloud(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {"MODELBEST_API_KEY": "fake"}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        http = patch("cloud.urlopen")
        self.open = http.start()
        self.addCleanup(http.stop)
        self.cloud = Cloud()

    def reply(self, data, mime="application/json"):
        response = io.BytesIO(data)
        response.headers = {"Content-Type": mime}
        self.open.return_value = response

    def chat(self, content):
        self.reply(
            json.dumps({"choices": [{"message": {"content": content}}]}).encode()
        )

    def test_selection(self):
        self.chat('```json\n[{"answer":0,"uncertain":false}]\n```')
        rows = self.cloud.recognize(b"abc", (0, 0.75))
        self.assertEqual(
            rows,
            [
                {
                    "question": "",
                    "answer": "0",
                    "steps": [],
                    "topic": "未分类",
                    "uncertain": False,
                }
            ],
        )
        req = self.open.call_args.args[0]
        self.assertEqual(req.full_url, "https://api.modelbest.cn/v1/chat/completions")
        self.assertEqual(req.get_header("Authorization"), "Bearer fake")
        image, prompt = json.loads(req.data)["messages"][0]["content"]
        self.assertEqual(image["image_url"]["url"], "data:image/jpeg;base64,YWJj")
        self.assertIn("75.0%", prompt["text"])

    def test_many_rows_and_uncertainty(self):
        self.chat(
            '[{"question":"2x=4","steps":["x=2"]},{"question":"3+4","uncertain":"false"}]'
        )
        rows = self.cloud.recognize(b"abc")
        self.assertEqual(rows[0]["steps"], ["x=2"])
        self.assertTrue(all(row["uncertain"] for row in rows))

    def test_invalid_output_never_graded(self):
        for text in (
            "",
            "not json",
            "{}",
            "[{}]",
            '[{"steps":"x=4"}]',
            '[{"answer":2},{"answer":3}]',
        ):
            self.chat(text)
            with self.assertRaises(CloudError):
                self.cloud.recognize(b"abc", (0.5, 0.5))

    def test_teach(self):
        for mode in ("讲解", "换种方法", "提示", "错因", "为什么要退位？"):
            self.chat(" 先看个位。 ")
            history = [{"role": "assistant", "content": "上次讲解"}]
            self.assertEqual(
                self.cloud.teach("82-36", "56", "退位", mode, history), "先看个位。"
            )
            messages = json.loads(self.open.call_args.args[0].data)["messages"]
            self.assertEqual(messages[1], history[0])
            self.assertIn("退位", messages[-1]["content"])
        self.assertIn(mode, messages[-1]["content"])

    def test_speech(self):
        audio = wav()
        self.reply(audio, "audio/wav")
        self.assertEqual(self.cloud.speak("你好"), audio)
        self.assertEqual(
            json.loads(self.open.call_args.args[0].data)["response_format"], "wav"
        )
        chunks = [
            b'data: {"audio":"' + base64.b64encode(part) + b'"}\n'
            for part in (audio[:7], audio[7:])
        ]
        self.reply(
            b"".join(chunks) + b"data: [DONE]\ndata: invalid", "text/event-stream"
        )
        self.assertEqual(self.cloud.speak("你好"), audio)
        self.reply(b"not wav")
        with self.assertRaises(CloudError):
            self.cloud.speak("你好")

    def test_asr_explicit_endpoint(self):
        with self.assertRaises(CloudError):
            self.cloud.listen(wav())
        self.open.assert_not_called()
        os.environ.update(
            PINE_ASR_BASE_URL="https://asr.example/v1/", PINE_ASR_MODEL="mock-model"
        )
        self.reply(b'{"text":"hello"}')
        self.assertEqual(Cloud().listen(wav()), "hello")
        req = self.open.call_args.args[0]
        self.assertIsNone(req.get_header("Authorization"))
        self.assertEqual(req.full_url, "https://asr.example/v1/audio/transcriptions")
        self.assertIn(wav(), req.data)
        self.assertIn(b"mock-model", req.data)

    def test_missing_key_and_http_error(self):
        del os.environ["MODELBEST_API_KEY"]
        with self.assertRaises(CloudError):
            Cloud().teach("2+3")
        self.open.assert_not_called()
        self.open.side_effect = HTTPError("", 429, "fake", {}, None)
        with self.assertRaisesRegex(CloudError, "429") as ctx:
            self.cloud.teach("2+3")
        self.assertNotIn("fake", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
