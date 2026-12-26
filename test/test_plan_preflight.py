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
    def check_files(self, path, code):
        result = subprocess.run([sys.executable, "-I", str(SCRIPT), str(path),
                                 "--json", "--check-files"], capture_output=True, encoding="utf8")
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        self.assertEqual(result.stderr, "")
        self.assertNotIn(str(path.parent), result.stdout)
        self.assertNotIn("private-example", result.stdout)
        report = json.loads(result.stdout)
        self.assertEqual(report["exit_code"], code)
        return report["messages"]

    def test_file_check_uses_target_directory_even_when_alias_has_a_match(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            links = root / "links"
            links.mkdir()
            target = root / "batch.json"
            task = dict(TASK, video_source="local", video_materials=[{"url": "private-example"}])
            target.write_text(json.dumps([task]), encoding="utf8")
            link = links / "private-example.json"
            try:
                link.symlink_to(target)
            except (OSError, NotImplementedError):
                self.skipTest("File links unavailable")
            clip = links / "private-example"
            clip.write_text("sample", encoding="utf8")
            self.assertIn("任务 1 的素材 1", self.check_files(link, 1)[0])
            clip.rename(root / clip.name)
            self.check_files(link, 0)
            lines = links / "batch.jsonl"
            lines.symlink_to(target)
            target.write_text(json.dumps(task) + "\n" + json.dumps(task), encoding="utf8")
            self.check_files(lines, 0)
            target.unlink()
            self.check_files(link, 2)
            target.symlink_to(link)
            self.check_files(link, 2)

    def test_storyboard_narration_is_checked_before_materials_are_attached(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "story.json"
            audio = path.with_name("private-example.ogg")
            params = dict(PLAN["suggested_params"], custom_audio_file=audio.name)
            path.write_text(json.dumps(dict(PLAN, suggested_params=params)), encoding="utf8")
            self.assertIn("建议参数的自备音频", self.check_files(path, 1)[0])
            audio.touch()
            self.assertIn("为空", self.check_files(path, 1)[0])
            audio.write_text("placeholder", encoding="utf8")
            self.check_files(path, 3)

    def test_jsonl_diagnostics_track_physical_lines_after_blanks_and_script_separators(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "records.jsonl"
            first = json.dumps({"video_script": "paper\u2028kite\u2029wind\u0085sky"}, ensure_ascii=False)
            missing = dict(TASK, video_source="local", video_materials=[{"url": "private-example"}])
            for last, code, message in (
                ('{"private-example":1,"private-example":2}', 2, "重复字段"),
                ('{"voice_rate":1e400}', 2, "非有限数值"),
                ("{}", 1, "任务 2 缺少主题或文案"),
                (json.dumps(missing), 1, "任务 2 的素材 1"),
                (json.dumps(dict(TASK, custom_audio_file="private-example.ogg")), 1, "任务 2 的自备音频"),
            ):
                with self.subTest(reason=message):
                    path.write_bytes(f"\r\n{first}\r\n  \r\n{last}".encode("utf-8-sig"))
                    issue = self.check_files(path, code)[0]
                    self.assertIn("JSONL 第 4 行", issue)
                    self.assertIn(message, issue)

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
