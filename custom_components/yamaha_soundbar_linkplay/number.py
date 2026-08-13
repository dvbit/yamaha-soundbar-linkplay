"""Number entity for the Yamaha subwoofer volume offset.

Spec ref: REQ-5. Range -4..4, verified against services.yaml selector in
the reference implementation.
"""
from __future__ import annotations

import logging

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import YamahaSoundbarApiError, YamahaSoundbarClient
from .const import (
    DOMAIN,
    SUBWOOFER_MAX,
    SUBWOOFER_MIN,
    SUBWOOFER_STEP,
    YKEY_SUBWOOFER_VOLUME,
)
from .coordinator import YamahaSoundbarCoordinator

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the subwoofer volume number entity."""
    entry_data = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            YamahaSubwooferVolumeNumber(
                entry_data["coordinator"], entry_data["client"], entry
            )
        ]
    )


class YamahaSubwooferVolumeNumber(
    CoordinatorEntity[YamahaSoundbarCoordinator], NumberEntity
):
    """Subwoofer volume offset (-4..4)."""

    _attr_has_entity_name = True
    _attr_name = "Subwoofer Volume"
    _attr_icon = "mdi:volume-vibrate"
    _attr_native_min_value = SUBWOOFER_MIN
    _attr_native_max_value = SUBWOOFER_MAX
    _attr_native_step = SUBWOOFER_STEP
    _attr_mode = NumberMode.SLIDER

    def __init__(
        self,
        coordinator: YamahaSoundbarCoordinator,
        client: YamahaSoundbarClient,
        entry: ConfigEntry,
    ) -> None:
        """Init entity bound to the config entry device."""
        super().__init__(coordinator)
        self._client = client
        self._attr_unique_id = f"{entry.entry_id}_subwoofer_volume"
        self._attr_device_info = DeviceInfo(identifiers={(DOMAIN, entry.entry_id)})

    @property
    def native_value(self) -> float | None:
        """Return current subwoofer volume offset."""
        value = self.coordinator.data.sound_settings.get(YKEY_SUBWOOFER_VOLUME)
        if value is None:
            return None
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    async def async_set_native_value(self, value: float) -> None:
        """Set a new subwoofer volume offset on the device."""
        try:
            await self._client.async_set_sound_settings(
                {"subwoofer_volume": int(value)}
            )
        except YamahaSoundbarApiError as err:
            _LOGGER.warning("Failed to set subwoofer_volume to %s: %s", value, err)
            return
        await self.coordinator.async_request_refresh()
