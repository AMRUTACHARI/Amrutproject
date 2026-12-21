"""Run from backend with python -m unittest discover -s tests -p test_scanner.py."""
import base64
import io
import os
import unittest
from unittest.mock import patch

import httpx
from PIL import Image
import plant_ai as ai


def example(stem):
    return base64.b64encode((ai.ROOT_DIR / "static_build" / "plants" / f"{stem}.jpg").read_bytes()).decode()


def prediction():
    return {"is_plant": {"binary": True, "probability": .99},
            "classification": {"suggestions": [{"name": "Ginkgo biloba", "probability": .91}]},
            "is_healthy": {"binary": False, "probability": .12},
            "disease": {"suggestions": [{"name": "leaf spot", "probability": .76}]}}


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

    def test_outside_catalogue(self):
        out = ai.interpret(prediction())
        self.assertEqual(out["plant_name"], "Ginkgo biloba")
        self.assertEqual(out["confidence"], 91)
        self.assertEqual(out["condition_score"], 76)

    def test_nonplant(self):
        result = prediction()
        result["is_plant"]["binary"] = False
        self.assertNotIn("candidates", ai.interpret(result))

    def test_low_support(self):
        result = prediction()
        result["classification"]["suggestions"][0]["probability"] = .45
        result["disease"]["suggestions"][0]["probability"] = .5
        out = ai.interpret(result)
        self.assertNotIn("confidence", out)
        self.assertNotIn("condition", out)
        self.assertEqual(out["status"], "Unknown")

    def test_conflict(self):
        result = prediction()
        result["is_healthy"] = {"binary": True, "probability": .95}
        self.assertEqual(ai.interpret(result)["status"], "Unknown")
        result.pop("disease")
        self.assertEqual(ai.interpret(result)["status"], "Healthy")

    @patch.dict(os.environ, {"PLANT_ID_API_KEY": "test"})
    async def test_opt_in_and_recovery(self):
        with patch.object(httpx.AsyncClient, "post") as post:
            photo = example("banana")
            await ai.analyze_plant(photo)
            post.assert_not_called()
            post.side_effect = httpx.ReadTimeout("timeout")
            with self.assertRaises(ai.AnalysisUnavailable):
                await ai.analyze_plant(photo, use_cloud=True)
            post.side_effect = None
            post.return_value = httpx.Response(201, json={"result": prediction()},
                                               request=httpx.Request("POST", "https://plant.id"))
            report = await ai.analyze_plant(photo, "Banana", use_cloud=True)
            self.assertEqual(report["plant_name"], "Ginkgo biloba")
            self.assertEqual(report["user_label"], "Banana")
            self.assertEqual(post.call_args.kwargs["json"]["health"], "all")

    @patch.dict(os.environ, {"PLANT_ID_API_KEY": ""})
    async def test_missing_key(self):
        with self.assertRaises(ai.AnalysisUnavailable):
            await ai.analyze_plant(example("rose"), use_cloud=True)
