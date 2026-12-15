"""Run with python3 -m unittest discover -s test -p test_plan_preflight.py."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/check_plan.py"
TASK = {"video_subject": "Paper planes", "video_source": "pexels", "video_aspect": "16:9"}
PLAN = {"format": "good-flow-storyboard-plan-v1", "executable_cli_task": False,
        "suggested_params": dict(TASK, video_source="local"), "reference": None}


class TestPreviewPlan(unittest.TestCase):
    def run_check(self, data, code):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder) / "input.json"
            file.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8-sig")
            before = file.read_bytes()
            r = subprocess.run([sys.executable, "-I", str(SCRIPT), str(file)], capture_output=True,
                               text=True, encoding="utf8", cwd=folder)
            self.assertEqual(r.returncode, code, r.stderr)
            self.assertEqual(file.read_bytes(), before)
            self.assertNotIn("Paper planes", r.stderr + r.stdout)
            return r.stdout + r.stderr

    def test_export_modes(self):
        self.assertIn("批量任务", self.run_check([TASK], 0))
        self.assertIn("不能直接", self.run_check(PLAN, 3))

    def test_bad_shot(self):
        shots = [{"start": 0, "end": 1, "visual": "paper"}, {"start": 3, "end": 2}]
        self.assertIn("分镜 2", self.run_check(dict(PLAN, reference={"shots": shots}), 1))

    def test_diagnostics_include_indices(self):
        data = [TASK, dict(TASK, video_source="local", video_materials=[{}])]
        self.assertIn("任务 2 的素材 1", self.run_check(data, 1))

    def test_invalid_input(self):
        for x in ["{", "[]", [{}], [dict(TASK, video_clip_duration=False)], [TASK] * 101]:
            with self.subTest(data_type=type(x)):
                self.run_check(x, 2 if x == "{" else 1)

    def test_malformed_data_does_not_leak_input(self):
        for text in ['[{"Paper planes":1,"Paper planes":2}]',
                     '[{"video_subject":"Paper planes","voice_rate":1e400}]',
                     '[{"video_subject":"Paper planes","voice_rate":NaN}]']:
            self.run_check(text, 2)
        self.assertIn('第 2 行', self.run_check('[\n{"broken":}', 2))

    def test_oversized_input_is_rejected_before_json_decoding(self):
        self.assertIn('1 MB', self.run_check('[' + ' ' * 1048576 + ']', 2))
        self.assertIn('8 MB', self.run_check(' ' * 8388609, 2))

    def test_machine_report_never_includes_input_or_path(self):
        with tempfile.TemporaryDirectory() as folder:
            file = Path(folder)/'private-plan.json'
            for payload, code in [(json.dumps([TASK]), 0), (json.dumps(PLAN), 3), ('{}',1),('{',2)]:
                file.write_text(payload, encoding='utf8')
                result = subprocess.run([sys.executable,'-I',str(SCRIPT),str(file),'--json'],
                                        capture_output=True,encoding='utf-8')
                self.assertEqual(result.returncode, code)
                self.assertEqual(json.loads(result.stdout)['exit_code'],code)
                self.assertNotIn('Paper planes', result.stdout)
                self.assertNotIn('private-plan', result.stdout)
                self.assertEqual(result.stderr,'')
