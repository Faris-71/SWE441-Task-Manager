import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import database
import services
from models import Base


@pytest.fixture
def client(tmp_path, monkeypatch):
    # Create an isolated temporary test database
    test_db = tmp_path / "test_tasks.db"

    test_engine = create_engine(
        f"sqlite:///{test_db.as_posix()}",
        echo=False,
        future=True,
    )

    TestSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
        future=True,
    )

    # Redirect database operations to the test database
    monkeypatch.setattr(database, "engine", test_engine)
    monkeypatch.setattr(database, "SessionLocal", TestSessionLocal)
    monkeypatch.setattr(services, "SessionLocal", TestSessionLocal)

    Base.metadata.create_all(bind=test_engine)

    from app import create_app

    app = create_app()
    app.config["TESTING"] = True

    try:
        with app.test_client() as client:
            yield client
    finally:
        test_engine.dispose()


# Test 1: Create and retrieve a task
def test_create_and_get_task(client):
    res = client.post(
        "/tasks",
        json={"title": "Test Task"}
    )

    assert res.status_code == 201

    data = res.get_json()
    assert data["title"] == "Test Task"

    res2 = client.get(f"/tasks/{data['id']}")

    assert res2.status_code == 200
    assert res2.get_json() == data


# Test 2: Update a task
def test_update_task(client):
    res = client.post(
        "/tasks",
        json={"title": "Old"}
    )

    task = res.get_json()

    res2 = client.put(
        f"/tasks/{task['id']}",
        json={"title": "New", "completed": True}
    )

    assert res2.status_code == 200

    updated = res2.get_json()

    assert updated["title"] == "New"
    assert updated["completed"] is True


# Test 3: Delete a task
def test_delete_task(client):
    res = client.post(
        "/tasks",
        json={"title": "ToDelete"}
    )

    task = res.get_json()

    res2 = client.delete(f"/tasks/{task['id']}")

    assert res2.status_code == 204

    res3 = client.get(f"/tasks/{task['id']}")

    assert res3.status_code == 404


# Test 4: Retrieve an empty task list
def test_empty_task_list(client):
    res = client.get("/tasks")

    assert res.status_code == 200
    assert res.get_json() == []


# Test 5: Retrieve a missing task
def test_get_missing_task(client):
    res = client.get("/tasks/99999")

    assert res.status_code == 404


# Test 6: Update a missing task
def test_update_missing_task(client):
    res = client.put(
        "/tasks/99999",
        json={"title": "Updated"}
    )

    assert res.status_code == 404


# Test 7: Delete a missing task
def test_delete_missing_task(client):
    res = client.delete("/tasks/99999")

    assert res.status_code == 404


# Test 8: Create a task without a title
def test_create_task_without_title(client):
    res = client.post(
        "/tasks",
        json={"completed": False}
    )

    assert res.status_code == 400


# Test 9: Create a task with an invalid deadline
def test_invalid_deadline(client):
    res = client.post(
        "/tasks",
        json={
            "title": "Invalid Deadline",
            "deadline": "invalid-date"
        }
    )

    assert res.status_code == 400


# Test 10: Create a task with a valid deadline
def test_create_task_with_deadline(client):
    res = client.post(
        "/tasks",
        json={
            "title": "Deadline Test",
            "deadline": "2026-12-15"
        }
    )

    assert res.status_code == 201
    assert res.get_json()["deadline"] == "2026-12-15"


# Test 11: Preserve deadline when updating title
def test_preserve_deadline(client):
    res = client.post(
        "/tasks",
        json={
            "title": "Original",
            "deadline": "2026-12-15"
        }
    )

    task = res.get_json()

    res2 = client.put(
        f"/tasks/{task['id']}",
        json={"title": "Updated"}
    )

    assert res2.status_code == 200
    assert res2.get_json()["deadline"] == "2026-12-15"