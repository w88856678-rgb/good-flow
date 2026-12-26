# 批处理前检查分镜和任务

在仓库根目录运行以下命令。两份示例只含文字，检查器和转换器都只需要 Python 标准库。

```sh
python3 scripts/check_plan.py examples/offline/tasks.json --json
python3 scripts/check_plan.py examples/offline/storyboard.json --check-files --json
```

第一条命令返回 0，示例里有一条任务。第二条返回 3，表示分镜有效，两个镜头还需要配上素材。返回 1 时先修正参数或文件问题，返回 2 时先检查输入文件和 JSON 语法。

## 对照分镜和素材

将分镜方案另存为 `story.json`，把有权使用的素材放到同一目录。以下示例假设有两个镜头，且当前目录中已有对应的两个文件。

```sh
python3 scripts/plan_to_batch.py story.json first.mov second.mov --sequential --dry-run
python3 scripts/plan_to_batch.py story.json first.mov second.mov --sequential -o tasks.json
python3 scripts/check_plan.py tasks.json --check-files --json
```

- 第一条只做预检。若提示分镜 2 与前段重叠，先对照第二个镜头的起点与第一个镜头的终点。素材数量不符时逐个核对顺序，单靠总数无法确定缺少哪个镜头。
- 第二条生成单个输出版本的顺序拼接任务，已有文件不会被覆盖。若建议参数中已有素材列表，先保留原稿，核实要用的素材后再从空列表的副本转换。
- 通过符号链接打开方案时，素材、自备音频和输出任务都以方案原文件所在目录为准。请显式指定该目录下的输出路径。检查文件时也可以直接对分镜使用 `--check-files` 核对已指定的自备音频。

文件检查不解码音视频。完整应用仍需核对素材格式、时长和服务配置。

## 在 JSONL 文件中定位问题

每个非空行写一个任务对象。若检查器提示“JSONL 第 4 行，任务 2 的素材 1 文件不存在”，应打开文件的第 4 行，核对该行 `video_materials` 列表的第一项。空行参与行号计算。文案中的 Unicode 分隔符会保留在原字符串中，文案里的普通换行请写成 JSON 转义序列 `\n`。

同一对象内的键名必须唯一，包括嵌套的素材对象。遇到重名字段，请核对并保留正确的值。批处理入口也会拒绝非有限数值，包括超出浮点范围的指数。修正后可先用 `python3 scripts/check_plan.py tasks.jsonl --check-files --json` 复查。
