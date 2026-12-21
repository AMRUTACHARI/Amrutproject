"""Fit the Indian nearest-centroid head from the Kaggle ZIP. See SCANNER.md."""
import argparse
from collections import Counter, defaultdict
import io
import random
from zipfile import ZipFile

import numpy as np
from PIL import Image

import local_models as model


def split(archive):
    groups = defaultdict(list)
    seen = set()
    for item in archive.infolist():
        if item.filename.lower().endswith((".jpg", ".jpeg", ".png")) and item.CRC not in seen:
            groups[item.filename.split("/")[-2]].append(item)
            seen.add(item.CRC)
    rng = random.Random(42)
    for items in groups.values():
        rng.shuffle(items)
    if len(groups) != 40 or min(map(len, groups.values())) < 90:
        raise ValueError("Expected the 40-group dataset with at least 90 distinct files per group")
    return groups


def display(label):
    return {"Aloevera": "Aloe vera", "Avacado": "Avocado", "Gauva": "Guava",
            "Pappaya": "Papaya", "Tulasi": "Tulsi", "Nooni": "Noni"}.get(label, label.replace("_", " "))


def photo(archive, item):
    with Image.open(io.BytesIO(archive.read(item))) as im:
        return im.convert("RGB")


def run(archive, evaluate):
    groups = split(archive)
    if evaluate:
        metrics = Counter()
        for label, items in groups.items():
            for item in items[80:90]:
                name = model.identify(photo(archive, item))["plant_name"]
                metrics["correct" if name == display(label) else
                        "uncertain" if name == "Unidentified plant" else "wrong"] += 1
        print(metrics)
        return

    centers, names = [], []
    for label, items in sorted(groups.items()):
        vectors = [model.species_features(photo(archive, i))[1] for i in items[:80]]
        center = np.mean(vectors, axis=0)
        centers.append(center / np.linalg.norm(center))
        names.append(display(label))
    np.savez(model.ROOT / "india.npz", centers=centers, names=names)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("zipfile")
    parser.add_argument("--evaluate", action="store_true")
    args = parser.parse_args()
    with ZipFile(args.zipfile) as archive:
        run(archive, args.evaluate)
