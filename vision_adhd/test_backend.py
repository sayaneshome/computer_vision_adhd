"""Tests for the FastAPI backend: JSON adapters + scoring endpoints."""
import os
import tempfile

os.environ.setdefault("NEUROGAZE_DB", os.path.join(tempfile.gettempdir(), "ng_test.db"))

from fastapi.testclient import TestClient

from backend.main import app
from backend import demo
from backend.adapters import build_task_results
from backend.schemas import ScoreRequest
from src.features.extractor import FeatureExtractor


client = TestClient(app)


def test_adapters_build_all_tasks():
    req = ScoreRequest(**demo.generate("control"))
    results = build_task_results(req.tasks_json())
    assert set(results) == {"fixation", "prosaccade", "antisaccade", "pursuit", "distractor"}
    feats = FeatureExtractor().compute(results)
    # every biomarker should be a real number for a full demo session
    arr = feats.to_array()
    assert arr.shape == (7,)
    assert not any(v != v for v in arr)  # no NaNs


def test_missing_task_becomes_none():
    results = build_task_results({"fixation": {"gaze": [{"t": 0, "x": 0.5, "y": 0.5}]}})
    assert results["fixation"] is not None
    assert results["prosaccade"] is None


def test_health_and_config():
    assert client.get("/api/health").json()["status"] == "ok"
    cfg = client.get("/api/config").json()
    assert len(cfg["biomarkers"]) == 7
    assert "tasks" in cfg and "risk" in cfg


def test_score_endpoint_roundtrip():
    r = client.post("/api/score", json=demo.generate("adhd"))
    assert r.status_code == 200, r.text
    body = r.json()
    assert 0 <= body["risk"]["composite_score"] <= 100
    assert len(body["risk"]["feature_insights"]) == 7
    sid = body["session_id"]

    # it persisted and is listable
    assert any(s["session_id"] == sid for s in client.get("/api/sessions").json())

    # PDF report renders
    pdf = client.get(f"/api/sessions/{sid}/report.pdf")
    assert pdf.status_code == 200
    assert pdf.content[:4] == b"%PDF"


def test_demo_endpoint():
    assert client.post("/api/demo/control").status_code == 200
    assert client.post("/api/demo/bogus").status_code == 400
