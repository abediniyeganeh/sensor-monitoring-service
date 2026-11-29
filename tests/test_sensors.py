def test_list_sensors(client):
    client.post(
        "/readings/",
        json={
            "sensor_id": "S001",
            "timestamp": "2026-10-11T08:00:00",
            "value": 24.5,
            "status": "OK",
        },
    )
    response = client.get("/sensors/")
    assert response.status_code == 200
    assert response.json() == [{"sensor_id": "S001", "reading_count": 1}]


def test_unknown_sensor_returns_404(client):
    response = client.get("/sensors/UNKNOWN")
    assert response.status_code == 404


def test_sensor_statistics(client):
    readings = [
        {"sensor_id": "S001", "timestamp": "2026-10-11T08:00:00", "value": 20, "status": "OK"},
        {"sensor_id": "S001", "timestamp": "2026-10-11T09:00:00", "value": 120, "status": "WARNING"},
        {"sensor_id": "S001", "timestamp": "2026-10-11T10:00:00", "value": 40, "status": "ERROR"},
    ]
    for reading in readings:
        assert client.post("/readings/", json=reading).status_code == 201

    response = client.get("/sensors/S001/statistics")
    assert response.status_code == 200
    data = response.json()
    assert data["total_readings"] == 3
    assert data["mean_value"] == 60
    assert data["min_value"] == 20
    assert data["max_value"] == 120
    assert data["ok_count"] == 1
    assert data["warning_count"] == 1
    assert data["error_count"] == 1
    assert data["suspicious_count"] == 1


def test_data_persists_in_same_database_file(tmp_path):
    from app.database import get_connection, init_db
    from app.crud import create_reading
    from app.schemas import ReadingCreate
    from datetime import datetime

    database_file = tmp_path / "persistent.db"
    init_db(database_file)

    with get_connection(database_file) as connection:
        create_reading(
            connection,
            ReadingCreate(
                sensor_id="S009",
                timestamp=datetime.fromisoformat("2026-10-11T08:00:00"),
                value=10,
                status="OK",
            ),
        )

    with get_connection(database_file) as connection:
        row = connection.execute(
            "SELECT sensor_id FROM readings WHERE sensor_id = ?", ("S009",)
        ).fetchone()

    assert row is not None
    assert row["sensor_id"] == "S009"
