"""DataUpdateCoordinator for Yamaha Soundbar (LinkPlay).

Spec ref: REQ-3 (polling every 5s, single coordinator feeding all
platforms: media_player, select, switch, number).
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .api import YamahaSoundbarApiError, YamahaSoundbarClient
from .const import DOMAIN, UPDATE_INTERVAL

_LOGGER = logging.getLogger(__name__)


@dataclass
class YamahaSoundbarData:
    """Combined snapshot of player status + sound settings."""

    available: bool = False
    player_status: dict[str, Any] = field(default_factory=dict)
    sound_settings: dict[str, Any] = field(default_factory=dict)
    device_info: dict[str, Any] = field(default_factory=dict)


class YamahaSoundbarCoordinator(DataUpdateCoordinator[YamahaSoundbarData]):
    """Polls the device every UPDATE_INTERVAL and exposes a merged state."""

    def __init__(
        self, hass: HomeAssistant, client: YamahaSoundbarClient, host: str
    ) -> None:
        """Initialise the coordinator bound to a single device."""
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN}_{host}",
            update_interval=UPDATE_INTERVAL,
        )
        self._client = client
        self._device_info_cache: dict[str, Any] = {}

    async def _async_update_data(self) -> YamahaSoundbarData:
        """Fetch latest player status and sound settings."""
        try:
            player_status = await self._client.async_get_player_status()
        except YamahaSoundbarApiError as err:
            # Let the base coordinator mark last_update_success = False;
            # CoordinatorEntity.available reflects this automatically for
            # every platform (media_player/select/switch/number).
            raise UpdateFailed(f"Device unavailable: {err}") from err

        if not self._device_info_cache:
            try:
                self._device_info_cache = await self._client.async_get_status_ex()
                _LOGGER.info(
                    "Connected to device %s (firmware %s)",
                    self._device_info_cache.get("DeviceName", "unknown"),
                    self._device_info_cache.get("firmware", "unknown"),
                )
            except YamahaSoundbarApiError as err:
                _LOGGER.debug("getStatusEx failed, will retry next cycle: %s", err)

        try:
            sound_settings = await self._client.async_get_sound_settings()
        except YamahaSoundbarApiError as err:
            _LOGGER.debug("YAMAHA_DATA_GET failed this cycle: %s", err)
            sound_settings = (
                self.data.sound_settings if self.data is not None else {}
            )

        return YamahaSoundbarData(
            available=True,
            player_status=player_status,
            sound_settings=sound_settings,
            device_info=self._device_info_cache,
        )
