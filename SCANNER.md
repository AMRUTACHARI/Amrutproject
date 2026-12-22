# FLORAai local scanner

The FastAPI process loads the bundled CPU models on first use. Photos are uploaded to FLORAai and saved to the signed-in user's history. The scanner never sends them to an external inference service. The web app still needs a network connection. Set a private, stable JWT_SECRET across deployments. If omitted, instances share a random signing key stored in the private MongoDB app_config collection. Admin seeding requires ADMIN_EMAIL and ADMIN_PASSWORD. Rotate any previously published defaults and review existing seeded accounts.

Install backend/requirements.txt under Python 3.12. Start the existing app with MongoDB and the included React build. Run the scanner tests from backend with `python -m unittest discover -s tests -p test_scanner.py`. GET /api/scanner reports the configured capabilities. A catalogue photo opens its reference entry and bypasses inference.

## Models and attribution

- [Pl@ntNet MobileNetV4 Conv S](https://huggingface.co/PlantNet/mobilenetv4-conv-s-plantclef2024/tree/119d3f3bf1ea7029e7248288b9ad5314fa02a0bc) uses 7,806 labels focused on southwestern Europe. The ONNX graph exposes a 1,280-dimensional embedding. Large weights use signed 8-bit values with per-output scales. The four flora.part files concatenate in index order. Source model and labels are distributed under Apache 2.0, included in backend/models/local/LICENSE.
- [Indian Medicinal Plant Image Dataset, Chirag Chauhan](https://www.kaggle.com/datasets/warcoder/indian-medicinal-plant-image-dataset), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). FLORAai uses 40 normalized feature centroids derived from 3,200 photos. Some common names have been standardised. No training photos are shipped. From backend run `python train_indian_plants.py leaves.zip` with the original archive to refit, then rerun with `--evaluate` to test. Each group uses 80 training and 10 evaluation files after exact duplicate filtering and deterministic shuffling. The former synthetic training script does not supply the live model.
- [PlantVillage MobileNetV2 by neghani](https://huggingface.co/neghani/plantvillage-mobilenetv2/tree/d33601185b32cf05b3942661b8d84ffb86dc48ec), Apache 2.0. Converted from safetensors to ONNX opset 17 with fixed 224 x 224 input and large weight tensors quantized as above. The 38 labels include healthy categories. Blueberry, raspberry and soybean have no disease examples and are excluded from health checks. Orange and squash lack a healthy class, so they can only return a possible issue or an inconclusive result.

## Reading results

Identification compares the original and mirrored photo. The Indian head requires a minimum mean cosine similarity of 0.74, a lead of 0.045 and consistent ranking. Otherwise the general model requires agreement, mean support of 0.65 and at least 0.5 in each view to name a species. Lower scores may still appear as suggestions. These thresholds do not guarantee rejection of every unfamiliar subject.

In a file-level check of 400 held-out Indian dataset photos, 332 matched the group label, 58 were inconclusive and 10 were incorrect. Similar plants or backgrounds may occur across the split. This is not a field accuracy estimate.

For health checks select the actual crop. A centre crop and a mirrored full view must agree with that crop and each other with scores of at least 0.90. Scores reflect the model's label preferences, not accuracy or disease severity. The source classifier performed poorly on its small external field test. In a smoke test on 15 PlantVillage examples, 14 matched their labels and one was rejected for quality. These photos may overlap training data. Never base treatment decisions on this screen alone.

To evaluate independent photos, export history JSON and prepare CSV columns id,species,health,condition with verified labels. Leave unverified fields empty. Use healthy or unhealthy for health. Run `python evaluate_scans.py export.json labels.csv` from backend. The script reports answered, correct and inconclusive counts using case-insensitive exact names.
