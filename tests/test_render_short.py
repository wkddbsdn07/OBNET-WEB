import io
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from PIL import Image, ImageChops, ImageStat

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from generate_short_script import storyboard
from render_short import draw_scene, render, SOCIAL_IMAGE


class RenderShortTest(unittest.TestCase):
    product = {"code": "1001", "name": "Fixture stand", "tagline": "A concept study",
               "features": [], "is_demo": True}

    def test_all_scenes_use_production_crop_and_demo_disclosure(self):
        with Image.open(SOCIAL_IMAGE) as social:
            logo = social.crop((280, 280, 920, 395)).convert("L")
        plan = storyboard(self.product)
        real = dict(self.product, is_demo=False)
        for i, segment in enumerate(plan["segments"]):
            with self.subTest(scene=i):
                frame = draw_scene(self.product, i, segment["caption"])
                self.assertEqual(frame.size, (1080, 1920))
                self.assertEqual(frame.mode, "L")
                self.assertIsNone(ImageChops.difference(
                    frame.crop((80, 160, 720, 275)), logo).getbbox())
                footer = (0, 1620, 1080, 1780)
                self.assertIsNotNone(frame.crop(footer).getbbox())
                self.assertIsNotNone(ImageChops.difference(
                    frame.crop(footer), draw_scene(real, i).crop(footer)).getbbox())

    def test_smoke_encode_and_decode_final_scene(self):
        try:
            from imageio_ffmpeg import get_ffmpeg_exe
        except ModuleNotFoundError:
            ffmpeg = shutil.which("ffmpeg")
            self.assertIsNotNone(ffmpeg, "The smoke render requires FFmpeg")
        else:
            ffmpeg = get_ffmpeg_exe()

        plan = storyboard(self.product)
        with tempfile.TemporaryDirectory() as folder:
            video = Path(folder) / "obnote-1001-short.mp4"
            render(self.product, video, plan, ffmpeg=ffmpeg)
            decoded = subprocess.check_output([
                ffmpeg, "-v", "error", "-ss", "11", "-i", str(video),
                "-frames:v", "1", "-c:v", "png", "-f", "image2pipe", "-"
            ])
            with Image.open(io.BytesIO(decoded)) as actual:
                expected = draw_scene(self.product, 4, plan["segments"][4]["caption"])
                self.assertEqual(actual.size, expected.size)
                error = ImageChops.difference(actual.convert("L"), expected)
                self.assertLess(ImageStat.Stat(error).mean[0], 2)
