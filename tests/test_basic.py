"""
Basic tests for the Credit Decisioning Engine.
"""
import pytest
from src.utils import calculate_ltv


def test_health_check():
    """Test that the health endpoint returns expected response."""
    from src.app import app
    from fastapi.testclient import TestClient

    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_ltv_calculation():
    """Test basic LTV calculation."""
    ltv = calculate_ltv(25000, 30000)
    assert round(ltv, 1) == 83.3
