"""Async API client for Thingino devices."""

import asyncio
import json
from typing import Any

import aiohttp
from aiohttp import ClientTimeout

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    DEFAULT_TIMEOUT,
    JSON_ENDPOINT,
    LOGIN_ENDPOINT,
    MAX_RETRIES,
    RTSP_CONFIG_ENDPOINT,
)


class ThinginoApi:
    """Minimal API wrapper for Thingino devices."""

    def __init__(
        self, hass: HomeAssistant, host: str, username: str, password: str
    ) -> None:
        """Initialize the API client."""
        self.hass = hass
        self._host = host
        self._username = username
        self._password = password
        self._base = f"http://{host}"
        self._session = async_get_clientsession(hass)
        self._cookie: str | None = None

    @property
    def host(self) -> str:
        """Return the device host."""
        return self._host

    def _url(self, path: str) -> str:
        return f"{self._base}{path}"

    async def async_login(self) -> bool:
        """Login and store session cookie. Returns True on success."""
        payload = {"username": self._username, "password": self._password}

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                resp = await self._session.post(
                    self._url(LOGIN_ENDPOINT),
                    json=payload,
                    timeout=ClientTimeout(total=DEFAULT_TIMEOUT),
                )
                data = await resp.json()
            except (TimeoutError, aiohttp.ClientError):
                if attempt >= MAX_RETRIES:
                    raise
                await asyncio.sleep(0.2 * attempt)
                continue

            # check for expected success flag and cookie
            if isinstance(data, dict) and data.get("success"):
                # Try to extract cookie from session cookie jar if present
                cookies = getattr(resp, "cookies", {})
                if "thingino_session" in cookies:
                    morsel = cookies["thingino_session"]
                    self._cookie = getattr(morsel, "value", morsel)
                return True

            # login failed
            return False

        return False

    async def async_get_properties(
        self, subtree: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """Get device properties. `subtree` may be a sparse JSON with nulls to request specific keys."""
        payload = subtree or {
            "image": {"hflip": None, "vflip": None},
            "privacy": {"enabled": None},
        }
        return await self._post_json(JSON_ENDPOINT, payload)

    async def async_update_properties(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Update specific properties using sparse payload."""
        return await self._post_json(JSON_ENDPOINT, payload)

    async def async_get_rtsp_credentials(self) -> dict[str, Any]:
        """Retrieve RTSP configuration exposed by the device."""
        url = self._url(RTSP_CONFIG_ENDPOINT)
        try:
            resp = await self._session.get(
                url, timeout=ClientTimeout(total=DEFAULT_TIMEOUT)
            )
            data = await resp.json()
        except (TimeoutError, aiohttp.ClientError, json.JSONDecodeError):
            data = {}
        return data

    async def _post_json(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        url = self._url(path)
        headers: dict[str, str] = {}
        if self._cookie:
            headers["Cookie"] = f"thingino_session={self._cookie}"

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                resp = await self._session.post(
                    url,
                    json=payload,
                    headers=headers,
                    timeout=ClientTimeout(total=DEFAULT_TIMEOUT),
                )
                data = await resp.json()
            except (TimeoutError, aiohttp.ClientError):
                if attempt >= MAX_RETRIES:
                    raise
                await asyncio.sleep(0.1 * attempt)
                continue

            # If response is not authenticated, try login once and retry
            if resp.status in (401, 403):
                # Attempt relogin
                if await self.async_login():
                    headers["Cookie"] = f"thingino_session={self._cookie}"
                    continue
                # fallthrough and return whatever we got

            return data

        return {}
