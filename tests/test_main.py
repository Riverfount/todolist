"""Unit tests for the application factory (main.py)."""
import pytest
from fastapi import FastAPI

from main import create_app


def test_create_app_returns_fastapi_instance():
    app = create_app()
    assert isinstance(app, FastAPI)


def test_create_app_metadata():
    app = create_app()
    assert app.title == "TodoList API"
    assert app.version == "1.0.0"


def test_create_app_registers_expected_routes():
    app = create_app()
    paths = {route.path for route in app.routes}

    assert "/api/v1/users/" in paths
    assert "/api/v1/auth/login" in paths
    assert "/api/v1/tasks/" in paths
