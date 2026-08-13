"""Switch entities for boolean Yamaha sound options.

Spec ref: REQ-5. Four switches: surround, clear_voice, bass_extension,
power_saving, all backed by YAMAHA_DATA_GET/SET (verified keys in const.py).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass

from homeassistant.components.switch import SwitchEntity, SwitchEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import YamahaSoundbarApiError, YamahaSoundbarClient
from .const import (
    DOMAIN,
    YKEY_BASS_EXTENSION,
    YKEY_CLEAR_VOICE,
    YKEY_POWER_SAVING,
    YKEY_SURROUND,
)
from .coordinator import YamahaSoundbarCoordinator

_LOGGER = logging.getLogger(__name__)


@dataclass(frozen=True, kw_only=True)
class YamahaSwitchDescription(SwitchEntityDescription):
    """Description binding a switch to a device_key + settings field name."""

    device_key: str = ""
    settings_field: str = ""


SWITCH_DESCRIPTIONS: tuple[YamahaSwitchDescription, ...] = (
    YamahaSwitchDescription(
        key="surround",
        name="3D Surround",
        icon="mdi:surround-sound",
        device_key=YKEY_SURROUND,
        settings_field="surround",
    ),
    YamahaSwitchDescription(
        key="clear_voice",
        name="Clear Voice",
        icon="mdi:account-voice",
        device_key=YKEY_CLEAR_VOICE,
        settings_field="clear_voice",
    ),
    YamahaSwitchDescription(
        key="bass_extension",
        name="Bass Extension",
        icon="mdi:waveform",
        device_key=YKEY_BASS_EXTENSION,
        settings_field="bass_extension",
    ),
    YamahaSwitchDescription(
        key="power_saving",
        name="Power Saving",
        icon="mdi:leaf",
        device_key=YKEY_POWER_SAVING,
        settings_field="power_saving",
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the four boolean sound-option switches."""
    entry_data = hass.data[DOMAIN][entry.entry_id]
    coordinator = entry_data["coordinator"]
    client = entry_data["client"]
    async_add_entities(
        YamahaSoundSwitch(coordinator, client, entry, description)
        for description in SWITCH_DESCRIPTIONS
    )


class YamahaSoundSwitch(CoordinatorEntity[YamahaSoundbarCoordinator], SwitchEntity):
    """Generic boolean sound-option switch driven by a description."""

    _attr_has_entity_name = True
    entity_description: YamahaSwitchDescription

    def __init__(
        self,
        coordinator: YamahaSoundbarCoordinator,
        client: YamahaSoundbarClient,
        entry: ConfigEntry,
        description: YamahaSwitchDescription,
    ) -> None:
        """Init entity bound to the config entry device."""
        super().__init__(coordinator)
        self._client = client
        self.entity_description = description
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})

    @property
    def is_on(self) -> bool | None:
        """Return current boolean state read from sound_settings."""
        value = self.coordinator.data.sound_settings.get(
            self.entity_description.device_key
        )
        if value is None:
            return None
        return bool(int(value))

    async def async_turn_on(self, **kwargs) -> None:
        """Enable this sound option."""
        await self._async_set(True)

    async def async_turn_off(self, **kwargs) -> None:
        """Disable this sound option."""
        await self._async_set(False)

    async def _async_set(self, value: bool) -> None:
        """Send the change and refresh the coordinator."""
        field = self.entity_description.settings_field
        try:
            await self._client.async_set_sound_settings({field: value})
        except YamahaSoundbarApiError as err:
            _LOGGER.warning("Failed to set %s to %s: %s", field, value, err)
            return
        await self.coordinator.async_request_refresh()
