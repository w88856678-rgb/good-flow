"""Offline structural check for plans exported by the browser preview."""
import argparse
import io
import json
import math
import re
from pathlib import Path
import sys


# This checker also runs without the application, its dependencies or its config.
# A test compares these keys with the batch model without importing the model.
TASK_FIELDS = frozenset("""
    video_subject video_script video_terms video_aspect video_fit_mode video_concat_mode
    video_transition_mode video_clip_duration video_clip_speed match_materials_to_script
    video_count video_source video_materials custom_audio_file video_language
    voice_name voice_volume voice_rate bgm_type bgm_file bgm_volume video_music_prompt
    sonilo_bgm_prompt subtitle_enabled subtitle_position subtitle_display_mode
    subtitle_animation custom_position font_name text_fore_color text_background_color
    rounded_subtitle_background font_size stroke_color stroke_width n_threads
    paragraph_number video_script_prompt custom_system_prompt
""".split())
PROMPT_LIMITS = {
    "video_music_prompt": 2000, "sonilo_bgm_prompt": 2000,
    "video_script_prompt": 2000, "custom_system_prompt": 8000,
}


def nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def positive(value):
    return type(value) in (int, float) and 0 < value < math.inf


def check_task(task, where, errors, storyboard=False):
    if not isinstance(task, dict):
        errors.append(f"{where}应为对象")
        return
    unknown = set(task) - TASK_FIELDS
    if unknown:
        # Never echo arbitrary field names. Some files put private text in keys.
        errors.append(f"{where}有 {len(unknown)} 个不支持的任务字段，请核对拼写和文件类型")
    for key, limit in PROMPT_LIMITS.items():
        if key in task and (not isinstance(task[key], str) or len(task[key]) > limit):
            errors.append(f"{where}{key} 应为不超过 {limit} 个字符的文本")
    for key in ("video_subject", "video_script"):
        if key in task and not isinstance(task[key], str):
            errors.append(f"{where}{key} 须为文本")
    if task.get("video_terms") is not None and not isinstance(task["video_terms"], (str, list)):
        errors.append(f"{where}video_terms 须为文本或列表")
    if not any(nonempty(task.get(key)) for key in ("video_subject", "video_script")):
        errors.append(f"{where}缺少主题或文案")
    if task.get("video_aspect", "9:16") not in ("16:9", "9:16", "1:1"):
        errors.append(f"{where}画幅无效")
    for key in ("video_clip_duration", "video_count", "font_size", "n_threads", "paragraph_number"):
        if key == "n_threads" and task.get(key) is None:
            continue
        if key in task and (type(task[key]) is not int or task[key] < 1):
            errors.append(f"{where}{key} 须为正整数")
    if type(task.get("paragraph_number")) is int and task["paragraph_number"] > 10:
        errors.append(f"{where}paragraph_number 不能超过 10")
    for key, low, high in (("voice_volume",0,None), ("bgm_volume",0,None),
                           ("stroke_width",0,None), ("video_clip_speed",0.5,2),
                           ("custom_position",0,100)):
        if key not in task:
            continue
        value = task[key]
        if value is None and key in ("voice_volume", "bgm_volume", "video_clip_speed"):
            continue
        if type(value) not in (float,int) or not low <= value < math.inf or (high is not None and value > high):
            errors.append(f"{where}{key} 超出允许范围")
    if task.get("voice_rate") is not None and not positive(task["voice_rate"]):
        errors.append(f"{where}voice_rate 须为正数")
    for key, choices in {
        "video_fit_mode": ("cover", "contain"), "video_concat_mode": ("random", "sequential"),
        "video_transition_mode": (None, "None", "Shuffle", "FadeIn", "FadeOut", "SlideIn",
                                  "SlideOut", "ZoomIn", "ZoomOut"),
        "subtitle_display_mode": ("sentence", "word_by_word"),
        "subtitle_animation": ("none", "pop_spring"),
        "subtitle_position": ("top","center","bottom","custom"),
        "bgm_type": ("", "random", "custom", "sonilo"),
    }.items():
        if key in task and task[key] not in choices:
            errors.append(f"{where}{key} 选项无效")
    if "custom_position" in task and task.get("subtitle_position") != "custom":
        errors.append(f"{where}使用自定义位置时请将字幕位置设为 custom")
    if task.get("bgm_file") and task.get("bgm_type") != "custom":
        errors.append(f"{where}指定 bgm_file 时请使用自定义配乐")
    if task.get("sonilo_bgm_prompt") and task.get("bgm_type") != "sonilo":
        errors.append(f"{where}指定 sonilo_bgm_prompt 时请使用对应的配乐模式")
    if task.get("custom_audio_file") is not None and not isinstance(task["custom_audio_file"], str):
        errors.append(f"{where}自备音频路径须为文本")
    for flag in ("subtitle_enabled", "rounded_subtitle_background", "match_materials_to_script"):
        if flag in task and type(task[flag]) is not bool:
            errors.append(f"{where}{flag} 须为布尔值")
    if task.get("rounded_subtitle_background") and task.get("text_background_color", False) is False:
        errors.append(f"{where}需先开启字幕背景才能使用圆角")
    for key in ("stroke_color","text_fore_color","text_background_color"):
        color = task.get(key)
        if key == "text_background_color" and type(color) is bool:
            continue
        if key != "text_background_color" and color is None:
            continue
        if key in task and (not isinstance(color,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",color)):
            errors.append(f"{where}{key} 须使用 #RRGGBB")
    source = task.get("video_source", "pexels")
    if source != "local" and task.get("video_materials"):
        errors.append(f"{where}只有本地素材模式可以提供 video_materials")
    if storyboard:
        if source != "local":
            errors.append(f"{where}应使用本地素材模式")
        elif task.get("video_materials") not in (None, []):
            errors.append(f"{where}里的 video_materials 应留空，请核对已有素材后再转换")
    elif source == "local":
        clips = task.get("video_materials")
        if not isinstance(clips, list) or not clips:
            errors.append(f"{where}缺少本地素材清单")
        else:
            for i, clip in enumerate(clips, 1):
                if not isinstance(clip, dict) or not nonempty(clip.get("url")):
                    errors.append(f"{where}的素材 {i} 缺少地址")
                elif set(clip) - {"provider", "url", "duration", "source_info"}:
                    errors.append(f"{where}的素材 {i} 包含不支持的字段")
    elif source not in ("pexels", "pixabay", "coverr"):
        errors.append(f"{where}的来源超出网页预览检查范围")


def task_label(index, line_numbers):
    location = f"JSONL 第 {line_numbers[index - 1]} 行，" if line_numbers else ""
    return f"{location}任务 {index}"


def check(data, *, line_numbers=None):
    errors = []
    if isinstance(data, list):
        if not 1 <= len(data) <= 100:
            return "批量任务", ["任务数组应包含 1 至 100 条记录"]
        for i, task in enumerate(data, 1):
            check_task(task, task_label(i, line_numbers) + " ", errors)
        return "批量任务", errors
    if isinstance(data, dict) and str(data.get("format","")).startswith("good-flow-storyboard-plan-") and data["format"] != "good-flow-storyboard-plan-v1":
        return "未知版本", ["当前仅支持 v1 分镜方案，请勿直接修改版本号"]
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
            previous_end = 0
            for i, shot in enumerate(shots, 1):
                if not isinstance(shot, dict):
                    errors.append(f"分镜 {i} 应为对象")
                    continue
                start, end = shot.get("start"), shot.get("end")
                # The overlap tolerance below requires a finite floating point time.
                if (not positive(end) or end > sys.float_info.max
                        or type(start) not in (int, float) or not 0 <= start < end):
                    errors.append(f"分镜 {i} 起止时间无效")
                else:
                    if start < previous_end - 0.001:
                        errors.append(f"分镜 {i} 与前段时间重叠，请检查起点和顺序")
                    previous_end = max(previous_end, end)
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


def decode_json(text):
    return json.loads(text, parse_constant=number, parse_float=number,
                      object_pairs_hook=unique_fields)


def load_plan(path, *, jsonl=False):
    return load_plan_with_lines(path, jsonl=jsonl)[0]


def load_plan_with_lines(path, *, jsonl=False):
    """Return the original data and, for JSONL, each task's physical line."""
    # Bound the read before decoding. Storyboards can be larger than batch manifests.
    limit = 8 * 1024 * 1024
    with path.open("rb") as stream:
        raw = stream.read(limit + 1)
    if len(raw) > limit:
        raise PlanError("方案超过 8 MB 检查上限")
    try:
        text = raw.decode("utf-8-sig")
        jsonl = jsonl or path.suffix.lower() == ".jsonl"
        if (jsonl or text.lstrip().startswith("[")) and len(raw) > 1024 * 1024:
            raise PlanError("任务文件超过批处理的 1 MB 限制")
        if not jsonl or text.lstrip().startswith("["):
            return decode_json(text), None
        entries = []
        line_numbers = []
        # Newlines in JSONL are CR, LF or CRLF. Unicode separators are text.
        for n, line in enumerate(io.StringIO(text, newline=None), 1):
            if not line.strip():
                continue
            try:
                item = decode_json(line)
            except PlanError as error:
                raise PlanError(f"JSONL 第 {n} 行，{error}") from None
            except (ValueError, RecursionError):
                raise PlanError(f"JSONL 第 {n} 行无法解析，请检查格式") from None
            if not isinstance(item, dict):
                raise PlanError(f"JSONL 第 {n} 行应为一个任务对象")
            if "suggested_params" in item or item.get("executable_cli_task") is False:
                raise PlanError(f"JSONL 第 {n} 行是分镜方案，不是任务对象")
            entries.append(item)
            line_numbers.append(n)
        return entries, line_numbers
    except json.JSONDecodeError as error:
        raise PlanError(f"JSON 格式错误，第 {error.lineno} 行第 {error.colno} 列") from None


def inspect_files(tasks, directory, *, line_numbers=None):
    """Inspect files in a validated batch or storyboard without fetching URLs."""
    root = directory.resolve()
    errors = []
    def inspect(raw, where, *, audio=False):
        raw = raw.strip()
        if not raw or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", raw) or raw.startswith(("/", "~", "\\")):
            errors.append(where + " 需要方案目录内的相对路径")
            return
        try:
            file = (root / raw).resolve()
            if root not in file.parents:
                errors.append(where + " 超出方案目录")
            elif not file.is_file():
                errors.append(where + " 文件不存在")
            elif not file.stat().st_size:
                errors.append(where + " 文件为空")
            elif audio and file.suffix.lower().lstrip(".") not in {"mp3", "wav", "m4a", "aac", "flac", "ogg"}:
                errors.append(where + " 文件扩展名不受支持")
        except (OSError, ValueError, RuntimeError):
            errors.append(where + " 文件状态不可读")

    if isinstance(tasks, dict):
        # A storyboard can already name its narration before shots are attached.
        audio = tasks["suggested_params"].get("custom_audio_file")
        if audio:
            inspect(audio, "建议参数的自备音频", audio=True)
        return errors

    for index, task in enumerate(tasks, 1):
        label = task_label(index, line_numbers)
        if task.get("custom_audio_file"):
            inspect(task["custom_audio_file"], f"{label} 的自备音频", audio=True)
        if task.get("video_source") == "local":
            for number, material in enumerate(task["video_materials"], 1):
                inspect(material["url"], f"{label} 的素材 {number}")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path)
    parser.add_argument("--check-files", action="store_true",
                        help="检查任务素材及任务或分镜的自备音频。相对路径以原文件所在目录为准")
    parser.add_argument("--json", action="store_true", help="输出不含文案和路径的 JSON 检查摘要")
    args = parser.parse_args()

    def result(code, kind, messages, count=None):
        if args.json:
            print(json.dumps({"kind":kind, "count":count, "exit_code":code,
                              "messages":messages}, ensure_ascii=False))
        else:
            if kind:
                print(kind)
            for message in messages:
                print(message, file=sys.stderr if code in (1, 2) else sys.stdout)
        return code
    try:
        # The batch runner resolves the manifest before resolving relative media.
        path = args.path.resolve(strict=True)
        data, lines = load_plan_with_lines(path, jsonl=args.path.suffix.lower() == ".jsonl")
        kind, errors = check(data, line_numbers=lines)
        if args.check_files and not errors:
            errors.extend(inspect_files(data, path.parent, line_numbers=lines))
    except PlanError as error:
        return result(2, None, [str(error)])
    except (OSError, ValueError, RuntimeError):
        return result(2, None, ["无法读取 UTF-8 JSON 文件"])
    if errors:
        return result(1, kind, errors)
    if kind == "分镜方案":
        shots = (data.get("reference") or {}).get("shots", [])
        return result(3, kind, ["结构检查通过。请先备齐本地素材，不能直接用于 --batch-file。"], len(shots))
    return result(0, kind, [f"{len(data)} 项任务通过基础结构检查，仍需完整应用验证配置和素材。"], len(data))


if __name__ == "__main__":
    sys.exit(main())
