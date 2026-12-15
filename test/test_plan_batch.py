import json
import tempfile
import unittest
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

class OfflineExamples(unittest.TestCase):
    def test_included_samples(self):
        examples = Path(__file__).resolve().parents[1]/'examples/offline'
        self.assertEqual(check(load_plan(examples/'tasks.json')),('批量任务',[]))
        self.assertEqual(check(load_plan(examples/'storyboard.json')),('分镜方案',[]))
