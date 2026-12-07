# AgriYield Ghana

A crop yield prediction system: it predicts yield with an uncertainty range, explains the prediction (SHAP), simulates what-if scenarios, flags low-yield risk and gives plain-language advice through an AI Farm Advisor. It includes the models, a REST API and a dashboard.

> **Data note:** the training data (`crop_yield.csv`) appears synthetic and is not specific to Ghana. The system is built so it can be retrained on real Ghana data. See `docs/model_card.md`.

## What is included
| Feature | Where |
|---|---|
| Data cleaning, EDA, model comparison, tuning (internship workflow) | `notebooks/crop_yield_analysis.ipynb` |
| LightGBM, prediction ranges, SHAP, what-if, AI advisor demo | `notebooks/02_advanced_modelling.ipynb` |
| Models, explanations, scenarios, advisor | `src/agriyield/` |
| REST API (FastAPI): `/predict`, `/whatif`, `/advise`, `/report`, `/health` | `api/main.py`, `docs/api.md` |
| Dashboard (Streamlit), talks to the API | `app/streamlit_app.py`, `docs/user_guide.md` |
| **Single-file web app** in English and Twi (no API needed; for sharing online) | `hosted/streamlit_app.py`, `docs/deployment.md` |
| Advisor knowledge base (crop and farm notes) | `knowledge_base/` |
| Twi language version (screen text, advice, PDF) a speaker that reads the advice aloud, and **voice input** (the farmer speaks Twi, the app translates, predicts and answers in Twi) | `src/agriyield/i18n.py`, `docs/twi_translations.md` |
| Tests (51) and CI | `tests/`, `.github/workflows/ci.yml` |

```
data -> train (scripts/train.py) -> models/model_bundle.json
                                         |
 Dashboard (Streamlit)  <--HTTP-->  API (FastAPI)  --> model + SHAP + what-if
                                         |
                                  AI Advisor: facts + knowledge notes -> LLM -> guardrail checks -> advice
                                              (template answer if no key, error or failed check)
```

## Quick start (Windows, VS Code)
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```
1. Put `crop_yield.csv` in `data/raw_data/`.
2. `python scripts/train.py` trains and saves the models (about a minute).
3. Run it in one of two ways:
   - `python run_demo.py` starts the API and the dashboard together (http://localhost:8501).
   - `streamlit run hosted/streamlit_app.py` runs the single-file app, which needs no API. This is the version to put online.
4. `pytest` runs the tests (they use generated data, so they do not need the CSV).

A trained model (`models/model_bundle.json`) is included, so step 2 is only needed if you want to retrain.

### Share it online
See `docs/deployment.md` for putting the single-file app on Streamlit Community Cloud (free).

In VS Code: open the folder, install the Python and Jupyter extensions, then pick your interpreter (Ctrl+Shift+P, "Python: Select Interpreter") and open a notebook.

### Switching on the AI advisor
Copy `.env.example` to `.env` and put your API key in it (never commit `.env`). Without a key the advisor returns safe template advice built from the model's results. Replies from the AI model are checked: every number must come from the model's facts, the main yield driver must be mentioned, and the disclaimer must be present; otherwise the template is used.

## Project structure
```
api/                 FastAPI service
app/                 Streamlit dashboard that uses the API
hosted/              single-file Streamlit app for online hosting
src/agriyield/       config, data, modeling, explain (SHAP), scenarios, advisor, pdf_report
scripts/train.py     trains and saves the models (models/model_bundle.json)
knowledge_base/      notes used to ground the advisor
notebooks/           01 workflow notebook, 02 advanced modelling notebook
tests/               pytest suite
docs/                api, model card, data dictionary, user guide, deployment
visuals/             saved charts
run_demo.py          starts API and dashboard together
```

## Git workflow (solo)
`main` is stable; work on `feature/<task>` branches and merge by pull request; track tasks as GitHub Issues with the labels `core`, `differentiator` and `stretch`; tag releases (`v0.1` ... `v1.0`). The CI workflow runs the tests on every push.

## Limitations and next steps
- Synthetic, non-Ghana data; no year or district, so validation by year or region is not possible yet.
- Retrain on real Ghana yield data (district yields from the Ministry of Food and Agriculture, CHIRPS rainfall, NASA POWER weather, SoilGrids soil) and add crop, region and soil as features.
- Replace the starter notes in `knowledge_base/` with official crop guides, and test the advisor with extension officers.
- The Twi wording is a first draft and needs checking by a Twi speaker (`docs/twi_translations.md`).
- Not built: the regional risk map (the dataset has no location information).
