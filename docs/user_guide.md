# Dashboard user guide

1. Run `python run_demo.py`. The dashboard opens at http://localhost:8501.
2. (Optional, needs a Khaya key) Open **Speak your farm conditions (Twi)**, record your voice, press **Understand my voice**, and check the values it fills in.
   Use the **Language / Kasa** switch at the top to choose English or Twi. Then choose the **crop**, move the **rainfall** and **temperature** sliders, and tick **Fertiliser applied** and **Irrigation used** if they apply. Press **Predict yield**.
3. Read the results:
   - **Expected yield** and its **90% range**. The real yield should fall inside the range about 9 times out of 10.
   - **Chance of low yield** (below 3.0 t/ha) and the **risk level**.
   - **Why this prediction**: green bars raise yield, red bars lower it, compared with a typical farm.
   - **What if...?**: how the yield changes with irrigation, fertiliser, or less or more rain.
   - **AI Farm Advisor**: advice in plain language, with a **speaker button** that reads it aloud (English works in any browser; Twi needs a Khaya key, see `docs/twi_translations.md`).
   - (more about the advice:) A note under it says whether it came from the AI model or the standard template.
4. Press **Download advisory (PDF)** to keep a one-page summary.

If the dashboard says it cannot reach the API, start the API (`uvicorn api.main:app`) or use `python run_demo.py`.
To switch on the AI model, copy `.env.example` to `.env` and put your key in it. Without a key, standard advice is used.
