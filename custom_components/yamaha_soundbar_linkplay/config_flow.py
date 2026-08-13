"""Config flow for Yamaha Soundbar (LinkPlay).

Spec ref: REQ-2 (Zeroconf discovery + manual IP fallback).

Zeroconf service type "_linkplay._tcp.local." is verified against Home
Assistant core's own linkplay integration manifest.json (not guessed).
"""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

from .api import YamahaSoundbarApiError, YamahaSoundbarClient
from .const import CONF_SOURCES, CONF_SOURCES_TEXT, DEFAULT_NAME, DEFAULT_SOURCES, DOMAIN

_LOGGER = logging.getLogger(__name__)

STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): cv.string,
        vol.Optional(CONF_NAME, default=DEFAULT_NAME): cv.string,
    }
)


async def _async_validate_host(host: str) -> bool:
    """Try a lightweight status call to confirm a device answers at host."""
    client = YamahaSoundbarClient(host)
    await client.async_setup()
    try:
        await client.async_get_player_status()
    except YamahaSoundbarApiError as err:
        _LOGGER.debug("Validation failed for %s: %s", host, err)
        return False
    finally:
        await client.async_close()
    return True


class YamahaSoundbarConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Yamaha Soundbar (LinkPlay)."""

    VERSION = 1

    @staticmethod
    def async_get_options_flow(
        config_entry: ConfigEntry,
    ) -> "YamahaSoundbarOptionsFlow":
        """Return the options flow handler for source customization."""
        return YamahaSoundbarOptionsFlow()

    def __init__(self) -> None:
        """Init flow state used across the zeroconf -> user handoff."""
        self._discovered_host: str | None = None
        self._discovered_name: str = DEFAULT_NAME

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle manual entry of the device IP/hostname."""
        errors: dict[str, str] = {}
        if user_input is not None:
            host = user_input[CONF_HOST]
            self._async_abort_entries_match({CONF_HOST: host})
            if await _async_validate_host(host):
                return self.async_create_entry(
                    title=user_input[CONF_NAME], data={CONF_HOST: host}
                )
            errors["base"] = "cannot_connect"

        schema = self.add_suggested_values_to_schema(
            STEP_USER_SCHEMA,
            {CONF_HOST: self._discovered_host, CONF_NAME: self._discovered_name},
        )
        return self.async_show_form(
            step_id="user", data_schema=schema, errors=errors
        )

    async def async_step_zeroconf(
        self, discovery_info: ZeroconfServiceInfo
    ) -> ConfigFlowResult:
        """Handle a LinkPlay device discovered via Zeroconf."""
        host = discovery_info.host
        self._async_abort_entries_match({CONF_HOST: host})

        self._discovered_host = host
        self._discovered_name = discovery_info.name.split(".")[0] or DEFAULT_NAME

        await self.async_set_unique_id(discovery_info.properties.get("uuid", host))
        self._abort_if_unique_id_configured(updates={CONF_HOST: host})

        self.context["title_placeholders"] = {"name": self._discovered_name}
        _LOGGER.debug("Discovered LinkPlay device via zeroconf: %s", host)
        return await self.async_step_zeroconf_confirm()

    async def async_step_zeroconf_confirm(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Ask the user to confirm a zeroconf-discovered device."""
        if user_input is not None:
            host = self._discovered_host
            assert host is not None
            if await _async_validate_host(host):
                return self.async_create_entry(
                    title=self._discovered_name, data={CONF_HOST: host}
                )
            return self.async_abort(reason="cannot_connect")

        return self.async_show_form(
            step_id="zeroconf_confirm",
            description_placeholders={"name": self._discovered_name},
        )


def _sources_dict_to_text(sources: dict[str, str]) -> str:
    """Serialize a {key: label} dict to 'key:label,key2:label2' text."""
    return ",".join(f"{k}:{v}" for k, v in sources.items())


def _sources_text_to_dict(text: str) -> dict[str, str]:
    """Parse 'key:label,key2:label2' text back into a {key: label} dict."""
    result: dict[str, str] = {}
    for chunk in text.split(","):
        chunk = chunk.strip()
        if not chunk or ":" not in chunk:
            continue
        key, _, label = chunk.partition(":")
        key = key.strip()
        label = label.strip()
        if key and label:
            result[key] = label
    return result or DEFAULT_SOURCES


class YamahaSoundbarOptionsFlow(OptionsFlow):
    """Options flow to customize/relabel input sources (manual fallback).

    No documented endpoint exists to enumerate the physical inputs wired on
    a given hardware model, so DEFAULT_SOURCES (known standard LinkPlay/
    Yamaha switchmode keys) is offered as the auto default and can be
    narrowed/relabeled here. Per project convention, self.config_entry is
    never overridden in __init__ (would break the built-in "Configure"
    entry point) — no custom __init__ is defined at all.
    """

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Edit the key:label source mapping as a single text field."""
        current = self.config_entry.options.get(CONF_SOURCES, DEFAULT_SOURCES)

        if user_input is not None:
            sources = _sources_text_to_dict(user_input[CONF_SOURCES_TEXT])
            return self.async_create_entry(
                title="", data={CONF_SOURCES: sources}
            )

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SOURCES_TEXT,
                    default=_sources_dict_to_text(current),
                ): cv.string,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
