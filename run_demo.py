"""Start the API and the dashboard together:   python run_demo.py      (Ctrl+C to stop)"""
import os, subprocess, sys, time, urllib.request, webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from agriyield.config import MODEL_PATH

if not MODEL_PATH.exists():
    print("No trained model found - training now (about a minute)...")
    if subprocess.call([sys.executable, str(ROOT / "scripts" / "train.py")], cwd=ROOT) != 0:
        sys.exit("Training failed. Put crop_yield.csv in data/raw_data/ and try again.")

env = {**os.environ, "STREAMLIT_BROWSER_GATHER_USAGE_STATS": "false"}
api = subprocess.Popen([sys.executable, "-m", "uvicorn", "api.main:app", "--port", "8000"], cwd=ROOT, env=env)
try:
    for _ in range(60):
        try:
            urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=1); break
        except Exception:
            time.sleep(0.5)
    app = subprocess.Popen([sys.executable, "-m", "streamlit", "run", "app/streamlit_app.py", "--server.port", "8501",
                            "--server.headless", "true"], cwd=ROOT, env=env)
    time.sleep(3)
    print("\nDashboard: http://localhost:8501     API docs: http://127.0.0.1:8000/docs     (Ctrl+C to stop)\n")
    webbrowser.open("http://localhost:8501")
    app.wait()
except KeyboardInterrupt:
    pass
finally:
    for p in (locals().get("app"), api):
        if p and p.poll() is None:
            p.terminate()
