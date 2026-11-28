"""Latitude and longitude must be valid coordinates. The chart library accepts
out-of-range values silently, so the service has to reject them at the boundary."""
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

CHART = dict(
    name="Range", year=1990, month=6, day=15, hour=12, minute=0,
    lat=12.97, lng=77.59, tz_str="Asia/Kolkata",
)


def test_valid_coordinates_are_accepted():
    assert client.post("/calculate", json=CHART).status_code == 200


def test_latitude_above_90_is_rejected():
    assert client.post("/calculate", json={**CHART, "lat": 95}).status_code == 422


def test_latitude_below_minus_90_is_rejected():
    assert client.post("/calculate", json={**CHART, "lat": -91}).status_code == 422


def test_longitude_above_180_is_rejected():
    assert client.post("/calculate", json={**CHART, "lng": 200}).status_code == 422


def test_poles_and_antimeridian_are_accepted():
    assert client.post("/calculate", json={**CHART, "lat": 90, "lng": -180}).status_code == 200
    assert client.post("/calculate", json={**CHART, "lat": -90, "lng": 180}).status_code == 200
