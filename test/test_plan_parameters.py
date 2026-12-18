import unittest
from scripts.check_plan import check

class ParameterTests(unittest.TestCase):
    def test_invalid_preview_parameters_are_not_accepted_as_a_video_task(self):
        for key, value in {
            "video_clip_speed": 2.1, "voice_rate": 0, "bgm_volume": -1, "font_size": 0,
            "video_count": 2.5, "video_clip_duration": True, "stroke_color": "orange",
            "subtitle_position": "middle", "video_concat_mode": None, "video_fit_mode":"pad",
            "video_materials":[{"url":"unused"}], "custom_position": 54,
            "rounded_subtitle_background":True, "subtitle_enabled":"yes",
        }.items():
            with self.subTest(key=key):
                item={"video_script":"A garden", "text_background_color":False, key:value}
                self.assertTrue(check([item])[1])

    def test_boundaries_and_explicit_zero_volume_are_valid(self):
        for speed in (0.5, 2):
            task={"video_script":"A garden", "bgm_volume":0,"voice_volume":0,
                  "video_clip_speed":speed, "text_fore_color":"#00abCF",
                  "subtitle_position":"custom", "custom_position":0}
            self.assertEqual(check([task])[1], [])

class FileTests(unittest.TestCase):
    def test_manifest_line_numbers_and_bom(self):
        import tempfile
        from pathlib import Path
        from scripts.check_plan import load_plan, PlanError
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"sample.jsonl"
            task = '{"video_subject":"paper"}'
            path.write_text(task+'\n\n'+task,encoding="utf-8-sig")
            self.assertEqual(len(load_plan(path)),2)
            for broken in ('{"hidden":', 'null','{"executable_cli_task":false}'):
                path.write_text(task+'\n\n'+broken,encoding="utf8")
                with self.assertRaisesRegex(PlanError,"第 3 行") as result:
                    load_plan(path)
                self.assertNotIn("hidden",str(result.exception))

    def test_future_versions_do_not_fall_back_to_batch(self):
        self.assertEqual(check({"format":"good-flow-storyboard-plan-v2"})[0],"未知版本")

class MaterialTests(unittest.TestCase):
    def test_relative_files_empty_missing_and_external_paths(self):
        from scripts.check_plan import inspect_files
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/'part').mkdir()
            (root/'part'/'present').write_bytes(b'fiction')
            (root/'empty').touch()
            paths = ['part/present','empty','missing','../private','https://example.invalid/private']
            entries = [{'video_source':'local', 'video_materials':[{'url':p} for p in paths]}]
            errors = inspect_files(entries,root)
            self.assertEqual(len(errors),4)
            for n, error in enumerate(errors,2):
                self.assertIn(f'素材 {n}',error)
                self.assertNotIn('private',error)

class TimelineTests(unittest.TestCase):
    def test_timeline_rejects_reversed_starts_allows_rounding_and_gaps(self):
        def plan(start):
            shots=[dict(start=0,end=2.0004,visual="water"),dict(start=start,end=4,prompt="sky")]
            return {"format":"good-flow-storyboard-plan-v1","executable_cli_task":False,
                    "suggested_params":{"video_source":"local","video_subject":"sky"},
                    "reference":{"shots":shots}}
        self.assertEqual(check(plan(2))[1],[])
        self.assertEqual(check(plan(3))[1],[])
        self.assertIn('分镜 2',check(plan(1))[1][0])
        self.assertTrue(check(plan(float('nan')))[1])


