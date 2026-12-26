import pytest
from fastapi.testclient import TestClient

from citypulse import store
from citypulse.api import app

needs_data = pytest.mark.skipif(not store.table_path("anomalies").exists(), reason="tables not built")
client = TestClient(app)


def test_health():
    assert client.get("/health").json()["status"] == "ok"


@needs_data
def test_endpoints_return_data():
    for path in ("/api/sites", "/api/sites/9083/series", "/api/sites/9083/signature", "/api/anomalies",
                 "/api/events", "/api/plazas", "/api/regions", "/api/results/exp3_kumbh"):  # fmt: skip
        r = client.get(path)
        assert r.status_code == 200 and len(r.json()) > 0, path
    region = client.get("/api/regions").json()[0]
    assert client.get(f"/api/regions/{region}/report").json()["plazas_latest"] > 0


@needs_data
def test_bad_requests_are_rejected():
    assert client.get("/api/sites/1/series").status_code == 404
    assert client.get("/api/sites/9083/series?start=2022-01-01&end=2025-01-01").status_code == 422
    assert client.get("/api/results/..%2F..%2Fpyproject").status_code in (404, 422)
    assert client.get("/api/regions/nowhere/report").status_code == 404
    assert client.get("/api/anomalies?limit=0").status_code == 422
