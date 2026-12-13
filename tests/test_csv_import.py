def upload_csv(client, content, mode="partial", filename="readings.csv"):
    return client.post(
        f"/readings/import?mode={mode}",
        files={"file": (filename, content, "text/csv")},
    )


def test_successful_csv_import(client):
    content = (
        "timestamp,sensor_id,value,status\n"
        "2026-11-20T10:00:00,SENSOR-01,25.5,OK\n"
        "2026-11-20T11:00:00,SENSOR-02,40,WARNING\n"
    )
    response = upload_csv(client, content)
    assert response.status_code == 200
    data = response.json()
    assert data["total_rows"] == 2
    assert data["successful"] == 2
    assert data["invalid"] == data["duplicates"] == data["suspicious"] == 0
    assert data["errors"] == []
    assert len(client.get("/readings/").json()) == 2


def test_partial_import_with_invalid_row(client):
    content = (
        "timestamp,sensor_id,value,status\n"
        "2026-11-21T10:00:00,SENSOR-01,25.5,OK\n"
        "2026-11-21T11:00:00,SENSOR-02,invalid,WARNING\n"
        "2026-11-21T12:00:00,SENSOR-03,40,OK\n"
    )
    response = upload_csv(client, content)
    data = response.json()
    assert response.status_code == 200
    assert data["total_rows"] == 3
    assert data["successful"] == 2
    assert data["invalid"] == 1
    assert len(client.get("/readings/").json()) == 2


def test_atomic_import_rolls_back_all_rows(client):
    content = (
        "timestamp,sensor_id,value,status\n"
        "2026-11-22T10:00:00,SENSOR-01,25.5,OK\n"
        "2026-11-22T11:00:00,SENSOR-02,invalid,WARNING\n"
        "2026-11-22T12:00:00,SENSOR-03,40,OK\n"
    )
    response = upload_csv(client, content, mode="atomic")
    data = response.json()
    assert response.status_code == 200
    assert data["total_rows"] == 3
    assert data["successful"] == 0
    assert data["invalid"] == 1
    assert len(client.get("/readings/").json()) == 0


def test_partial_import_detects_duplicate_inside_csv(client):
    content = (
        "timestamp,sensor_id,value,status\n"
        "2026-11-23T10:00:00,SENSOR-01,25,OK\n"
        "2026-11-23T10:00:00,SENSOR-01,30,WARNING\n"
        "2026-11-23T11:00:00,SENSOR-02,40,OK\n"
    )
    response = upload_csv(client, content)
    data = response.json()
    assert response.status_code == 200
    assert data["successful"] == 2
    assert data["duplicates"] == 1
    assert len(client.get("/readings/").json()) == 2


def test_partial_import_detects_existing_database_reading(client):
    client.post("/readings/", json={
        "sensor_id": "SENSOR-01", "timestamp": "2026-11-24T10:00:00",
        "value": 25, "status": "OK",
    })
    content = (
        "timestamp,sensor_id,value,status\n"
        "2026-11-24T10:00:00,SENSOR-01,30,WARNING\n"
        "2026-11-24T11:00:00,SENSOR-02,40,OK\n"
    )
    response = upload_csv(client, content)
    data = response.json()
    assert response.status_code == 200
    assert data["successful"] == 1
    assert data["duplicates"] == 1
    assert len(client.get("/readings/").json()) == 2


def test_suspicious_values_are_imported_and_counted(client):
    content = (
        "timestamp,sensor_id,value,status\n"
        "2026-11-25T10:00:00,SENSOR-01,120,WARNING\n"
        "2026-11-25T11:00:00,SENSOR-02,-5,ERROR\n"
    )
    response = upload_csv(client, content)
    data = response.json()
    assert response.status_code == 200
    assert data["successful"] == 2
    assert data["suspicious"] == 2
    assert len(client.get("/readings/").json()) == 2


def test_csv_import_rejects_invalid_header(client):
    content = (
        "sensor_id,timestamp,value,status\n"
        "SENSOR-01,2026-11-26T10:00:00,25,OK\n"
    )
    assert upload_csv(client, content).status_code == 400


def test_csv_import_rejects_empty_file(client):
    assert upload_csv(client, "").status_code == 400


def test_csv_import_rejects_non_csv_file(client):
    response = upload_csv(client, "some text", filename="readings.txt")
    assert response.status_code == 400


def test_atomic_import_rolls_back_duplicate_rows(client):
    content = (
        "timestamp,sensor_id,value,status\n"
        "2026-11-27T10:00:00,SENSOR-01,25,OK\n"
        "2026-11-27T10:00:00,SENSOR-01,30,WARNING\n"
    )
    response = upload_csv(client, content, mode="atomic")
    data = response.json()
    assert response.status_code == 200
    assert data["successful"] == 0
    assert data["duplicates"] == 1
    assert len(client.get("/readings/").json()) == 0



def test_csv_import_rejects_missing_file(client):
    response = client.post("/readings/import")
    assert response.status_code == 422


def test_csv_import_rejects_incomplete_row(client):
    content = (
        "timestamp,sensor_id,value,status\n"
        "2026-11-28T10:00:00,SENSOR-01,25\n"
    )
    response = upload_csv(client, content)
    assert response.status_code == 200
    data = response.json()
    assert data["invalid"] == 1
    assert data["successful"] == 0
    assert data["errors"][0]["row"] == 2


def test_csv_import_rejects_header_only_file(client):
    response = upload_csv(
        client, "timestamp,sensor_id,value,status\n"
    )
    assert response.status_code == 400


def test_csv_import_rejects_invalid_mode(client):
    response = upload_csv(
        client,
        "timestamp,sensor_id,value,status\n"
        "2026-11-29T10:00:00,SENSOR-01,25,OK\n",
        mode="unknown",
    )
    assert response.status_code == 400


def test_atomic_import_database_error_does_not_insert_partial_data(
    client, database_path
):
    import sqlite3

    with sqlite3.connect(database_path) as connection:
        connection.execute("""
            CREATE TRIGGER reject_selected_sensor
            BEFORE INSERT ON readings
            WHEN NEW.sensor_id = 'FAIL'
            BEGIN
                SELECT RAISE(ABORT, 'simulated database failure');
            END
        """)

    content = (
        "timestamp,sensor_id,value,status\n"
        "2026-11-30T10:00:00,SENSOR-01,25,OK\n"
        "2026-11-30T10:01:00,FAIL,30,OK\n"
    )
    response = upload_csv(client, content, mode="atomic")
    assert response.status_code == 500
    assert client.get("/readings/").json() == []



def test_csv_import_rejects_malformed_csv_quoting(client):
    content = (
        "timestamp,sensor_id,value,status\n"
        '2026-12-01T10:00:00,"SENSOR-01,25,OK\n'
    )
    response = upload_csv(client, content)
    assert response.status_code == 400
    assert client.get("/readings/").json() == []
