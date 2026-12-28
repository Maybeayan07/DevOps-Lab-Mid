import pytest

from app import create_app, get_submissions


@pytest.fixture
def client(tmp_path):
    # Each test receives a different directory, even if DATA_DIR points to live data.
    portal = create_app({"TESTING": True, "DATA_DIR": tmp_path, "SEND_EMAIL": False})
    with portal.test_client() as test_client:
        yield test_client


def test_valid_submission(client):
    response = client.post("/", data={
        "name": "Test Student",
        "reg_no": "FA23-BAI-027",
        "title": "DevOps Lab Mid",
        "submission_url": "https://github.com"
    })

    assert response.status_code == 302
    submissions = get_submissions(client.application)
    assert len(submissions) == 1
    assert submissions[0]["reg_no"] == "FA23-BAI-027"
    assert b"Test Student" in client.get("/").data

    # A new Flask app instance must read the record from the same temporary database.
    restarted = create_app({"TESTING": True, "DATA_DIR": client.application.config["DATA_DIR"]})
    assert b"Test Student" in restarted.test_client().get("/").data


def test_missing_registration_number(client):
    response = client.post("/", data={
        "name": "Test Student",
        "reg_no": "",
        "title": "DevOps Lab Mid",
        "submission_url": "https://github.com"
    })

    assert response.status_code == 200
    assert b"All fields are required." in response.data
    assert get_submissions(client.application) == []


def test_invalid_submission_url(client):
    response = client.post("/", data={
        "name": "Test Student",
        "reg_no": "FA23-BAI-027",
        "title": "DevOps Lab Mid",
        "submission_url": "not-a-valid-url"
    })

    assert response.status_code == 200
    assert b"Please enter a valid HTTP or HTTPS URL." in response.data
    assert get_submissions(client.application) == []
