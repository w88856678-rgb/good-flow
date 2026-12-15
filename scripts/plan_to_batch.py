"""Attach local material paths to a checked storyboard without copying media."""
from pathlib import Path
import argparse
import json
import sys
if __package__:
    from .check_plan import check, inspect_files, load_plan
else:
    from check_plan import check, inspect_files, load_plan


def assemble(source, paths, output):
    source, output = Path(source), Path(output)
    plan = load_plan(source)
    kind, errors = check(plan)
    if errors or kind != '分镜方案':
        raise ValueError('请先用 check_plan.py 校验 v1 分镜方案')
    if output.parent.resolve() != source.parent.resolve() or output.suffix.lower() != '.json':
        raise ValueError('请在方案同目录指定新的 .json 文件')
    shots = (plan.get('reference') or {}).get('shots', [])
    if not paths or (shots and len(paths) != len(shots)):
        raise ValueError(f'请按顺序提供 {len(shots) or "至少 1"} 个素材文件')
    params = dict(plan['suggested_params'])
    if params.get('video_materials'):
        raise ValueError('已有素材列表，请核对来源后再转换')
    params['video_materials'] = [{'provider': 'local', 'url': path} for path in paths]
    batch = [params]
    errors = check(batch)[1] or inspect_files(batch, source.parent)
    if errors:
        raise ValueError('\n'.join(errors))
    payload = (json.dumps(batch, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')
    if len(payload) > 1024 * 1024:
        raise ValueError('任务超过 1 MB')
    with output.open('xb') as f:
        f.write(payload)
    return len(paths)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path)
    parser.add_argument('materials', nargs='+', help='方案目录内的相对路径')
    parser.add_argument('-o','--output', type=Path, required=True)
    args = parser.parse_args()
    try:
        count = assemble(args.plan, args.materials, args.output)
    except FileExistsError:
        parser.error('输出已存在，请另选文件名')
    except (OSError, UnicodeError, RecursionError):
        parser.error('无法读写文件，请检查路径与权限')
    except ValueError as error:
        parser.error(str(error))
    print(f'已生成含 {count} 个本地素材的任务，请在完整应用核对参数和时长。')


if __name__ == '__main__':
    main()
