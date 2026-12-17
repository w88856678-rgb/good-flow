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


class OfflineExamples(unittest.TestCase):
    def test_included_samples(self):
        examples = Path(__file__).resolve().parents[1]/'examples/offline'
        self.assertEqual(check(load_plan(examples/'tasks.json')),('批量任务',[]))
        self.assertEqual(check(load_plan(examples/'storyboard.json')),('分镜方案',[]))
