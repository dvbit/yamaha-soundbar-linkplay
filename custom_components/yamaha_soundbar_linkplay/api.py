"""Async API client for Yamaha LinkPlay soundbars.

Spec ref: REQ-4/REQ-5 (device communication layer).

Talks to http(s)://<host>/httpapi.asp?command=<cmd> exactly as the reference
implementation osk2/yamaha-soundbar does: HTTPS, client certificate loaded
from client.pem bundled with this integration, hostname/cert verification
disabled (device firmware limitation, not our choice).
"""
from __future__ import annotations

import asyncio
import json
import logging
import os
import ssl
from typing import Any
from urllib.parse import quote

import aiohttp

from .const import (
    CMD_GET_PLAYER_STATUS,
    CMD_GET_STATUS_EX,
    CMD_MUTE,
    CMD_NEXT,
    CMD_PAUSE,
    CMD_PLAY_URL,
    CMD_PREV,
    CMD_RESUME,
    CMD_STOP,
    CMD_SWITCH_MODE,
    CMD_VOLUME,
    CMD_YAMAHA_GET,
    CMD_YAMAHA_SET,
    CLIENT_CERT_FILENAME,
    HTTP_TIMEOUT,
    HTTP_TIMEOUT_FIRST,
    YKEY_BASS_EXTENSION,
    YKEY_CLEAR_VOICE,
    YKEY_POWER_SAVING,
    YKEY_SOUND_PROGRAM,
    YKEY_SUBWOOFER_VOLUME,
    YKEY_SURROUND,
)

_LOGGER = logging.getLogger(__name__)


class YamahaSoundbarApiError(Exception):
    """Raised when the device cannot be reached or replies unexpectedly."""


