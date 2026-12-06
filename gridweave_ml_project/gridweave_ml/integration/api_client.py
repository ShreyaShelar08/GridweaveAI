"""Client for Srushti's FastAPI backend. Field names follow her openapi.json (checked in tests/test_api_contract.py)."""
from __future__ import annotations

import logging
import os
import time

import requests

from ..config import get_settings

log = logging.getLogger("gridweave_ml")


class ApiError(RuntimeError):
    """The backend answered with an HTTP error. `.status` is the HTTP status code."""

    def __init__(self, message: str, status: int):
        super().__init__(message)
        self.status = status


class GridWeaveClient:
    def __init__(self, base_url: str | None = None, email: str | None = None, password: str | None = None, session=None):
        s = get_settings()
        self.base = (base_url or s.api_base).rstrip("/")
        self.email, self.password = email or s.api_email, password or s.api_password
        self.http = session or requests.Session()
        self.tokens: dict | None = None
        self.timeout = float(os.environ.get("GW_API_TIMEOUT", "240"))          # seconds to wait for one backend answer
        self.batch_size = int(os.environ.get("GW_BATCH_SIZE", "100"))          # readings per request

    # -- auth ---------------------------------------------------------------------------------
    def login(self) -> dict:
        r = self.http.post(f"{self.base}/auth/login", data={"username": self.email, "password": self.password}, timeout=30)
        r.raise_for_status()
        self.tokens = r.json()
        return self.tokens

    def _request(self, method: str, path: str, **kw):
        if not self.tokens:
            self.login()
        for attempt in (1, 2):
            try:
                r = self.http.request(method, f"{self.base}{path}", headers={"Authorization": f"Bearer {self.tokens['access_token']}"},
                                      timeout=self.timeout, **kw)
            except requests.exceptions.ReadTimeout:
                raise RuntimeError(f"{method} {path}: the backend did not answer within {self.timeout:.0f} s. It may still be saving "
                                   "the data. Run the same command again (duplicates are skipped), or use smaller batches: "
                                   "set GW_BATCH_SIZE=25 in .env") from None
            if r.status_code == 401 and attempt == 1:       # token expired: log in again once
                self.login()
                continue
            if not r.ok:
                try:
                    detail = r.json().get("detail")
                except Exception:
                    detail = r.text[:200]
                raise ApiError(f"{method} {path} -> HTTP {r.status_code}: {detail}", r.status_code)
            return r.json() if r.content else None

    # -- reads --------------------------------------------------------------------------------
    def me(self) -> dict: return self._request("GET", "/auth/me")
    def plants_mine(self) -> list[dict]: return self._request("GET", "/plants/mine")
    def plants_marketplace(self) -> list[dict]: return self._request("GET", "/plants/marketplace")
    def buyers(self) -> list[dict]: return self._request("GET", "/buyers")
    def contracts(self) -> list[dict]: return self._request("GET", "/contracts")
    def invoices(self) -> list[dict]: return self._request("GET", "/billing/invoices")

    def plants(self) -> list[dict]:
        """Plants this account may see: own plants (seller) or the marketplace (others)."""
        try:
            own = self.plants_mine()
            if own:
                return own
        except RuntimeError:
            pass
        return self.plants_marketplace()

    # -- writes -------------------------------------------------------------------------------
    @staticmethod
    def reading_item(plant_id: int, ts, generated_kwh: float, delivered_kwh: float, source: str = "gridweave_ml") -> dict:
        return {"plant_id": int(plant_id), "timestamp": ts.isoformat(), "kwh_generated": round(float(generated_kwh), 4),
                "kwh_delivered": round(float(delivered_kwh), 4), "source": source}

    MAX_REJECTED = 5      # if more single readings than this are rejected, something is really wrong: stop

    def _send_chunk(self, chunk: list[dict], rejected: list[dict]) -> dict:
        """Send one chunk. A server error (HTTP 5xx) is retried; if it persists the chunk is split in half again and again
        until the single reading that the backend cannot store is found. Everything else is still saved."""
        for attempt in range(3):
            try:
                return self._request("POST", "/readings/bulk", json={"items": chunk})
            except ApiError as e:
                if e.status < 500:
                    raise                                           # a 4xx means OUR payload is wrong: do not hide it
                log.warning("backend error %s on %d readings (try %d/3)", e.status, len(chunk), attempt + 1)
                time.sleep(2 * (attempt + 1))
        if len(chunk) == 1:
            rejected.append(chunk[0])
            if len(rejected) > self.MAX_REJECTED:
                raise ApiError("the backend keeps failing on /readings/bulk (more than 5 readings rejected). Read the backend terminal for the error.", 500)
            return {"inserted": 0, "skipped_duplicates": 0}
        mid = len(chunk) // 2
        a, b = self._send_chunk(chunk[:mid], rejected), self._send_chunk(chunk[mid:], rejected)
        return {"inserted": a["inserted"] + b["inserted"], "skipped_duplicates": a["skipped_duplicates"] + b["skipped_duplicates"]}

    def push_readings(self, items: list[dict], batch: int | None = None) -> dict:
        """POST /readings/bulk in batches; duplicates are skipped by the backend (safe to re-run).
        Returns {inserted, skipped_duplicates, rejected: [readings the backend could not store]}."""
        batch = batch or self.batch_size
        total = {"inserted": 0, "skipped_duplicates": 0, "rejected": []}
        n_batches = max(1, -(-len(items) // batch))
        for k, i in enumerate(range(0, len(items), batch), start=1):
            r = self._send_chunk(items[i: i + batch], total["rejected"])
            total["inserted"] += r["inserted"]
            total["skipped_duplicates"] += r["skipped_duplicates"]
            log.info("readings batch %d/%d done (%d new, %d already existed)", k, n_batches, r["inserted"], r["skipped_duplicates"])
        return total

    def generate_invoice(self, contract_id: int, period_start, period_end) -> dict:
        return self._request("POST", "/billing/generate", json={"contract_id": int(contract_id),
                             "period_start": str(period_start), "period_end": str(period_end)})
