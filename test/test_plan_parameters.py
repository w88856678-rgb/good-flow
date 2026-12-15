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
