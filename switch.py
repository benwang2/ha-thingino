"""Privacy switch platform for Thingino devices."""

from homeassistant.components.switch import SwitchEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .const import DOMAIN


class ThinginoPrivacySwitch(SwitchEntity):
    """Representation of the device privacy mode as a switch entity."""

    def __init__(self, api, entry: ConfigEntry) -> None:
        self._api = api
        self._entry = entry
        self._attr_name = f"{entry.title} Privacy"
        self._attr_unique_id = f"{entry.entry_id}-privacy"
        self._is_on: bool | None = None

    @property
    def is_on(self) -> bool | None:
        """Return the current privacy state."""
        return self._is_on

    @property
    def available(self) -> bool:
        """Return whether the entity has a known state."""
        return self._is_on is not None

    async def async_added_to_hass(self) -> None:
        """Refresh state when the entity is added."""
        await self.async_refresh_state()

    async def async_refresh_state(self) -> None:
        """Fetch the privacy flag from the device."""
        data = await self._api.async_get_properties({"privacy": {"enabled": None}})
        privacy = data.get("privacy", {}) if isinstance(data, dict) else {}
        enabled = privacy.get("enabled")
        self._is_on = bool(enabled) if enabled is not None else None
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs) -> None:
        """Enable privacy mode."""
        await self._api.async_update_properties({"privacy": {"enabled": True}})
        self._is_on = True
        self.async_write_ha_state()

    async def async_turn_off(self, **kwargs) -> None:
        """Disable privacy mode."""
        await self._api.async_update_properties({"privacy": {"enabled": False}})
        self._is_on = False
        self.async_write_ha_state()


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up the privacy switch for a config entry."""
    api = hass.data.get(DOMAIN, {}).get(entry.entry_id, {}).get("api")
    if api is None:
        return

    async_add_entities([ThinginoPrivacySwitch(api, entry)])
