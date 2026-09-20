# Good-flow

轻量、清晰的 AI 视频创作工作台。输入主题或自己的文案，配置素材、配音与字幕，通过完整应用生成短视频。

**[打开在线交互预览](https://w88856678-rgb.github.io/good-flow/) · [下载安装包](https://github.com/w88856678-rgb/good-flow/releases/latest) · [部署说明](DEPLOYMENT.zh.md)**

![Good-flow 工作台](docs/good-flow-studio.png)

## 新界面

- 左侧集中编辑主题与文案，右侧按「画面 / 声音 / 字幕」组织参数。
- 统一浅色画布、卡片、间距与蓝色操作按钮；保留完整应用的生成、设置及任务管理。
- 公开预览支持手机访问、样式预览、预置示例、参数调整和 JSON 创作方案导出。

## 洛阳内置示例

点击公开预览中的「载入示例」，自动填入“为什么是洛阳”的主题、整理文案、横屏画面、字幕及建议配音参数，同时打开用户提供的约58秒参考片。查看13段分镜，可下载画面提示词及分析依据。

播放器播放的是现成参考视频；编辑参数不会实时修改该视频。源视频的分辨率、帧率和时长为实测，字体/音色/混音为近似建议。原配音服务、配乐曲目、生成模型均无法从成片可靠还原。

示例默认选择自备分镜素材，此时导出的是含 `suggested_params` 与参考分镜的制作方案，**不可直接传入 `--batch-file`**。需要先制作分镜素材，并在完整应用配置后再生成。切换到在线图库时，仍可导出原有 CLI 任务 JSON。

完整分析：[洛阳示例说明](preview/examples/luoyang/README.md)。参考视频为用户提供的媒体，保留原内容；代码的 MIT 许可证不代表授予该视频额外的媒体使用权。

## 在线预览与完整应用

GitHub Pages 提供静态交互预览，可以编辑文案、选择本地图片试排字幕和导出创作方案。图片只在浏览器本地处理。

**公开网页尚未接入在线 AI 写稿、配音或视频合成。** 完整 Python 应用支持这些能力，需要自行部署并配置可用的模型、素材和语音服务。此版本不提供多租户账号隔离。

## 快速启动完整应用

安装 Python 3.11、uv 和 FFmpeg 后，在项目根目录执行：

```bash
bash scripts/goodflow-install-python.sh
bash webui.sh
```

打开 `http://127.0.0.1:8501`，在设置中填写服务配置。密钥只保存在自己的部署环境，切勿提交 `config.toml` 或 `.env`。

也可使用 Docker：

```bash
bash scripts/goodflow-init.sh
# 编辑 config.toml；按部署网络设置 .env
bash scripts/goodflow-start.sh
```

腾讯内网、离线镜像制作及 API 部署见 [部署说明](DEPLOYMENT.zh.md)。发行包包含完整源码、字体、背景音乐与依赖锁定文件，**不包含预构建 Docker 镜像、Python 依赖安装包或服务密钥**。

在线预览导出的 JSON 可用于 CLI：

```bash
uv run python cli.py --batch-file /path/to/good-flow-tasks.json
```

运行预览开发服务器：`python -m http.server 8765 --directory preview`。

## 来源与许可

基于 [MoneyPrinterTurbo](https://github.com/harry0703/MoneyPrinterTurbo) 1.3.7，参考提交 `cf5a3aedad1741d012152d355aa909d224fc4557`。本仓库增加 Good-flow 品牌、UI 整理、静态预览及部署打包文件。上游文档保留在 [README.upstream.md](README.upstream.md)。

遵循 [MIT License](LICENSE)，原作者 Copyright (c) 2024 Harry 及完整许可证保留。界面底部可查看开源致谢。

## 验证范围

已检查 Python/JavaScript 语法，验证工作台加载、公开预览桌面与手机布局、参数切换、导出反馈和导出参数兼容性。未在腾讯内网实机部署，未验证 Linux Docker 镜像构建及云端端到端出片。
