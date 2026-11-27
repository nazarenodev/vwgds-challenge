import pytest


@pytest.fixture(autouse=True)
def aws_test_env(monkeypatch):
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "testing")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "testing")
    monkeypatch.setenv("AWS_DEFAULT_REGION", "eu-west-1")
    monkeypatch.setenv("TABLE_NAME", "greetings-test")
    monkeypatch.setenv("BUCKET_NAME", "reports-test")