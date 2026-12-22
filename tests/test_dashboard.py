import pytest
from fastapi.testclient import TestClient

from backend import backend_api
from backend.datadog_logger import DatadogLogger
from scripts.make_sample import main as make_sample


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(backend_api, "STORE", tmp_path / "results")
    return TestClient(backend_api.app)


@pytest.fixture(scope="module")
def sample(tmp_path_factory):
    folder = tmp_path_factory.mktemp("sample")
    make_sample(folder)
    return folder


def check(client, sample, new, headers=None, **form):
    with open(sample / "churn_model.joblib", "rb") as m, open(sample / "old_data.csv", "rb") as o, \
            open(sample / new, "rb") as n:
        return client.post("/api/models/check", headers=headers,
                           files={"model_file": m, "reference_file": o, "current_file": n},
                           data={"target_column": "Churn", "model_name": "churn", **form})


def test_healthy_data(client, sample):
    data = check(client, sample, "new_data_healthy.csv").json()
    assert not data["degraded"] and not data["drift_analysis"]["drift_detected"]
    assert data["model_name"] == "churn"


def test_drifted_data(client, sample):
    data = check(client, sample, "new_data_drifted.csv").json()
    assert data["degraded"]
    assert data["drift_analysis"]["affected_features"] == ["MonthlyCharges"]
    assert client.get(f"/api/models/{data['model_id']}/results").json() == data
    summary = client.get("/api/metrics/dashboard").json()
    assert (summary["total_tests"], summary["models_degraded"]) == (1, 1)


def test_new_data_without_labels(client, sample):
    import pandas as pd
    pd.read_csv(sample / "new_data_healthy.csv").drop(columns="Churn").to_csv(sample / "no_labels.csv", index=False)
    data = check(client, sample, "no_labels.csv").json()
    assert data["metrics"] is None and data["reference_metrics"]["accuracy"] > 0.7


def test_errors_are_clear(client, sample):
    response = check(client, sample, "new_data_healthy.csv", target_column="nope")
    assert response.status_code == 400 and "nope" in response.json()["detail"]
    (sample / "bad.csv").write_text("a\n" + "1\n" * 50)
    assert "missing columns" in check(client, sample, "bad.csv").json()["detail"]
    assert client.get("/api/models/unknown/results").status_code == 404


def test_other_sites_cannot_upload(client, sample):
    assert check(client, sample, "new_data_healthy.csv", {"origin": "https://evil.example"}).status_code == 403


def test_datadog_requests(monkeypatch):
    from datadog_api_client.v1.api.events_api import EventsApi
    from datadog_api_client.v2.api.metrics_api import MetricsApi
    sent = []
    monkeypatch.setattr(MetricsApi, "submit_metrics", lambda self, body: sent.append(body))
    monkeypatch.setattr(EventsApi, "create_event", lambda self, body: sent.append(body))
    logger = DatadogLogger(api_key="test")
    assert logger.send_metrics({"psi": 0.3, "skipped": None})
    assert logger.send_alert("title", "critical", "text")
    assert sent[0].series[0].metric == "silent_killer.psi" and len(sent[0].series) == 1
    assert not DatadogLogger(api_key="").send_metrics({"psi": 1})
