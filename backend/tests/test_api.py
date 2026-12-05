"""
FastAPI Integration Tests for VISTA-Bench.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from backend.app.main import app


client = TestClient(app)


def test_health_and_dashboard() -> None:
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    d = client.get("/api/dashboard")
    assert d.status_code == 200
    assert "total_images" in d.json()


def test_generate_scene_and_validate() -> None:
    r = client.post(
        "/api/scenes/generate",
        json={"family": "surface", "seed": 9001, "difficulty": "medium", "defect_density": 0.5, "occlusion_level": 0.0},
    )
    assert r.status_code == 200
    data = r.json()
    scene_id = data["scene"]["scene_id"]
    assert len(data["questions"]) >= 1

    v = client.get(f"/api/validation/{scene_id}")
    assert v.status_code == 200
    assert all(item["valid"] for item in v.json()["results"])


def test_experiments_providers_and_harbor_endpoints() -> None:
    assert client.get("/api/experiments").status_code == 200
    assert client.get("/api/models/providers").status_code == 200
    assert client.get("/api/harbor/tasks").status_code == 200
    ev = client.post("/api/evaluations/run", json={"provider": "mock", "model_id": "mock-vision-v1", "seed": 2026})
    assert ev.status_code == 200
    assert "accuracy" in ev.json()


def test_analytics_and_csv_export() -> None:
    r = client.get("/api/analytics")
    assert r.status_code == 200
    data = r.json()
    assert "family_distribution" in data
    assert "difficulty_distribution" in data
    assert "question_type_distribution" in data
    assert "failures" in data

    csv_r = client.get("/api/export/experiments.csv")
    assert csv_r.status_code in (200, 404)


def test_judge_mode_route() -> None:
    r = client.get("/judge")
    assert r.status_code == 200
    assert "VISTA-Bench" in r.text
