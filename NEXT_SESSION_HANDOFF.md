# PineTutor 松果伴学｜下一会话接手说明

更新时间：2026-12-22

## 当前目标

项目已经完成第一版并部署到一块松果 CAM（MaixCAM2 定制板）。下一会话如果继续工作，应先阅读本文件，再阅读 `README.md`、`BOARD.md`、`CLOUD.md` 和 `投稿表单填写指南_松果伴学.md`。

## 已完成

- 项目名称：松果伴学 PineTutor。
- GitHub：<https://github.com/larry3033/pinetutor>。
- Git 分支：`main`，本地首个提交已完成并推送。
- 系统框架图：`docs/architecture.svg`，已被 `README.md` 和投稿文案引用。
- 投稿材料：`投稿文案_松果伴学.md`、`投稿表单填写指南_松果伴学.md`。
- 桌面模拟器：`python main.py --demo` 或双击 `demo.cmd`。
- 板端应用包：`dist/pinetutor_v1.0.0.zip`（若未随项目移动，请在根目录重新运行 `python build_app.py`）。
- 原厂桌面已经安装“松果伴学”应用，应用 ID 为 `pinetutor`，版本 `1.0.0`。
- 应用可从原厂桌面图标启动，首页有“退出应用”按钮；应用启动和退出实机已验证。
- 设备通过 USB NCM/RNDIS 连接时，板端地址曾为 `10.75.141.1`；本机的虚拟网卡地址可能每次变化，不能写死依赖。
- 板端路径：`/maixapp/apps/pinetutor`；旧开发副本曾在 `/root/PineTutor-c3w0lvoh`。
- 板端 Python 3.13.2、aarch64、OpenCV 4.12.0、NumPy 2.2.6、Pillow 12.0.0、MaixPy v4 均正常。
- 板载摄像头、触摸屏、中文 UI、手部关键点模型、VoxCPM2 音频输出均已做过实机初始化测试。
- ModelBest/MAP 视觉识别和 VoxCPM2 真实调用均已成功。
- 本地测试共 17 项全部通过；测试入口：`python -m unittest discover -v`。

## 当前软件能力

- 拍照讲题：题目识别、提示、分步讲解、错因、换种方法、语音追问入口、同类题。
- 作业批改：识别普通纸面上的题目、答案和步骤；本地数学模块做确定性判分。
- 第一处错误：对可解析的四则运算和一元一次方程步骤做等价性检查。
- 专项练习：进位加法、退位减法、乘法、除法、混合运算、一元一次方程；答对升难度，答错降难度。
- 错题本：SQLite 保存题目、答案、知识点和结果；默认板端数据库位置为 `~/.config/pinetutor/pinetutor.sqlite3`。
- 自动模式：书写变化后静止约 2 秒触发拍摄。
- 指题模式：手指停留后移开触发拍摄；缺少手模型时可触屏降级。

## 重要配置与安全

- API Key 已由用户在板端交互输入，保存在板端 `~/.config/pinetutor/map.key`，没有写入 GitHub 源码。
- 不要在聊天、文档、截图或 Git 中复述 API Key。
- 项目源码通过 `setup_map.py run` 读取板端私有 key；普通源码运行也支持 `MODELBEST_API_KEY` 环境变量。
- 语音转写 ASR 不是 MAP 普通接口默认能力，需要独立配置 `PINE_ASR_BASE_URL`、`PINE_ASR_MODEL`，否则语音追问入口会提示未配置但不会录音上传。
- 实拍前遮挡姓名、学校、人脸等隐私；投稿视频不要出现密钥。

## 已知限制 / 下一步

1. 没有用真实学生长时间作业做准确率评测；当前主要验证基础数学题和测试样例。
2. 视觉模型偶尔会把最终答案重复到题干，`cloud.py` 已增加清理逻辑，但仍需用真实照片继续观察。
3. 原厂 Launcher 占用显示资源；临时手动运行应用时需先 `systemctl stop launcher.service`，结束后再启动。不要把 PineTutor 设为 systemd 自启，否则可能影响 MaixVision/原厂桌面资源释放。
4. 复杂几何证明、严重潦草/遮挡内容不应承诺自动判分。
5. 投稿表单尚未提交。用户需要自己确认姓名、联系方式、身份、是否同意官方传播、演示视频以及个人信息授权。
6. 表单主题应选：`S2 专属主题：智能硬件赛道`。
7. 模型建议选：MiniCPM-V 多模态系列、MiniCPM 文本系列、VoxCPM 语音系列。
8. 投稿应使用 GitHub 地址：`https://github.com/larry3033/pinetutor`。

## 实机继续连接

1. 确认 USB 线仍连接，Windows 出现 `UsbNcm Host Device` 或 `Remote NDIS Compatible Device`。
2. 查电脑当前虚拟网卡 IPv4；板端通常是对应网段网关地址，例如电脑 `10.75.141.xxx` 时板端常见 `10.75.141.1`。
3. 用 `ssh root@<板端IP>` 登录，用户为 `root`；登录密码由用户掌握，不要写入文档或消息。
4. 登录后优先运行：

```bash
cd /maixapp/apps/pinetutor
python3 -B check_board.py
```

5. 启动完整应用前确认原厂 Launcher 是否占用摄像头/屏幕；优先通过原厂桌面图标启动。

## 文件说明

- `main.py`：程序入口、应用读取板端私有 MAP key、运行循环。
- `tutor.py`：教学状态机、UI、拍照/批改/练习/错题流程。
- `board.py`：MaixPy 摄像头、屏幕、触摸、手部模型、音频适配。
- `cloud.py`：MiniCPM-V、文本讲解、VoxCPM2、可选 ASR 接口。
- `mathcore.py`：安全数学解析、判分、题目生成。
- `learning.py`：SQLite 记录、画面变化检测、指尖停留逻辑。
- `screen.py`：640×480 中文 UI 绘制。
- `simulate.py`：桌面离线模拟器。
- `build_app.py`：生成图标并打包 MaixPy 应用。
- `app.yaml`：应用注册信息，ID `pinetutor`。
- `check_board.py`：板端环境自检。
- `setup_map.py`：交互式输入私有 MAP key；`setup_map.py run` 读取私有 key 启动应用。
- `BOARD.md` / `CLOUD.md`：硬件和云端配置手册。
- `投稿表单填写指南_松果伴学.md`：表单逐项填写建议。

## 不要做的事

- 不要提交任何 API Key、数据库、`dist/*.zip`、`.venv`。
- 不要刷机、恢复出厂、修改 SSH 安全策略或配置 systemd 自启动，除非用户明确要求并确认。
- 不要把“API 连通性测试”当作参赛作品；演示必须展示硬件参与、模型作用、可验证的学习结果和可复现过程。
