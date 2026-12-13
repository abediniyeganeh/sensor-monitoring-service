import pytest
from fastapi.testclient import TestClient

from app.database import get_db, get_connection, init_db
from app.main import app


@pytest.fixture
def database_path(tmp_path):
    path = tmp_path / "test_sensors.db"
    init_db(path)
    return path


@pytest.fixture
def client(database_path):
    def override_get_db():
        connection = get_connection(database_path)
        try:
            yield connection
        finally:
            connection.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
