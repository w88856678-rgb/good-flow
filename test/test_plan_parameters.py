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
