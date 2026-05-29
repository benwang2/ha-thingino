"""The thingino integration."""

# pylint: disable=home-assistant-use-runtime-data

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.helpers.typing import ConfigType

from .api import ThinginoApi
from .const import DOMAIN

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

_PLATFORMS = [Platform.CAMERA, Platform.SWITCH]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Set up the integration and register services."""
    hass.data.setdefault(DOMAIN, {})  # pylint: disable=home-assistant-use-runtime-data

    if hass.data[DOMAIN].get("services_registered"):
        return True

    def _get_api_for_entity(entity_id: str):
        registry = er.async_get(hass)
        ent = registry.async_get(entity_id)
        if not ent or not ent.unique_id:
            return None, None
        parts = ent.unique_id.split("-", 1)
        if len(parts) != 2:
            return None, None
        entry_id, stream_id = parts
        entry_obj = hass.config_entries.async_get_entry(entry_id)
        if not entry_obj:
            return None, None
        api_obj = hass.data.get(DOMAIN, {}).get(entry_id, {}).get("api")
        return api_obj, stream_id

    async def _handle_set_privacy(call) -> None:  # pragma: no cover - minimal handler
        entity_id = call.data.get("entity_id")
        enabled = call.data.get("enabled")
        if not entity_id or enabled is None:
            return
        api_obj, _ = _get_api_for_entity(entity_id)
        if not api_obj:
            return
        await api_obj.async_update_properties({"privacy": {"enabled": enabled}})

    async def _handle_set_motion(call) -> None:  # pragma: no cover - minimal handler
        entity_id = call.data.get("entity_id")
        enabled = call.data.get("enabled")
        if not entity_id or enabled is None:
            return
        api_obj, _ = _get_api_for_entity(entity_id)
        if not api_obj:
            return
        await api_obj.async_update_properties({"motion": {"enabled": enabled}})

    async def _handle_set_image_flip(
        call,
    ) -> None:  # pragma: no cover - minimal handler
        entity_id = call.data.get("entity_id")
        hflip = call.data.get("hflip")
        vflip = call.data.get("vflip")
        if not entity_id or (hflip is None and vflip is None):
            return
        api_obj, _ = _get_api_for_entity(entity_id)
        if not api_obj:
            return
        payload: dict[str, dict[str, bool]] = {"image": {}}
        if hflip is not None:
            payload["image"]["hflip"] = bool(hflip)
        if vflip is not None:
            payload["image"]["vflip"] = bool(vflip)
        await api_obj.async_update_properties(payload)

    hass.services.async_register(DOMAIN, "set_privacy", _handle_set_privacy)
    hass.services.async_register(DOMAIN, "set_motion", _handle_set_motion)
    hass.services.async_register(DOMAIN, "set_image_flip", _handle_set_image_flip)
    hass.data[DOMAIN]["services_registered"] = True

    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Thingino from a config entry."""
    # Create API instance and store it on hass.data for platforms to use.
    api = ThinginoApi(
        hass,
        str(entry.data.get("host", "")),
        str(entry.data.get("username", "")),
        str(entry.data.get("password", "")),
    )
    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = {"api": api}
    # Forward setup to platforms
    await hass.config_entries.async_forward_entry_setups(entry, _PLATFORMS)

    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, _PLATFORMS)
    hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return unload_ok
