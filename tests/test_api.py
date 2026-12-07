FARM = {"crop": "Maize", "rainfall_mm": 300, "temperature_celsius": 28, "fertilizer_used": False, "irrigation_used": False}


def test_health(client):
    r = client.get("/health").json()
    assert r["status"] == "ok" and r["model_loaded"] and r["llm_configured"] is False


def test_predict(client):
    r = client.post("/predict", json=FARM).json()
    assert r["low"] <= r["expected"] <= r["high"] and 0 <= r["p_low"] <= 1 and len(r["drivers"]) == 4
    assert r["drivers"][0]["feature"] == "Rainfall_mm"


def test_predict_validates_input(client):
    assert client.post("/predict", json={**FARM, "crop": "Pineapple"}).status_code == 422
    assert client.post("/predict", json={**FARM, "rainfall_mm": -5}).status_code == 422
    assert client.post("/predict", json={"crop": "Maize"}).status_code == 422


def test_predict_warns_when_extrapolating(client):
    assert client.post("/predict", json={**FARM, "rainfall_mm": 2000}).json()["warnings"]


def test_whatif(client):
    r = client.post("/whatif", json=FARM).json()
    names = [s["name"] for s in r["scenarios"]]
    assert "Start irrigation" in names and r["rainfall_curve"]
    assert next(s for s in r["scenarios"] if s["name"] == "Start irrigation")["delta"] > 0


def test_whatif_custom_scenario(client):
    r = client.post("/whatif", json={**FARM, "scenarios": {"Wet year": {"rainfall_mm": 800}}}).json()
    assert [s["name"] for s in r["scenarios"]] == ["Wet year"] and r["scenarios"][0]["delta"] > 0


def test_advise_uses_template_without_api_key(client):
    r = client.post("/advise", json=FARM).json()
    assert r["advice"]["source"] == "template" and "extension officer" in r["advice"]["text"] and r["advice"]["sources"]


def test_report_is_a_pdf(client):
    r = client.post("/report", json=FARM)
    assert r.status_code == 200 and r.content[:4] == b"%PDF"


def test_advise_and_report_in_twi(client):
    r = client.post("/advise?lang=tw", json=FARM).json()
    assert r["advice"]["lang"] == "tw" and "Nea yɛhwɛ kwan" in r["advice"]["text"]
    pdf = client.post("/report?lang=tw", json=FARM)
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    assert client.post("/advise?lang=fr", json=FARM).status_code == 422
