"""Media player entity for Yamaha Soundbar (LinkPlay).

Spec ref: REQ-4. Feature set: power (best-effort via power_saving, see
const.py note), volume, mute, source select, transport controls, play_media
for direct stream URLs and radio presets.
"""
from __future__ import annotations

import logging

from homeassistant.components.media_player import (
    MediaPlayerEntity,
    MediaPlayerEntityFeature,
    MediaPlayerState,
    MediaType,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .api import YamahaSoundbarApiError, YamahaSoundbarClient
from .const import (
    CONF_SOURCES,
    DEFAULT_SOURCES,
    DOMAIN,
    FIELD_CURPOS,
    FIELD_MODE,
    FIELD_MUTE,
    FIELD_STATUS,
    FIELD_TOTLEN,
    FIELD_VOLUME,
    MODE_IDLE_VALUES,
    MODE_TO_SOURCE,
    STATUS_PAUSE,
    STATUS_PLAY,
    STATUS_LOAD,
    YKEY_POWER_SAVING,
)
from .coordinator import YamahaSoundbarCoordinator

_LOGGER = logging.getLogger(__name__)

SUPPORTED_FEATURES = (
    MediaPlayerEntityFeature.TURN_ON
    | MediaPlayerEntityFeature.TURN_OFF
    | MediaPlayerEntityFeature.VOLUME_SET
    | MediaPlayerEntityFeature.VOLUME_MUTE
    | MediaPlayerEntityFeature.PLAY
    | MediaPlayerEntityFeature.PAUSE
    | MediaPlayerEntityFeature.STOP
    | MediaPlayerEntityFeature.NEXT_TRACK
    | MediaPlayerEntityFeature.PREVIOUS_TRACK
    | MediaPlayerEntityFeature.SELECT_SOURCE
    | MediaPlayerEntityFeature.PLAY_MEDIA
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the media_player entity for this config entry."""
    entry_data = hass.data[DOMAIN][entry.entry_id]
    coordinator: YamahaSoundbarCoordinator = entry_data["coordinator"]
    client: YamahaSoundbarClient = entry_data["client"]
    sources = entry.options.get(CONF_SOURCES, DEFAULT_SOURCES)

    async_add_entities(
        [YamahaSoundbarMediaPlayer(coordinator, client, entry, sources)]
    )


class YamahaSoundbarMediaPlayer(CoordinatorEntity[YamahaSoundbarCoordinator], MediaPlayerEntity):
    """Representation of a Yamaha LinkPlay soundbar."""

    _attr_has_entity_name = True
    _attr_name = None
    _attr_supported_features = SUPPORTED_FEATURES

    def __init__(
        self,
        coordinator: YamahaSoundbarCoordinator,
        client: YamahaSoundbarClient,
        entry: ConfigEntry,
        sources: dict[str, str],
    ) -> None:
        """Init entity bound to a single device/config entry."""
        super().__init__(coordinator)
        self._client = client
        self._sources = sources
        host = entry.data[CONF_HOST]
        # _attr_name kept as English per project convention: locale-stable
        # entity_id generation, see integration memory note on
        # _attr_translation_key vs _attr_name.
        self._attr_unique_id = f"{entry.entry_id}_media_player"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.title,
            manufacturer="Yamaha",
            model="LinkPlay Soundbar",
            configuration_url=f"https://{host}",
        )

    @property
    def source_list(self) -> list[str]:
        """Return configured/available input source labels."""
        return list(self._sources.values())

    @property
    def state(self) -> MediaPlayerState | None:
        """Map getPlayerStatus status/mode to a HA player state."""
        status = self.coordinator.data.player_status
        if not status:
            return None
        mode = status.get(FIELD_MODE)
        raw_status = status.get(FIELD_STATUS)
        if mode in MODE_IDLE_VALUES or raw_status == "stop":
            return MediaPlayerState.IDLE
        if raw_status in (STATUS_PLAY, STATUS_LOAD):
            return MediaPlayerState.PLAYING
        if raw_status == STATUS_PAUSE:
            return MediaPlayerState.PAUSED
        return MediaPlayerState.IDLE

    @property
    def volume_level(self) -> float | None:
        """Return volume 0..1 from device 0..100 percent value."""
        status = self.coordinator.data.player_status
        if FIELD_VOLUME not in status:
            return None
        return int(status[FIELD_VOLUME]) / 100

    @property
    def is_volume_muted(self) -> bool | None:
        """Return mute state."""
        status = self.coordinator.data.player_status
        if FIELD_MUTE not in status:
            return None
        return bool(int(status[FIELD_MUTE]))

    @property
    def source(self) -> str | None:
        """Return the friendly label of the currently active source."""
        status = self.coordinator.data.player_status
        mode = status.get(FIELD_MODE)
        source_key = MODE_TO_SOURCE.get(mode)
        if source_key is None:
            return None
        return self._sources.get(source_key)

    @property
    def media_position(self) -> int | None:
        """Return current playback position in seconds."""
        status = self.coordinator.data.player_status
        if FIELD_CURPOS not in status:
            return None
        return int(int(status[FIELD_CURPOS]) / 1000)

    @property
    def media_duration(self) -> int | None:
        """Return media duration in seconds, if known."""
        status = self.coordinator.data.player_status
        if FIELD_TOTLEN not in status:
            return None
        duration = int(int(status[FIELD_TOTLEN]) / 1000)
        return duration or None

    async def async_media_play(self) -> None:
        """Resume playback."""
        await self._async_guarded(self._client.async_resume, "play")

    async def async_media_pause(self) -> None:
        """Pause playback."""
        await self._async_guarded(self._client.async_pause, "pause")

    async def async_media_stop(self) -> None:
        """Stop playback."""
        await self._async_guarded(self._client.async_stop, "stop")

    async def async_media_next_track(self) -> None:
        """Skip to next track."""
        await self._async_guarded(self._client.async_next, "next track")

    async def async_media_previous_track(self) -> None:
        """Skip to previous track."""
        await self._async_guarded(self._client.async_previous, "previous track")

    async def async_set_volume_level(self, volume: float) -> None:
        """Set volume, HA float 0..1 -> device percent 0..100."""
        await self._async_guarded(
            lambda: self._client.async_set_volume(int(volume * 100)), "set volume"
        )

    async def async_mute_volume(self, mute: bool) -> None:
        """Set mute on/off."""
        await self._async_guarded(
            lambda: self._client.async_set_mute(mute), "mute"
        )

    async def async_select_source(self, source: str) -> None:
        """Select input source by its friendly label."""
        source_key = next(
            (k for k, v in self._sources.items() if v == source), None
        )
        if source_key is None:
            _LOGGER.warning("Unknown source '%s' requested", source)
            return
        await self._async_guarded(
            lambda: self._client.async_set_source(source_key), f"select source {source}"
        )

    async def async_play_media(self, media_type: str, media_id: str, **kwargs) -> None:
        """Play a direct stream URL (also used for radio presets)."""
        if media_type not in (MediaType.MUSIC, MediaType.URL, "music"):
            _LOGGER.warning("Unsupported media_type '%s' for play_media", media_type)
            return
        await self._async_guarded(
            lambda: self._client.async_play_url(media_id), "play_media"
        )

    async def async_turn_on(self) -> None:
        """Best-effort power on: clears the power_saving flag.

        No verified true-standby command exists for this hardware family
        (documented limitation, see const.py). This mirrors the reference
        implementation's behaviour rather than inventing a new command.
        """
        await self._async_guarded(
            lambda: self._client.async_set_sound_settings({"power_saving": False}),
            "turn on (power_saving off)",
        )

    async def async_turn_off(self) -> None:
        """Best-effort power off: sets the power_saving flag. See turn_on."""
        await self._async_guarded(
            lambda: self._client.async_set_sound_settings({"power_saving": True}),
            "turn off (power_saving on)",
        )

    async def _async_guarded(self, func, action: str) -> None:
        """Run a command, log + refresh coordinator, swallow API errors."""
        try:
            await func()
        except YamahaSoundbarApiError as err:
            _LOGGER.warning("Failed to %s: %s", action, err)
            return
        _LOGGER.debug("Command '%s' sent successfully", action)
        await self.coordinator.async_request_refresh()

    @property
    def extra_state_attributes(self) -> dict[str, object]:
        """Expose raw power_saving flag for automations/templates."""
        sound = self.coordinator.data.sound_settings
        if YKEY_POWER_SAVING not in sound:
            return {}
        return {"power_saving": bool(int(sound[YKEY_POWER_SAVING]))}
