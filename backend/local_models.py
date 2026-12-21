"""Server-side inference. No network access or per-request downloads."""
import json
from functools import lru_cache
from pathlib import Path
from threading import Lock

import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).parent / "models" / "local"
SPECIES = json.loads((ROOT / "species.json").read_text())
CONDITIONS = json.loads((ROOT / "conditions.json").read_text())
CROPS = sorted({crop for crop, label in CONDITIONS if label != "healthy"})
with np.load(ROOT / "india.npz", allow_pickle=False) as india:
    NAMES, CENTERS = india["names"].tolist(), india["centers"]

# Bound CPU work and avoid parallel cold starts on small instances.
LOCK = Lock()


@lru_cache(maxsize=2)
def session(kind):
    import onnxruntime as ort
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    model = (ROOT / "crop.onnx").read_bytes() if kind == "crop" else b"".join(
        (ROOT / f"flora.part{i:02d}").read_bytes() for i in range(4))
    return ort.InferenceSession(model, options, providers=["CPUExecutionProvider"])


def tensor(image, mean, std):
    pixels = np.asarray(image, dtype=np.float32) / 255
    pixels = (pixels - np.asarray(mean, dtype=np.float32)) / np.asarray(std, dtype=np.float32)
    return np.ascontiguousarray(pixels.transpose(2, 0, 1)[None])


def softmax(logits):
    weights = np.exp(logits - logits.max())
    return weights / weights.sum()


def species_features(image):
    scaled = image.resize((512, 512), Image.Resampling.BICUBIC)
    batch = tensor(scaled, [.485, .456, .406], [.229, .224, .225])
    logits, features = session("flora").run(None, {"pixel_values": batch})
    return softmax(logits[0]), features[0] / max(1e-8, np.linalg.norm(features[0]))


def identify(image):
    result = dict(source="FLORAai · Plant identification", mode="identify", status="Unknown",
                  plant_name="Unidentified plant",
                  diagnosis="No clear match. Try a closer photo in daylight with leaves and flowers in focus.")
    views = [species_features(v) for v in (image, ImageOps.mirror(image))]
    similarity = np.stack([CENTERS @ x for _, x in views])
    scores = similarity.mean(0)
    best, second = scores.argsort()[-2:][::-1]
    if (scores[best] >= .74 and scores[best] - scores[second] >= .045
            and np.all(similarity.argmax(1) == best)):
        result.update(source="FLORAai · Indian plants", plant_name=NAMES[best], match=True,
                      diagnosis="The leaf resembles this Indian plant group. Check the leaf edges, stem and flowers to confirm. No disease assessment was made.")
        return result
    probs = np.stack([p for p, _ in views])
    avg = probs.mean(0)
    ranked = avg.argsort()[::-1][:3]
    top = ranked[0]
    if avg[top] >= .20 and np.all(probs.argmax(1) == top):
        result["candidates"] = [{"name": SPECIES[i][0], "score": float(avg[i])}
                                for i in ranked if avg[i] >= .05]
        if avg[top] >= .65 and probs[:, top].min() >= .50:
            name, family = SPECIES[top]
            result.update(plant_name=name, scientific_name=name, plant_family=family,
                          confidence=round(float(avg[top]) * 100, 1),
                          diagnosis="Both views suggest this species. Coverage is strongest for southwestern Europe. A similar-looking species may be missing from the model.")
    return result


def screen(image, crop):
    result = dict(source="FLORAai · Leaf screening", crop=crop, mode="health",
                  plant_name=f"{crop} (selected)", status="Unknown",
                  diagnosis="The photo and selected crop did not give a consistent result. Check the crop choice and retake a close-up of one leaf.")
    center = ImageOps.fit(image, (256, 256), method=Image.Resampling.BILINEAR).crop((16,16,240,240))
    full = ImageOps.mirror(image.resize((224,224), Image.Resampling.BILINEAR))
    scores = []
    for view in (center, full):
        batch = tensor(view, .5, .5)
        scores.append(softmax(session("crop").run(None, {"pixels": batch})[0][0]))
    index = scores[0].argmax()
    predicted, condition = CONDITIONS[index]
    if (crop != predicted or scores[1].argmax() != index or
            min(s[index] for s in scores) < .90):
        return result
    result["condition_score"] = round(float(np.mean([s[index] for s in scores])) * 100, 1)
    if condition == "healthy":
        result.update(status="Healthy", diagnosis="No obvious damage in this photo. The model only checks a limited set of conditions. Monitor new growth for changes.")
    else:
        result.update(status="Possible issue", condition=condition,
                      diagnosis="This resembles a labelled leaf pattern. Field photos can be misleading. Confirm with an agricultural extension officer before treatment.",
                      remedies=["Compare both sides of several leaves and photograph new symptoms.",
                                "Clean tools between plants. Avoid sharing cuttings until the cause is clear."])
    return result


def predict(image, crop):
    with LOCK:
        return screen(image, crop) if crop else identify(image)