class YamahaSoundbarClient:
    """Thin async wrapper around the device httpapi.asp endpoint."""

    def __init__(self, host: str) -> None:
        """Store target host; session/SSL context are created lazily."""
        self._host = host
        self._session: aiohttp.ClientSession | None = None
        self._first_call = True

    async def async_setup(self) -> None:
        """Build the dedicated aiohttp session with the device client cert."""
        cert_path = os.path.join(os.path.dirname(__file__), CLIENT_CERT_FILENAME)
        loop = asyncio.get_event_loop()
        ssl_ctx = await loop.run_in_executor(
            None, ssl.SSLContext, ssl.PROTOCOL_TLS_CLIENT
        )
        await loop.run_in_executor(None, ssl_ctx.load_cert_chain, cert_path)
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode = ssl.CERT_NONE
        connector = aiohttp.TCPConnector(ssl=ssl_ctx)
        self._session = aiohttp.ClientSession(connector=connector)
        _LOGGER.debug("API client initialised for host %s", self._host)

    async def async_close(self) -> None:
        """Close the underlying session on entry unload."""
        if self._session is not None:
            await self._session.close()
            _LOGGER.debug("API client closed for host %s", self._host)

    async def _async_call(self, command: str, expect_json: bool) -> Any:
        """Issue a single httpapi.asp command and return raw/parsed result."""
        if self._session is None:
            raise YamahaSoundbarApiError("API client not initialised")

        url = f"https://{self._host}/httpapi.asp?command={command}"
        timeout = HTTP_TIMEOUT_FIRST if self._first_call else HTTP_TIMEOUT
        _LOGGER.debug("Calling %s (timeout=%ss)", url, timeout)
        try:
            async with self._session.get(
                url, timeout=aiohttp.ClientTimeout(total=timeout)
            ) as response:
                text = await response.text()
        except (asyncio.TimeoutError, aiohttp.ClientError) as err:
            _LOGGER.warning(
                "Communication with %s failed for command '%s': %s",
                self._host,
                command,
                err,
            )
            raise YamahaSoundbarApiError(str(err)) from err
        finally:
            self._first_call = False

        _LOGGER.debug("Response from %s: %s", command, text)
        if not expect_json:
            return text.strip()
        try:
            return json.loads(text)
        except (ValueError, TypeError) as err:
            _LOGGER.debug(
                "Non-JSON response for '%s' from %s: %s", command, self._host, text
            )
            raise YamahaSoundbarApiError(f"Invalid JSON response: {text}") from err

    # --- Status -----------------------------------------------------------

    async def async_get_player_status(self) -> dict[str, Any]:
        """Return getPlayerStatus payload (volume/mute/status/mode/...)."""
        return await self._async_call(CMD_GET_PLAYER_STATUS, expect_json=True)

    async def async_get_status_ex(self) -> dict[str, Any]:
        """Return getStatusEx payload (device identity/firmware)."""
        return await self._async_call(CMD_GET_STATUS_EX, expect_json=True)

    async def async_get_sound_settings(self) -> dict[str, Any]:
        """Return YAMAHA_DATA_GET payload (sound_program/surround/...)."""
        return await self._async_call(CMD_YAMAHA_GET, expect_json=True)

    # --- Playback control ---------------------------------------------------

    async def async_pause(self) -> None:
        """Pause playback."""
        await self._async_call(CMD_PAUSE, expect_json=False)

    async def async_resume(self) -> None:
        """Resume/play."""
        await self._async_call(CMD_RESUME, expect_json=False)

    async def async_stop(self) -> None:
        """Stop playback."""
        await self._async_call(CMD_STOP, expect_json=False)

    async def async_next(self) -> None:
        """Skip to next track."""
        await self._async_call(CMD_NEXT, expect_json=False)

    async def async_previous(self) -> None:
        """Skip to previous track."""
        await self._async_call(CMD_PREV, expect_json=False)

    async def async_set_volume(self, volume_percent: int) -> None:
        """Set volume, 0-100."""
        await self._async_call(
            CMD_VOLUME.format(value=volume_percent), expect_json=False
        )

    async def async_set_mute(self, mute: bool) -> None:
        """Set mute on/off."""
        await self._async_call(
            CMD_MUTE.format(value=int(mute)), expect_json=False
        )

    async def async_set_source(self, source_key: str) -> None:
        """Switch active input to the given source key."""
        await self._async_call(
            CMD_SWITCH_MODE.format(source=source_key), expect_json=False
        )

    async def async_play_url(self, media_url: str) -> None:
        """Play a direct stream/URL (used for radio presets too)."""
        await self._async_call(
            CMD_PLAY_URL.format(url=media_url), expect_json=False
        )

    # --- Sound settings -------------------------------------------------

    async def async_set_sound_settings(
        self, settings: dict[str, Any], verify_retries: int = 5
    ) -> dict[str, bool]:
        """Set one or more Yamaha sound options.

        Verified behaviour (osk2/yamaha-soundbar async_set_sound): the
        device only reliably accepts ONE key per YAMAHA_DATA_SET call, so
        each setting is sent as its own request, then verified by reading
        YAMAHA_DATA_GET back with a short retry loop. Returns a dict of
        {setting: applied_bool} for the caller to log/raise on failures.
        """
        key_map = {
            "subwoofer_volume": YKEY_SUBWOOFER_VOLUME,
            "surround": YKEY_SURROUND,
            "clear_voice": YKEY_CLEAR_VOICE,
            "bass_extension": YKEY_BASS_EXTENSION,
            "power_saving": YKEY_POWER_SAVING,
            "sound_program": YKEY_SOUND_PROGRAM,
        }

        results: dict[str, bool] = {}
        for field, device_key in key_map.items():
            if field not in settings or settings[field] is None:
                continue
            raw_value = settings[field]
            if isinstance(raw_value, bool):
                wire_value = str(int(raw_value))
            else:
                wire_value = str(raw_value)

            encoded_key = quote(device_key)  # spaces -> %20
            encoded_value = quote(wire_value)
            payload = f'{{%22{encoded_key}%22:%22{encoded_value}%22}}'

            applied = False
            for attempt in range(verify_retries):
                await self._async_call(
                    CMD_YAMAHA_SET.format(payload=payload), expect_json=False
                )
                await asyncio.sleep(0.1 * attempt)
                try:
                    status = await self.async_get_sound_settings()
                except YamahaSoundbarApiError:
                    continue
                if device_key in status and str(status[device_key]).strip(
                    "\"'"
                ).lower() == wire_value.lower():
                    applied = True
                    break
                _LOGGER.debug(
                    "Attempt %s: '%s' not yet confirmed as '%s' (got %s)",
                    attempt + 1,
                    device_key,
                    wire_value,
                    status.get(device_key),
                )
            if applied:
                _LOGGER.info("Sound setting '%s' set to '%s'", field, wire_value)
            else:
                _LOGGER.warning(
                    "Sound setting '%s' could not be confirmed on %s after %s attempts",
                    field,
                    self._host,
                    verify_retries,
                )
            results[field] = applied

        return results
