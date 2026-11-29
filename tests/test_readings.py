def sample_reading(**overrides):
    data = {
        "sensor_id": "S001",
        "timestamp": "2026-10-11T08:00:00",
        "value": 24.5,
        "status": "OK",
    }
    data.update(overrides)
    return data


def test_create_reading(client):
    response = client.post("/readings/", json=sample_reading())
    assert response.status_code == 201
    assert response.json()["sensor_id"] == "S001"
    assert response.json()["value"] == 24.5


def test_list_and_filter_readings(client):
    client.post("/readings/", json=sample_reading())
    client.post("/readings/", json=sample_reading(sensor_id="S002"))

    all_response = client.get("/readings/")
    filtered_response = client.get("/readings/?sensor_id=S001&limit=1")

    assert all_response.status_code == 200
    assert len(all_response.json()) == 2
    assert len(filtered_response.json()) == 1
    assert filtered_response.json()[0]["sensor_id"] == "S001"


def test_invalid_reading_is_rejected(client):
    response = client.post("/readings/", json=sample_reading(status="BROKEN"))
    assert response.status_code == 422


def test_suspicious_value_is_stored(client):
    response = client.post("/readings/", json=sample_reading(value=120))
    assert response.status_code == 201
    assert response.json()["value"] == 120