class BatchCompatibilityTests(unittest.TestCase):
    def test_optional_settings_and_background_switch(self):
        task = dict(video_subject="garden", text_background_color=True,
                    rounded_subtitle_background=True, video_clip_speed=None,
                    n_threads=None, voice_rate=None, voice_volume=None, bgm_volume=None,
                    text_fore_color=None, stroke_color=None, paragraph_number=10)
        self.assertEqual(check([task])[1], [])
        for change in (dict(text_background_color=False), dict(paragraph_number=11),
                       dict(custom_audio_file=123), dict(bgm_file="leaf"),
                       dict(sonilo_bgm_prompt="wind"), dict(match_materials_to_script="no")):
            with self.subTest(field=next(iter(change))):
                self.assertTrue(check([{**task, **change}])[1])

    def test_unknown_material_fields_are_reported_by_index_only(self):
        material = dict(url="garden", provider="local", source_info={"label": "paper"})
        task = dict(video_subject="garden", video_source="local", video_materials=[material])
        self.assertEqual(check([task])[1], [])
        material["sample-extra-field"] = "sample-extra-value"
        errors = check([task])[1]
        self.assertEqual(len(errors), 1)
        self.assertIn("任务 1 的素材 1", errors[0])
        self.assertNotIn("sample-extra", errors[0])

    def test_custom_audio_is_checked_even_for_nonlocal_video(self):
        import tempfile
        from pathlib import Path
        from scripts.check_plan import inspect_files
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "note.OGG").write_bytes(b"placeholder")
            (root / "blank.ogg").touch()
            (root / "note.txt").write_text("placeholder", encoding="utf-8")
            paths = ["note.OGG", "blank.ogg", "absent.ogg", "note.txt", "../offsite.ogg"]
            tasks = [dict(video_subject="garden", custom_audio_file=f) for f in paths]
            issues = inspect_files(tasks, root)
            self.assertEqual(len(issues), 4)
            for i, message in enumerate(issues, 2):
                self.assertIn(f"任务 {i} 的自备音频", message)
                self.assertNotIn(paths[i - 1], message)
            tasks = [dict(tasks[2], video_source="local", video_materials=[{"url": "missing"}])]
            self.assertEqual(len(inspect_files(tasks, root)), 2)


class PreviewContractTests(unittest.TestCase):
    def test_offline_keys_follow_the_batch_model_without_importing_it(self):
        import ast
        from pathlib import Path
        from scripts.check_plan import TASK_FIELDS
        schema = Path(__file__).resolve().parents[1] / "app" / "models" / "schema.py"
        tree = ast.parse(schema.read_text(encoding="utf-8"))
        model = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "VideoParams")
        self.assertEqual(TASK_FIELDS, {n.target.id for n in model.body if isinstance(n, ast.AnnAssign)})

    def test_unknown_keys_fail_for_both_formats_without_disclosing_content(self):
        item = dict(video_subject="paper", video_source="local", rehearsal_title="fiction")
        plan = dict(format="good-flow-storyboard-plan-v1", executable_cli_task=False, suggested_params=item)
        for value, label in [(plan, "建议参数"), ([dict(item, video_source="pexels")], "任务 1")]:
            errors = check(value)[1]
            self.assertEqual(len(errors), 1)
            self.assertIn(label, errors[0])
            self.assertNotIn("rehearsal_title", errors[0])
            self.assertNotIn("fiction", errors[0])

    def test_prompt_limits_and_preview_choices(self):
        task = dict(video_subject="paper", video_script_prompt="芽" * 2000,
                    custom_system_prompt="a" * 8000, subtitle_display_mode="word_by_word",
                    subtitle_animation="pop_spring", video_terms=["paper", "garden"])
        for transition in (None, "None", "FadeIn", "FadeOut", "Shuffle", "ZoomIn"):
            self.assertFalse(check([dict(task, video_transition_mode=transition)])[1])
        for key, value in (("video_script_prompt", "x" * 2001), ("video_terms", 3),
                           ("custom_system_prompt", "x" * 8001), ("video_script", False),
                           ("video_transition_mode", "blur"), ("video_music_prompt", []),
                           ("subtitle_animation", "fade"), ("subtitle_display_mode", "pair")):
            with self.subTest(key=key):
                self.assertIn(key, check([{**task, key: value}])[1][0])
