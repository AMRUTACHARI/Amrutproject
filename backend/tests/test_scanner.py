"""Run from backend with python -m unittest discover -s tests -p test_scanner.py."""
import base64
import io
import unittest
from unittest.mock import patch

import local_models as models
import numpy as np
from PIL import Image
import plant_ai as ai


def example(stem):
    return base64.b64encode((ai.ROOT_DIR / "static_build" / "plants" / f"{stem}.jpg").read_bytes()).decode()


class ScannerTests(unittest.IsolatedAsyncioTestCase):
    async def test_reference_set(self):
        for p in ai.EXPANDED_BOTANICAL_KNOWLEDGE:
            with self.subTest(stem=p["stem"]):
                res = await ai.analyze_plant(example(p["stem"]), "inaccurate label")
                self.assertEqual(res["plant_name"], p["name"])
                self.assertEqual(res["status"], "Unknown")
                self.assertIsNone(res["health_score"])
                self.assertNotIn("confidence", res)

    def test_bad_photos(self):
        for size in (50, 400):
            stream = io.BytesIO()
            Image.new("RGB", (size, size), "green").save(stream, "PNG")
            with self.assertRaises(ai.InvalidPhoto):
                ai.prepare_photo(base64.b64encode(stream.getvalue()).decode())
        with self.assertRaises(ai.InvalidPhoto):
            ai.prepare_photo("!@#")

    def test_models_load(self):
        image = Image.open(ai.ROOT_DIR / "static_build/plants/banana.jpg").convert("RGB")
        probs, features = models.species_features(image)
        self.assertEqual(len(probs), len(models.SPECIES))
        self.assertEqual(len(features), models.CENTERS.shape[1])
        self.assertEqual(models.session("crop").get_outputs()[0].shape[-1], len(models.CONDITIONS))

    async def test_unsupported_crop(self):
        with self.assertRaises(ai.InvalidPhoto):
            await ai.analyze_plant(example("rose"), crop="Rose")

    def test_crop_agreement(self):
        image = Image.new("RGB", (224,224))
        with patch.object(models, "session") as session:
            def output(condition, value=20):
                logits = np.zeros((1,38))
                logits[0,models.CONDITIONS.index(["Tomato",condition])] = value
                return [logits]
            run = session.return_value.run
            run.return_value = output("Late blight")
            self.assertEqual(models.screen(image,"Tomato")["condition"], "Late blight")
            self.assertEqual(models.screen(image,"Apple")["status"], "Unknown")
            run.side_effect = [output("Late blight"),output("healthy")]
            self.assertEqual(models.screen(image,"Tomato")["status"], "Unknown")
            run.side_effect = None
            run.return_value = output("healthy",1)
            self.assertEqual(models.screen(image,"Tomato")["status"], "Unknown")
            run.return_value = output("healthy")
            self.assertEqual(models.screen(image,"Tomato")["status"], "Healthy")

    def test_abstain_on_ambiguous_species(self):
        with patch.object(models, "species_features",return_value=(
            np.full(len(models.SPECIES),1/len(models.SPECIES)), np.zeros(1280))):
            report = models.identify(Image.new("RGB",(224,224)))
            self.assertEqual(report["plant_name"],"Unidentified plant")
            self.assertNotIn("confidence",report)
