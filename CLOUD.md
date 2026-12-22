# PineTutor 云端配置

本适配器只用 Python 标准库，使用公开的 ModelBest 平台 API，不会自动读取松果 CAM 的绑定信息。平台项目密钥、可用模型、积分与板端赠送额度是否互通，须按当前账号核实。未配置语音转写时仍可用拍照识别、讲解和语音合成。没有默认录音上传目的地。

## 先验证讲题，再验证手写和语音

在启动程序的同一个进程环境中设置 `MODELBEST_API_KEY`（[平台控制台](https://platform.modelbest.cn/) 创建）。不要写进源码、截图或仓库。Linux/Bash 手动调试可用：

```bash
read -rs -p 'ModelBest API Key: ' MODELBEST_API_KEY; echo
export MODELBEST_API_KEY
python3 -c "from cloud import Cloud; print(Cloud().teach('82-36', '56', mode='提示'))"
```

在板端由图形启动器运行时，上述 shell 环境不会自动传递，请在该启动器所用的运行环境中单独配置。修改后重启应用。下列调用会联网，可能计费。请先用不含个人信息的自制样张；上传未成年人作业、录音前应获得监护人同意。

```python
from pathlib import Path
from cloud import Cloud

c = Cloud()
# 一张清晰 JPEG，手写 82-36=56。确认返回的是实际书写的 56 而非正确答案。
print(c.recognize(Path("sample.jpg").read_bytes()))
wav = c.speak("先检查个位，个位不够减怎么办？")
print("WAV 字节数", len(wav))
```

## 接口与环境变量

| 环境变量 | 默认值与用途 |
|---|---|
| `MODELBEST_API_KEY` | 必填。识题、讲解、合成共用的 Bearer 密钥。 |
| `PINE_BASE_URL` | `https://api.modelbest.cn/v1`，替换为自建兼容网关时也要换用该网关的密钥。不要附加接口路径。 |
| `PINE_VISION_MODEL` | `MiniCPM-V-4.7-35B-A3B`，也可按权限选择 `MiniCPM-V-4.7-1B`。 |
| `PINE_TEACH_MODEL` | 默认同视觉模型；支持文本聊天的模型 ID。 |
| `PINE_TTS_MODEL` | `VoxCPM2`；`PINE_TTS_VOICE` 可按服务文档指定，默认省略 `voice`。 |
| `PINE_ASR_BASE_URL`、`PINE_ASR_MODEL` | 可选，必须同时设置，转写服务的 API 基址（含版本）和模型 ID。 |
| `PINE_ASR_API_KEY` | 转写服务独立密钥，未设置时不发认证头，不会转发平台密钥。 |

仅连接 HTTPS 或本机回环 HTTP。同步请求的连接与读取超时为 60 秒，应放在后台线程；`CloudError` 可供 UI 提示，不自动切换到模拟结果。

- `recognize(jpeg_bytes, focus=None)`：`POST /chat/completions`，将**整个传入 JPEG** 作为 data URL 发送。`focus=(x,y)` 是原图以左上角为原点的 0–1 比例坐标，只用于提示模型选题，不会裁剪。请先裁去姓名等无关内容。返回 `[{"question":"82-36","answer":"56","steps":[],"uncertain":false,"topic":"退位减法"}]`；只有答案时 `question` 为空；空白图可返回 `[]`。`uncertain=true` 要求复核，模型也可能误读，不能只凭识别结果断言错因。
- `teach(question, answer='', hint='', mode='讲解', history=None)`：同一聊天接口，发送题目、学生作答、参考信息及最近最多 8 条历史角色文本。`mode` 可为提示、讲解、换种方法、错因或追问原文，返回简体中文文本。
- `speak(text)`：`POST /audio/speech` 请求 WAV，接受 PCM WAV 或 SSE `data: {"audio":"…"}` 的 Base64 分片组成的 WAV。返回字节，不负责扬声器播放。如 HTTP 400/422，核对当前网关的模型、音色和必填参数。
- `listen(wav_bytes)`：未查到开放给普通 MAP 项目的独立 ASR 端点，故不预设。可显式接入支持 `POST /audio/transcriptions` 的服务，按 `multipart/form-data` 发送 `model` 和 `file`，读取 JSON `text`。例如选择 OpenAI 时基址为 `https://api.openai.com/v1`，模型及可用地区按其文档核对。此时录音将发送给该第三方，而非 ModelBest。

HTTP 401/403 检查密钥和权限；404 检查基址版本与模型；429 检查额度或并发。离线运行 `python -B -m unittest -v test_cloud`，不上传照片、不请求真实模型。离线测试不代表板端权限、手写准确率或音频播放已验证。

依据：[ModelBest 接入示例](https://platform.modelbest.cn/) · [官方模型列表](https://platform.modelbest.cn/console/docs/models) · [OpenBMB 快速开始](https://openbmb.cn/docs/guides/quickstart) · [MiniCPM-V 4.7 部署](https://openbmb.cn/docs/models/minicpm-v/minicpm-v-4.7/deploy) · [VoxCPM2 语音接口示例](https://recipes.vllm.ai/openbmb/VoxCPM2) · [转写接口规范](https://developers.openai.com/api/reference/resources/audio/subresources/transcriptions/methods/create)。SSE 兼容分支参考[社区实测](https://findharness.com/zh/plugins/pandaman0759-dsh-tts-voice)，并非平台保证。
