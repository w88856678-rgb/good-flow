import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from scripts.check_plan import check, load_plan
from scripts.plan_to_batch import assemble


class BatchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.source = Path(temp.name)/'plan.json'
        self.dest = Path(temp.name)/'task.json'
        self.params = {'video_source':'local','video_subject':'Tea','voice_rate':1.2}
        self.source.write_text(json.dumps({
            'format':'good-flow-storyboard-plan-v1','executable_cli_task':False,
            'suggested_params':self.params,
            'reference':{'shots':[{'start':0,'end':2,'visual':'water'}]}
        }),encoding='utf8')
        (self.source.parent/'sample').write_bytes(b'fixture-only')

    def test_roundtrip_preserves_settings_without_copying_reference(self):
        previous = self.source.read_bytes()
        self.assertEqual(assemble(self.source,['sample'],self.dest),1)
        tasks = load_plan(self.dest)
        self.assertEqual(check(tasks),('批量任务',[]))
        materials = tasks[0].pop('video_materials')
        self.assertEqual(materials,[{'provider':'local','url':'sample'}])
        self.assertEqual(tasks,[self.params])
        self.assertEqual(previous,self.source.read_bytes())

    def test_missing_input_or_existing_output(self):
        for paths in [[],['missing'],['sample','sample']]:
            with self.assertRaises(ValueError):
                assemble(self.source,paths,self.dest)
            self.assertFalse(self.dest.exists())
        self.dest.write_bytes(b'original')
        with self.assertRaises(FileExistsError):
            assemble(self.source,['sample'],self.dest)
        self.assertEqual(self.dest.read_bytes(),b'original')

    def test_linked_storyboard_uses_original_directory_for_preview_and_output(self):
        from scripts.plan_to_batch import prepare_task
        folder = self.source.parent / 'shortcuts'
        folder.mkdir()
        link = folder / 'link.json'
        try:
            link.symlink_to(self.source)
        except (OSError, NotImplementedError):
            self.skipTest('File links unavailable')
        (folder / 'other').write_text('unrelated', encoding='utf8')
        with self.assertRaisesRegex(ValueError, '素材 1'):
            prepare_task(link, ['other'])
        misplaced = folder / 'out.json'
        with self.assertRaisesRegex(ValueError, '原文件'):
            assemble(link, ['sample'], misplaced)
        self.assertFalse(misplaced.exists())
        _, preview = prepare_task(link, ['sample'])
        assemble(link, ['sample'], self.dest)
        self.assertEqual(preview, self.dest.read_bytes())


    def test_interrupted_output_can_be_retried_at_the_same_path(self):
        real_open = Path.open

        def interrupted(path, mode='r', *args, **kwargs):
            stream = real_open(path, mode, *args, **kwargs)
            if path == self.dest and mode == 'xb':
                original_write = stream.write

                def short_write(data):
                    original_write(data[:6])
                    raise OSError('simulated write failure')

                stream.write = short_write
            return stream

        with patch.object(Path, 'open', interrupted):
            with self.assertRaisesRegex(OSError, 'simulated'):
                assemble(self.source, ['sample'], self.dest)
        self.assertFalse(self.dest.exists())
        self.assertEqual(assemble(self.source, ['sample'], self.dest), 1)
        self.assertEqual(check(load_plan(self.dest)), ('批量任务', []))

    def test_replacement_by_another_writer_is_not_deleted(self):
        from scripts.plan_to_batch import write_new_task
        alternative = self.dest.with_name('other.json')
        alternative.write_bytes(b'other')
        original_lstat = Path.lstat

        def changed(path):
            if path == self.dest:
                alternative.replace(path)
            return original_lstat(path)

        original_open = Path.open

        def short(path, mode):
            stream = original_open(path, mode)
            stream.write = lambda data: 0
            return stream

        with patch.object(Path, 'lstat', changed), patch.object(Path, 'open', short):
            with self.assertRaises(OSError):
                write_new_task(self.dest, b'data')
        self.assertEqual(self.dest.read_bytes(), b'other')


    def test_preview_matches_the_written_task_without_disclosing_paths(self):
        import subprocess
        import sys
        script = Path(__file__).resolve().parents[1] / 'scripts' / 'plan_to_batch.py'
        original = self.source.read_bytes()
        inputs = [sys.executable, '-B', str(script), str(self.source), 'sample']
        for flags, expected in [([], 'random'), (['--sequential'], 'sequential')]:
            with self.subTest(mode=expected):
                dry = subprocess.run(inputs + ['--dry-run'] + flags, check=True, capture_output=True,
                                     encoding='utf8')
                self.assertIn(expected, dry.stdout)
                self.assertFalse(self.dest.exists())
                self.assertEqual(self.source.read_bytes(), original)
                for private in ('Tea', 'sample', str(self.source.parent)):
                    self.assertNotIn(private, dry.stdout + dry.stderr)
                subprocess.run(inputs + ['-o', str(self.dest)] + flags, check=True, capture_output=True)
                self.assertIn(str(self.dest.stat().st_size) + ' 字节', dry.stdout)
                result = load_plan(self.dest)[0]
                self.assertEqual(result.get('video_concat_mode', 'random'), expected)
                self.dest.unlink()

    def test_shot_order_and_explicit_random_choice(self):
        data = load_plan(self.source)
        data['reference']['shots'].append(dict(start=2, end=3, visual='leaves'))
        data['suggested_params']['video_concat_mode'] = 'random'
        self.source.write_text(json.dumps(data), encoding='utf8')
        (self.source.parent / 'another').write_text('placeholder', encoding='utf8')
        paths = ['sample', 'another']
        self.assertEqual(assemble(self.source, paths, self.dest, sequential=True), 2)
        task = load_plan(self.dest)[0]
        self.assertEqual([v['url'] for v in task['video_materials']], paths)
        self.assertEqual(task['video_concat_mode'], 'sequential')
        self.assertEqual(load_plan(self.source), data)
        second = self.source.parent / 'other.json'
        assemble(self.source, paths, second)
        self.assertEqual(load_plan(second)[0]['video_concat_mode'], 'random')

    def test_dry_run_still_checks_missing_inputs_and_multiple_outputs(self):
        from scripts.plan_to_batch import prepare_task
        with self.assertRaisesRegex(ValueError, '素材 1'):
            prepare_task(self.source, ['missing'])
        data = load_plan(self.source)
        data['suggested_params']['video_count'] = 2
        self.source.write_text(json.dumps(data), encoding='utf8')
        with self.assertRaisesRegex(ValueError, '多版本'):
            prepare_task(self.source, ['sample'], sequential=True)
        self.assertFalse(self.dest.exists())

    def test_diagnostics_identify_the_shot_without_echoing_private_fields(self):
        import subprocess
        import sys
        script = Path(__file__).resolve().parents[1] / 'scripts' / 'plan_to_batch.py'
        data = load_plan(self.source)
        data['suggested_params']['unlisted-example'] = 'not-for-display'
        data['reference']['shots'].append({'start': 1, 'end': 3})
        self.source.write_text(json.dumps(data), encoding='utf8')
        for mode in (['--dry-run'], ['-o', str(self.dest)]):
            args = [sys.executable, '-B', str(script), str(self.source), 'sample', 'other']
            result = subprocess.run(args + mode, capture_output=True, encoding='utf8')
            self.assertEqual(result.returncode, 2)
            self.assertIn('建议参数', result.stderr)
            self.assertIn('分镜 2 与前段时间重叠', result.stderr)
            self.assertIn('分镜 2 缺少画面说明', result.stderr)
            for private in ('unlisted-example', 'not-for-display', 'Tea', 'sample', str(self.source.parent)):
                self.assertNotIn(private, result.stdout + result.stderr)
            self.assertFalse(self.dest.exists())

    def test_count_mismatch_reports_both_counts_without_guessing_which_shot_is_missing(self):
        from scripts.plan_to_batch import prepare_task
        for count in (0, 2):
            with self.assertRaisesRegex(ValueError, f'1 个分镜，收到 {count} 个素材'):
                prepare_task(self.source, ['sample'] * count)
        data = load_plan(self.source)
        data['reference'] = None
        self.source.write_text(json.dumps(data), encoding='utf8')
        with self.assertRaisesRegex(ValueError, '至少 1 个'):
            prepare_task(self.source, [])

    def test_checker_and_converter_do_not_replace_existing_materials(self):
        data = load_plan(self.source)
        data['suggested_params']['video_materials'] = [{'url': 'original'}]
        self.source.write_text(json.dumps(data), encoding='utf8')
        self.assertIn('video_materials', check(data)[1][0])
        with self.assertRaisesRegex(ValueError, 'video_materials'):
            assemble(self.source, ['sample'], self.dest)
        self.assertEqual(load_plan(self.source), data)
        self.assertFalse(self.dest.exists())

    def test_bad_timings_are_bounded_even_for_an_unrepresentable_time(self):
        data = load_plan(self.source)
        data['reference']['shots'] = [{'start': 0, 'end': 10 ** 400, 'visual': 'paper'}] * 12
        self.source.write_text(json.dumps(data), encoding='utf8')
        with self.assertRaisesRegex(ValueError, '分镜 1 起止时间无效') as error:
            assemble(self.source, ['sample'] * 12, self.dest)
        self.assertIn('共 12 处问题', str(error.exception))
        self.assertNotIn('分镜 11 ', str(error.exception))
        self.assertFalse(self.dest.exists())


class OfflineExamples(unittest.TestCase):
    def test_included_samples(self):
        examples = Path(__file__).resolve().parents[1]/'examples/offline'
        self.assertEqual(check(load_plan(examples/'tasks.json')),('批量任务',[]))
        self.assertEqual(check(load_plan(examples/'storyboard.json')),('分镜方案',[]))
