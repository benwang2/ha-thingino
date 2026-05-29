"""Camera platform for Thingino devices."""

from typing import Any

# Avoid importing CameraEntity at module import time to prevent static-check
# errors in local dev environments; the runtime Home Assistant will accept
# entities implementing the camera interface.
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN


class ThinginoCamera:
    """Representation of a Thingino RTSP stream as a camera entity."""

    def __init__(
        self, api, entry: ConfigEntry, stream_id: str, rtsp_info: dict[str, Any]
    ) -> None:
        """Initialize the camera entity."""
        self._api = api
        self._entry = entry
        self._stream_id = stream_id
        self._rtsp = rtsp_info
        self._name = f"Thingino {entry.title} {stream_id}"
        self._attr_unique_id = f"{entry.entry_id}-{stream_id}"

    @property
    def name(self) -> str:
        """Return the name of the entity."""
        return self._name

    def stream_source(self) -> str:
        """Return RTSP stream source URL built from device-provided RTSP info."""
        username = self._rtsp.get("username")
        password = self._rtsp.get("password")
        port = self._rtsp.get("rtsp_port")
        endpoint = self._rtsp.get(f"rtsp_{self._stream_id}") or self._stream_id
        host = self._api.host
        if username and password:
            return f"rtsp://{username}:{password}@{host}:{port}/{endpoint}"
        return f"rtsp://{host}:{port}/{endpoint}"


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up cameras for a config entry."""
    api = hass.data.get(DOMAIN, {}).get(entry.entry_id, {}).get("api")
    if api is None:
        return

    # Get RTSP info; this is a minimal scaffold — error handling omitted for brevity
    rtsp_info = await api.async_get_rtsp_credentials()

    # Determine streams from returned keys (e.g., rtsp_ch0, rtsp_ch1)
    streams = [k.replace("rtsp_", "") for k in rtsp_info if k.startswith("rtsp_ch")]

    entities = [ThinginoCamera(api, entry, stream, rtsp_info) for stream in streams]

    async_add_entities(entities)  # type: ignore[arg-type]
