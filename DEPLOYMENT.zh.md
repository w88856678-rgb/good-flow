# Good-flow 内网部署安装包

本包包含已完成 Good-flow 品牌修改的完整应用源码，基于 MoneyPrinterTurbo 1.3.7。

**请先阅读：这是完整源码安装包，不是预装依赖的离线 Docker 镜像。** 源码、字体、配乐、依赖锁文件和部署脚本已包含；Docker/Python、系统软件包和 Python 第三方依赖不在压缩包中。联网构建或通过企业镜像源构建一次后，可导出镜像，搬入完全断网的内网安装。下面分别说明。

## 1. 包含内容

- Good-flow 中文 WebUI、API、CLI，以及原项目 Agent 调用资料。
- 原有视频生成流程、字体和背景音乐资源。
- `pyproject.toml`、`uv.lock`、完整带哈希的 `requirements.lock.txt`。
- 新的 `Dockerfile.goodflow`、`compose.goodflow.yml` 和启动/停止/离线镜像导出脚本。
- 不带密钥的配置模板 `config.example.toml`，不包含任何实际 config.toml、.env、日志或生成视频。
- 原始 `LICENSE`、上游说明 `README.upstream.md`、文件校验清单。

## 2. Docker 部署（建议）

目标机器安装好企业允许的 Docker Engine 与 Docker Compose v2。解压后进入 Good-flow 目录：

```bash
bash scripts/goodflow-init.sh
```

这一步只在缺失时创建 `config.toml`、`.env` 和 `storage/`，不会覆盖已有配置。

编辑 `.env`，将 `GOODFLOW_BIND_IP` 改成服务器的**内网 IP**。默认 `127.0.0.1` 仅本机可访问；服务器无对应 IP 会导致端口绑定失败。然后执行：

```bash
bash scripts/goodflow-start.sh
```

同一内网的同事访问 `http://服务器内网IP:8501`。管理员根据网络规则放通内网访问，并在页面右上角“设置”配置模型、素材和配音服务。默认中文界面、晓晓配音；API Key 均为空，需要在目标环境重新填写。

首次构建会下载 Python 基础镜像、Debian 软件包和 Python 依赖。企业有镜像源时可在 `.env` 中设置 `GOODFLOW_PYTHON_IMAGE` 与 `GOODFLOW_PIP_INDEX_URL`；Debian 软件源可由运维在 Dockerfile.goodflow 中改为企业源。企业 CA 需按内部规范安装进镜像，默认保留 TLS 校验。

**请使用本包新增的 compose.goodflow.yml。** 原项目的 docker-compose.release.yml 会拉取原版官方镜像，并不包含本地 Good-flow 修改。

查看状态、日志、停止和重启：

```bash
docker compose -f compose.goodflow.yml ps
docker compose -f compose.goodflow.yml logs --tail=100 webui
bash scripts/goodflow-stop.sh
bash scripts/goodflow-start.sh --offline
```

`--offline` 表示不构建、不拉取镜像；本地须已经有 `good-flow:1.3.7` 镜像。

## 3. 完全断网的内网：先在联网构建机导出镜像

本包尚未包含预构建镜像。本机没有 Docker，未执行 Linux 镜像构建测试。请在具备 Docker Buildx 的联网构建机或企业 CI 上执行：

```bash
# 根据最终服务器架构二选一；默认 amd64
bash scripts/goodflow-export-image.sh linux/amd64
# ARM64 目标使用：bash scripts/goodflow-export-image.sh linux/arm64
```

导出结果为 `offline/good-flow-1.3.7-amd64.image.tar.gz` 及校验文件。将它们与本源码包一起送入内网后：

```bash
sha256sum -c offline/good-flow-1.3.7-amd64.image.tar.gz.sha256
docker load -i offline/good-flow-1.3.7-amd64.image.tar.gz
bash scripts/goodflow-init.sh
# 编辑 .env 绑定内网 IP，编辑 config.toml 接入内网服务
bash scripts/goodflow-start.sh --offline
```

导出时的镜像源覆盖读取环境变量；如需自定义，请用 `export GOODFLOW_PYTHON_IMAGE=...`、`export GOODFLOW_PIP_INDEX_URL=...` 后运行导出脚本。

**离线安装不等于离线 AI 服务。** 默认 Edge TTS、云端模型、Pexels 等服务需要网络。完全断网时需配置可达的内网模型接口/本地模型、内网 TTS，或上传自备文案、素材和音频。Whisper 权重并未附带，使用 Whisper 需要另行准备模型；默认 Edge 字幕方式不自动下载 Whisper。图生/文生视频服务也需要相应可用接口。

## 4. 可选：API / 自动化接入

先在 `config.toml` 的 `[app]` 中设置一个自行生成的非空 `api_key`，需要其他内网机器调用时修改 `.env` 的 `GOODFLOW_API_BIND_IP`，然后：

```bash
docker compose -f compose.goodflow.yml --profile api up -d --no-build --pull never api
```

文档：`http://服务器内网IP:8080/docs`。业务请求与成片文件读取携带 `x-api-key` 请求头。若使用内网反向代理，可配置 `[app].endpoint` 为代理提供的访问地址。

WebUI 与 API 是独立进程，默认任务状态不跨进程共享。需要跨实例共享时由运维接入受控的 Redis，并按原项目配置启用。不要假设两个入口的任务列表会自动一致。

## 5. 可选：不用 Docker

macOS / Linux：安装企业允许的 uv 及 FFmpeg 后执行：

```bash
bash scripts/goodflow-install-python.sh
bash webui.sh
# 内网访问：MPT_WEBUI_HOST=服务器内网IP bash webui.sh
```

Windows：使用 Python 3.11 与 FFmpeg，创建虚拟环境并通过 `python -m pip install --require-hashes -r requirements.lock.txt` 安装依赖，随后在项目根目录运行 `webui.bat`。此包不是 Windows 免安装启动包。

`config.toml` 的 `ffmpeg_path` 可填写目标系统上的 FFmpeg 路径；Docker 默认使用容器里的 `/usr/bin/ffmpeg`。本包不含开发机的 macOS 虚拟环境或绝对路径。

## 6. 配置、数据与访问范围

`config.toml` 保存服务配置，`storage/` 保存任务与素材，升级前保留这两处。旧版 Docker 及企业容器平台可按 compose 文件内容自行映射持久化卷。

本版本延续原项目的**共享工作台**模式，没有新增企业 SSO、多租户隔离或用户权限系统；能进入 WebUI 的人可以使用同一工作台与设置。按企业需要在入口接入内网网关/SSO。本包不包含此前仅初始化、尚未完成的 Sites 网站项目。

## 7. 品牌、许可与验证范围

日常界面、浏览器标题显示 Good-flow；页面底部“关于 → 开源致谢与许可证”可查看上游署名和完整 MIT 许可证。源码版权和原作者声明保持原样。

当前验证：源码文件校验、配置模板解析、脚本语法、Good-flow 品牌标识，以及开发机上的核心模块、中文渲染和视频编码。**未在腾讯内网执行部署，未实测 Linux Docker 镜像和云端端到端出片。**

上游项目：https://github.com/harry0703/MoneyPrinterTurbo

核对文件完整性（在 Good-flow 目录执行）：

```bash
sha256sum -c FILES.sha256
```
