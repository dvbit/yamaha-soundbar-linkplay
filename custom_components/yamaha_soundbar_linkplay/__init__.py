"""The Yamaha Soundbar (LinkPlay) integration.

Spec ref: REQ-1 (config_flow architecture), REQ-6 (sound_settings service).
"""
from __future__ import annotations

import logging

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv, entity_registry as er

from .api import YamahaSoundbarClient
from .const import (
    ATTR_BASS_EXTENSION,
    ATTR_CLEAR_VOICE,
    ATTR_POWER_SAVING,
    ATTR_SOUND_PROGRAM,
    ATTR_SUBWOOFER_VOLUME,
    ATTR_SURROUND,
    DOMAIN,
    SERVICE_SOUND_SETTINGS,
    SOUND_PROGRAMS,
    SUBWOOFER_MAX,
    SUBWOOFER_MIN,
)
from .coordinator import YamahaSoundbarCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.MEDIA_PLAYER,
    Platform.SELECT,
    Platform.SWITCH,
    Platform.NUMBER,
]

SOUND_SETTINGS_SCHEMA = vol.Schema(
    {
        vol.Optional(ATTR_SOUND_PROGRAM): vol.In(SOUND_PROGRAMS),
        vol.Optional(ATTR_SUBWOOFER_VOLUME): vol.All(
            vol.Coerce(int), vol.Range(min=SUBWOOFER_MIN, max=SUBWOOFER_MAX)
        ),
        vol.Optional(ATTR_SURROUND): cv.boolean,
        vol.Optional(ATTR_CLEAR_VOICE): cv.boolean,
        vol.Optional(ATTR_BASS_EXTENSION): cv.boolean,
        vol.Optional(ATTR_POWER_SAVING): cv.boolean,
    }
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Yamaha Soundbar from a config entry."""
    host = entry.data[CONF_HOST]
    client = YamahaSoundbarClient(host)
    await client.async_setup()

    coordinator = YamahaSoundbarCoordinator(hass, client, host)
    await coordinator.async_config_entry_first_refresh()

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = {
        "client": client,
        "coordinator": coordinator,
    }

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    _register_sound_settings_service(hass)

    _LOGGER.info("Yamaha Soundbar entry set up for host %s", host)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry and close its API session."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        data = hass.data[DOMAIN].pop(entry.entry_id)
        await data["client"].async_close()
        _LOGGER.info("Yamaha Soundbar entry unloaded for %s", entry.data[CONF_HOST])
    return unload_ok


def _register_sound_settings_service(hass: HomeAssistant) -> None:
    """Register yamaha_soundbar_linkplay.sound_settings (idempotent)."""
    if hass.services.has_service(DOMAIN, SERVICE_SOUND_SETTINGS):
        return

    async def _async_handle_sound_settings(call: ServiceCall) -> None:
        """Forward the service call to the targeted media_player entities."""
        registry = er.async_get(hass)
        entity_ids: list[str] = call.data.get("entity_id", [])
        if isinstance(entity_ids, str):
            entity_ids = [entity_ids]

        settings = {
            k: v
            for k, v in call.data.items()
            if k != "entity_id" and v is not None
        }

        for entity_id in entity_ids:
            entry = registry.async_get(entity_id)
            if entry is None or entry.config_entry_id is None:
                _LOGGER.warning(
                    "sound_settings: entity %s not found in registry", entity_id
                )
                continue
            entry_data = hass.data.get(DOMAIN, {}).get(entry.config_entry_id)
            if entry_data is None:
                _LOGGER.warning(
                    "sound_settings: no client for entity %s", entity_id
                )
                continue
            client: YamahaSoundbarClient = entry_data["client"]
            await client.async_set_sound_settings(settings)
            await entry_data["coordinator"].async_request_refresh()

    schema = SOUND_SETTINGS_SCHEMA.extend(
        {vol.Required("entity_id"): cv.entity_ids}
    )
    hass.services.async_register(
        DOMAIN, SERVICE_SOUND_SETTINGS, _async_handle_sound_settings, schema=schema
    )
    _LOGGER.debug("Registered service %s.%s", DOMAIN, SERVICE_SOUND_SETTINGS)
