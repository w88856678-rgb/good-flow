"""Attach local material paths to a checked storyboard without copying media."""
from pathlib import Path
import argparse
import json
import os
import sys
if __package__:
    from .check_plan import check, inspect_files, load_plan
else:
    from check_plan import check, inspect_files, load_plan


def write_new_task(output, payload):
    """Keep exclusive creation and allow a retry after a write or close error."""
    stream = output.open('xb')
    identity = None
    try:
        with stream:
            identity = os.fstat(stream.fileno())
            if stream.write(payload) != len(payload):
                raise OSError('任务未完整写入')
    except OSError:
        # A second writer may already have replaced our file. Never remove it.
        if identity is not None:
            try:
                if os.path.samestat(identity, output.lstat()):
                    output.unlink()
            except FileNotFoundError:
                pass
        raise


def raise_for_errors(errors):
    """Show indexed diagnostics from the checker without printing the input."""
    if errors:
        messages = errors[:10]
        if len(errors) > len(messages):
            messages.append(f'共 {len(errors)} 处问题，仅列出前 10 处。')
        raise ValueError('\n'.join(messages))


def prepare_task(source, paths, *, sequential=False):
    """Validate and encode the entire task in memory, without creating an output."""
    source = Path(source).resolve(strict=True)
    plan = load_plan(source)
    kind, errors = check(plan)
    if kind == '批量任务':
        raise ValueError('输入已是任务数组，请选择待转换的 v1 分镜方案')
    raise_for_errors(errors)
    shots = (plan.get('reference') or {}).get('shots', [])
    if shots and len(paths) != len(shots):
        raise ValueError(f'共有 {len(shots)} 个分镜，收到 {len(paths)} 个素材。请按分镜顺序逐一核对。')
    if not paths:
        raise ValueError('没有参考镜头，请提供至少 1 个素材文件')
    params = dict(plan['suggested_params'])
    if sequential:
        if params.get('video_count', 1) > 1:
            raise ValueError('多版本生成可能重新打乱素材。按顺序制作时请先选择单个输出。')
        params['video_concat_mode'] = 'sequential'
    params['video_materials'] = [{'provider': 'local', 'url': path} for path in paths]
    batch = [params]
    raise_for_errors(check(batch)[1] or inspect_files(batch, source.parent))
    payload = (json.dumps(batch, ensure_ascii=False, indent=2, allow_nan=False) + '\n').encode('utf-8')
    if len(payload) > 1024 * 1024:
        raise ValueError('任务超过 1 MB')
    return params, payload


def assemble(source, paths, output, *, sequential=False):
    source, output = Path(source).resolve(strict=True), Path(output)
    if output.parent.resolve() != source.parent or output.suffix.lower() != '.json':
        raise ValueError('请在方案原文件所在目录指定新的 .json 文件')
    _, payload = prepare_task(source, paths, sequential=sequential)
    write_new_task(output, payload)
    return len(paths)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path)
    parser.add_argument('materials', nargs='*', help='按分镜顺序提供素材，至少一个，使用方案原文件目录内的相对路径')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('-o', '--output', type=Path)
    mode.add_argument('--dry-run', action='store_true', help='检查转换结果，不写入文件')
    parser.add_argument('--sequential', action='store_true', help='为单个输出按给定素材顺序设置拼接模式')
    args = parser.parse_args()
    try:
        if args.dry_run:
            params, payload = prepare_task(args.plan, args.materials, sequential=args.sequential)
            order = params.get('video_concat_mode', 'random')
            print(f"预检通过，{len(args.materials)} 个素材，任务 {len(payload)} 字节，拼接设置 {order}。未写入文件。")
            if order == 'random':
                print('素材可能被打乱。需要按分镜拼接时可指定 --sequential。')
            return
        count = assemble(args.plan, args.materials, args.output, sequential=args.sequential)
    except FileExistsError:
        parser.error('输出已存在，请另选文件名')
    except (OSError, UnicodeError, RuntimeError):
        parser.error('无法读写文件，请检查路径与权限')
    except ValueError as error:
        parser.error(str(error))
    print(f'已生成含 {count} 个本地素材的任务，请在完整应用核对参数和时长。')


if __name__ == '__main__':
    main()
