"""Select entity for the Yamaha sound_program option.

Spec ref: REQ-5.
"""
from __future__ import annotations

import logging

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import YamahaSoundbarApiError, YamahaSoundbarClient
from .const import DOMAIN, SOUND_PROGRAMS, YKEY_SOUND_PROGRAM
from .coordinator import YamahaSoundbarCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the sound_program select entity."""
    entry_data = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            YamahaSoundProgramSelect(
                entry_data["coordinator"], entry_data["client"], entry
            )
        ]
    )


class YamahaSoundProgramSelect(
    CoordinatorEntity[YamahaSoundbarCoordinator], SelectEntity
):
    """Sound program preset selector (music/sports/tv program/game/movie/stereo)."""

    _attr_has_entity_name = True
    # English _attr_name (not translation_key) keeps entity_id generation
    # locale-independent; see integration learnings on this exact issue.
    _attr_name = "Sound Program"
    _attr_options = SOUND_PROGRAMS
    _attr_icon = "mdi:music-note-eighth"

    def __init__(
        self,
        coordinator: YamahaSoundbarCoordinator,
        client: YamahaSoundbarClient,
        entry: ConfigEntry,
    ) -> None:
        """Init entity bound to the config entry device."""
        super().__init__(coordinator)
        self._client = client
        self._attr_unique_id = f"{entry.entry_id}_sound_program"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})

    @property
    def current_option(self) -> str | None:
        """Return the currently active sound program, if known."""
        value = self.coordinator.data.sound_settings.get(YKEY_SOUND_PROGRAM)
        if value is None:
            return None
        value = str(value)
        return value if value in SOUND_PROGRAMS else None

    async def async_select_option(self, option: str) -> None:
        """Set a new sound program on the device."""
        try:
            await self._client.async_set_sound_settings({"sound_program": option})
        except YamahaSoundbarApiError as err:
            _LOGGER.warning("Failed to set sound_program to '%s': %s", option, err)
            return
        await self.coordinator.async_request_refresh()
