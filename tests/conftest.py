import pytest
from fastapi.testclient import TestClient

from app.database import get_db, get_connection, init_db
from app.main import app


@pytest.fixture
def client(tmp_path):
    test_database = tmp_path / "test_sensors.db"
    init_db(test_database)

    def override_get_db():
        connection = get_connection(test_database)
        try:
            yield connection
        finally:
            connection.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
