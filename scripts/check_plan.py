"""Offline structural check for plans exported by the browser preview."""
import argparse
import json
import math
from pathlib import Path
import sys


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def positive(value):
    return type(value) in (int, float) and 0 < value < math.inf


def check_task(task, where, errors, storyboard=False):
    if not isinstance(task, dict):
        errors.append(f"{where}应为对象")
        return
    if not any(nonempty(task.get(key)) for key in ("video_subject", "video_script")):
        errors.append(f"{where}缺少主题或文案")
    if task.get("video_aspect", "9:16") not in ("16:9", "9:16", "1:1"):
        errors.append(f"{where}画幅无效")
    if not positive(task.get("video_clip_duration", 5)):
        errors.append(f"{where}片段时长须为正数")
    source = task.get("video_source", "pexels")
    if storyboard:
        if source != "local":
            errors.append(f"{where}应使用本地素材模式")
    elif source == "local":
        clips = task.get("video_materials")
        if not isinstance(clips, list) or not clips:
            errors.append(f"{where}缺少本地素材清单")
        else:
            for i, clip in enumerate(clips, 1):
                if not isinstance(clip, dict) or not nonempty(clip.get("url")):
                    errors.append(f"{where}的素材 {i} 缺少地址")
    elif source not in ("pexels", "pixabay", "coverr"):
        errors.append(f"{where}的来源超出网页预览检查范围")


def check(data):
    errors = []
    if isinstance(data, list):
        if not 1 <= len(data) <= 100:
            return "批量任务", ["任务数组应包含 1 至 100 条记录"]
        for i, task in enumerate(data, 1):
            check_task(task, f"任务 {i} ", errors)
        return "批量任务", errors
    if not isinstance(data, dict) or data.get("format") != "good-flow-storyboard-plan-v1":
        return "未知格式", ["只接受网页导出的任务数组或 v1 分镜方案"]
    if data.get("executable_cli_task") is not False:
        errors.append("分镜方案的 executable_cli_task 应为 false")
    check_task(data.get("suggested_params"), "建议参数", errors, storyboard=True)
    ref = data.get("reference")
    if ref is not None:
        shots = ref.get("shots") if isinstance(ref, dict) else None
        if not isinstance(shots, list) or not shots:
            errors.append("参考方案缺少分镜列表")
        else:
            for i, shot in enumerate(shots, 1):
                if not isinstance(shot, dict):
                    errors.append(f"分镜 {i} 应为对象")
                    continue
                start, end = shot.get("start"), shot.get("end")
                if not positive(end) or type(start) not in (int, float) or not 0 <= start < end:
                    errors.append(f"分镜 {i} 起止时间无效")
                if not any(nonempty(shot.get(key)) for key in ("prompt", "visual")):
                    errors.append(f"分镜 {i} 缺少画面说明")
    return "分镜方案", errors


class PlanError(ValueError):
    """Safe to display: never include paths, source strings or arbitrary field names."""


def unique_fields(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise PlanError("JSON 有重复字段，无法判断应使用哪个值")
        result[key] = value
    return result


def number(value):
    numeric = float(value)
    if not math.isfinite(numeric):
        raise PlanError("JSON 中存在无效的非有限数值")
    return numeric


def load_plan(path):
    # Bound the read before decoding. Storyboards can be larger than batch manifests.
    limit = 8 * 1024 * 1024
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise PlanError("方案超过 8 MB 检查上限")
    try:
        text = raw.decode("utf-8-sig")
        if text.lstrip().startswith("[") and len(raw) > 1024 * 1024:
            raise PlanError("任务文件超过批处理的 1 MB 限制")
        return json.loads(text, parse_constant=number, parse_float=number,
                          object_pairs_hook=unique_fields)
    except json.JSONDecodeError as error:
        raise PlanError(f"JSON 格式错误，第 {error.lineno} 行第 {error.colno} 列") from None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    path = parser.parse_args().path
    try:
        data = load_plan(path)
    except PlanError as error:
        print(error, file=sys.stderr)
        return 2
    except (OSError, ValueError, RecursionError):
        print("无法读取 UTF-8 JSON 文件", file=sys.stderr)
        return 2
    kind, errors = check(data)
    print(kind)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        return 1
    if kind == "分镜方案":
        print("结构检查通过。请先备齐本地素材，不能直接用于 --batch-file。")
        return 3
    print(f"{len(data)} 项任务通过基础结构检查，仍需完整应用验证配置和素材。")
    return 0


if __name__ == "__main__":
    sys.exit(main())
