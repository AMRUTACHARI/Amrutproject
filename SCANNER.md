# FLORAai scanner update

This update is for AMRUTACHARI/Amrutproject at cf0e148. The ZIP contains the changed files, including the production React bundle served by FastAPI.

## Install in a fresh checkout

Extract the ZIP into a separate folder. In Terminal inside the extracted folder run the following commands.

```sh
git clone https://github.com/AMRUTACHARI/Amrutproject.git flora-test
cd flora-test
git switch -c scanner-update cf0e148
cp -R ../backend ../frontend ../README.md ../SCANNER.md .
git status --short
```

Keep any existing deployment settings private. Add PLANT_ID_API_KEY through your hosting provider's environment settings or a local backend/.env file. Get a key for plant.id with health assessment from https://www.kindwise.com/plant-id. Each opt-in photo can consume provider credits. Review the provider's pricing and photo retention terms before use. Keep the key out of frontend variables, chat and Git. Ensure JWT_SECRET, ADMIN_EMAIL and ADMIN_PASSWORD are set to private values before deployment, and configure MongoDB for persistent history. Never use the repository's default credentials in production.

With Docker Desktop running, create backend/.env from backend/.env.example in the fresh checkout, fill in your settings, then run `docker compose up --build backend`. Visit http://localhost:8001. The backend serves the included React build. The existing Compose configuration publishes database and web ports, so use a trusted local environment.

For Vercel, preview the changed branch with the existing project configuration and backend settings. Check that /api/scanner returns {"cloud":true} when configured. This tests key presence only. Sign up with a test account and try a photo. Confirm the opt-in control appears and test an actual request before promoting the build. A rejected key, timeout or malformed provider response produces an error instead of a local disease prediction.

## Interpreting reports

Local comparison shows visually similar examples based on colour and layout. Even non-plant objects may resemble a reference. The feature does not recognise novel species or assess disease. A typed label is saved separately.

Cloud mode sends a resized JPEG without original EXIF metadata to Plant.id when selected. The backend stores a copy in scan history. A species needs a model score of 0.70 and a lead of 0.20 over the runner-up. A possible condition also requires a low healthy score (0.20 or less). These are provisional display thresholds, not measured accuracy. An inconclusive result should prompt another observation. A photograph cannot rule out hidden disease. No treatment is automatically prescribed.

## Verify

From backend, run `python -m unittest discover -s tests -p test_scanner.py` after installing requirements. These tests use local photos and simulated API responses.

To measure real performance, use new, independently labelled images from separate plants, including healthy and diseased plants and species outside the catalogue. Avoid training examples and duplicate plants. Export JSON from History and create labels.csv with the columns below. Include only Plant.id scan IDs. Leave missing labels blank. Use verified scientific names, healthy or unhealthy, and standardised condition names. Review spelling and synonyms before scoring.

```csv
id,species,health,condition
```

Run `python evaluate_scans.py floraai-plant-scans.json labels.csv`. It compares exact names ignoring case, reports unanswered cases separately, and performs no uploads. Report prediction coverage alongside accuracy. No independent accuracy measurement has been completed for this release.
