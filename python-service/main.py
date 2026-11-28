import os
import hmac

from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from datetime import date
from typing import Optional

from chart import calculate_chart
from dasha import calculate_dashas
from transits import calculate_transits
from muhurta import calculate_muhurta

app = FastAPI(title="Jyotish Coach Ephemeris Service")

# SEC-01: shared-secret auth so anyone who learns the deployed URL can't call
# /calculate, /dasha, /transits directly and bypass the Next.js rate limiter.
# Set EPHEMERIS_SHARED_SECRET the same in Next.js and this process
# (server-only env var, never NEXT_PUBLIC_*). If unset, auth is skipped —
# local `./start.sh` still works with zero extra setup. Docker Compose and
# the one-host image set EPHEMERIS_REQUIRE_SECRET=1 so the secret is
# required even on a private Docker network (non-negotiable #3).
_SHARED_SECRET = os.getenv("EPHEMERIS_SHARED_SECRET", "")


def _deployed() -> bool:
    """True on hosted runtimes or when an operator explicitly requires the secret."""
    return bool(
        os.getenv("RAILWAY_ENVIRONMENT")
        or os.getenv("RENDER")
        or os.getenv("FLY_APP_NAME")
        or os.getenv("K_SERVICE")
        or os.getenv("EPHEMERIS_REQUIRE_SECRET") == "1"
    )


if _deployed() and not _SHARED_SECRET:
    raise RuntimeError(
        "EPHEMERIS_SHARED_SECRET must be set on a deployed ephemeris service. "
        "Without it, anyone who learns this URL can bypass the Next.js rate limiter."
    )


def _verify_secret(x_ephemeris_secret: Optional[str] = Header(default=None)) -> None:
    if not _SHARED_SECRET:
        return
    if not x_ephemeris_secret or not hmac.compare_digest(x_ephemeris_secret, _SHARED_SECRET):
        raise HTTPException(status_code=401, detail="Invalid or missing service credentials")

# SCALE-03: restrict CORS to known origins instead of wildcard.
# Set ALLOWED_ORIGINS to the public Next origin (comma-separated).
# Defaults to localhost for local development. On one-host Docker the
# browser never talks to this service; Next.js does, server-side.
_raw = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000,http://localhost:3001")
ALLOWED_ORIGINS = [o.strip() for o in _raw.split(",") if o.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_methods=["GET", "POST"],       # only what the service actually uses
    allow_headers=["Content-Type", "X-Ephemeris-Secret"],
)


class ChartRequest(BaseModel):
    name: str
    year: int
    month: int
    day: int
    hour: int
    minute: int
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    tz_str: str


class DashaRequest(BaseModel):
    moon_abs_pos: float
    birth_year: int
    birth_month: int
    birth_day: int
    natal_planet_signs: Optional[dict[str, int]] = None


class TransitRequest(BaseModel):
    natal_asc_sign_num: int
    tz_str: str = "UTC"
    natal_moon_sign_num: Optional[int] = None


class MuhurtaRequest(BaseModel):
    year: int
    month: int
    day: int
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    tz_str: str
    city: str = ""


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/calculate", dependencies=[Depends(_verify_secret)])
def calculate(req: ChartRequest):
    try:
        return calculate_chart(
            req.name, req.year, req.month, req.day,
            req.hour, req.minute, req.lat, req.lng, req.tz_str,
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/dasha", dependencies=[Depends(_verify_secret)])
def dasha(req: DashaRequest):
    try:
        birth = date(req.birth_year, req.birth_month, req.birth_day)
        return calculate_dashas(req.moon_abs_pos, birth, req.natal_planet_signs)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/transits", dependencies=[Depends(_verify_secret)])
def transits(req: TransitRequest):
    try:
        return calculate_transits(req.natal_asc_sign_num, req.tz_str, req.natal_moon_sign_num)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/muhurta", dependencies=[Depends(_verify_secret)])
def muhurta(req: MuhurtaRequest):
    try:
        return calculate_muhurta(req.year, req.month, req.day, req.lat, req.lng, req.tz_str, req.city)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
