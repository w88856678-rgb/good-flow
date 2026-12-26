"""Exercise the CLI reader without creating an application configuration."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import cli
from scripts.check_plan import PlanError, load_plan


class BatchManifestTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def test_script_separators_survive_both_readers(self):
        path = self.root / "tasks.jsonl"
        task = {"video_script": "纸桥\u2028石阶\u2029溪水\u0085小船\n风"}
        row = json.dumps(task, ensure_ascii=False)
        for newline in ("\n", "\r\n", "\r"):
            with self.subTest(separator=repr(newline)):
                text = newline.join([row, "  ", row])
                path.write_bytes(text.encode("utf-8-sig"))
                self.assertEqual(load_plan(path), [task, task])
                self.assertEqual(cli._load_batch_manifest(str(path))[1], [task, task])

    def test_duplicate_fields_are_rejected_at_any_depth(self):
        for row in (
            '{"video_script":"first","video_script":"hidden-text"}',
            '{"video_subject":"paper","video_materials":[{"url":"first","url":"hidden-text"}]}',
            r'{"video_subject":"paper","hidden-field":1,"hidden\u002dfield":2}',
        ):
            self.assert_bad_task(row, "duplicate JSON field")

    def test_non_finite_numbers_and_overflow_do_not_reach_task_defaults(self):
        for token in ("NaN", "Infinity", "-Infinity", "1e400", "-1e400"):
            self.assert_bad_task('{"video_script":"paper","voice_rate":' + token + '}',
                                 "non-finite JSON number")

    def assert_bad_task(self, row, reason):
        first = '{"video_subject":"first"}'
        for filename, text in (("batch.json", f"[{first},{row}]"),
                               ("batch.jsonl", f"{first}\r\n\r\n{row}")):
            with self.subTest(filename=filename, row=row):
                path = self.root / filename
                path.write_bytes(text.encode("utf8"))
                with self.assertRaises(PlanError):
                    load_plan(path)
                with self.assertRaisesRegex(ValueError, reason) as caught:
                    cli._load_batch_manifest(str(path))
                message = str(caught.exception)
                self.assertNotIn("hidden", message)
                self.assertNotIn(str(path), message)
                if path.suffix == ".jsonl":
                    self.assertIn("line 3", message)

    def test_decoder_recursion_limit_returns_an_input_error(self):
        path = self.root / "batch.json"
        path.write_text("[{}]", encoding="utf8")
        # Decoder nesting limits differ between Python builds.
        with patch.object(cli.json, "loads", side_effect=RecursionError):
            with self.assertRaisesRegex(ValueError, "nesting"):
                cli._load_batch_manifest(str(path))
