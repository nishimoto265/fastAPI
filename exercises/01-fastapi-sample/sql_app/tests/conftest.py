import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from ..database import Base
from ..main import app, get_db

SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture()
def test_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(test_db):
    with TestClient(app) as client:
        yield client


@pytest.fixture()
def create_user_and_token(client):
    def _create_user(email: str = "user@example.com", password: str = "password"):
        response = client.post("/users/", json={"email": email, "password": password})
        assert response.status_code == 200, response.text
        data = response.json()
        user = data["user"]
        token = data["api_token"]
        return user["id"], token

    return _create_user


@pytest.fixture()
def auth_headers():
    def _auth_headers(token: str):
        return {"X-API-TOKEN": token}

    return _auth_headers
