# Putting AgriYield online (Streamlit Community Cloud, free)

The hosted version is **one file**, `hosted/streamlit_app.py`. It loads the trained model directly, so you do not need to host the API separately. The trained model is `models/model_bundle.json` (about 2 MB, plain text, independent of library versions), so it can be committed to GitHub.

## 1. Check it works on your computer
```
streamlit run hosted/streamlit_app.py
```

## 2. Put the project on GitHub
Do this from the folder that contains `run_demo.py` (the project root). Keep the project outside OneDrive, for example `C:\Projects\AgriYield`.

1. Create an empty repository on github.com (no README, no .gitignore).
2. In the VS Code terminal, inside the project root:
   ```
   git init
   git add .
   git status
   ```
   Check that the list does **not** include `.env`, `crop_yield.csv` or any `secrets.toml`, and **does** include `models/model_bundle.json`. The `.gitignore` file already excludes the first three.
3. Then:
   ```
   git commit -m "AgriYield"
   git branch -M main
   git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPO.git
   git push -u origin main
   ```

## 3. Deploy
1. Go to https://share.streamlit.io and sign in with GitHub.
2. Click **Create app**, pick your repository and branch `main`.
3. **Main file path:** `hosted/streamlit_app.py`
4. Open **Advanced settings**: choose Python **3.11**. To switch on the AI advisor, paste this in **Secrets** (optional):
   ```
   ANTHROPIC_API_KEY = "your-key-here"
   ```
5. Click **Deploy**. The first build takes a few minutes. You get a link like `https://your-name.streamlit.app` to share.

The build installs `hosted/requirements.txt` (a short list that leaves out Jupyter, XGBoost and SHAP).

## 4. After deploying
- **Updating:** change files, then `git add .`, `git commit -m "update"`, `git push`. The app redeploys by itself.
- **Retraining:** run `python scripts/train.py`, then commit the new `models/model_bundle.json`.
- **Sleeping:** free apps go to sleep when nobody visits; the first visitor presses a button to wake it.

## 5. Protect your API credit
- Keep the key only in **Secrets**, never in the code or in a file on GitHub. If it leaks, delete it in the Anthropic console and make a new one.
- The app allows at most 5 AI replies per visitor session (`MAX_AI_CALLS_PER_SESSION` in Secrets changes it). After that, standard advice is shown.
- Set a monthly spending limit in the Anthropic console.
- To run without AI, leave the key out; the app shows standard advice and everything else still works.
