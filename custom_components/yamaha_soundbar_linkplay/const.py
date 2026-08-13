"""Constants for the Yamaha Soundbar (LinkPlay) integration.

Spec ref: REQ-1 (architecture), REQ-4 (media_player), REQ-5 (sound entities).

All command strings below are verified against the reference implementation
https://github.com/osk2/yamaha-soundbar (media_player.py) and are NOT
guessed. Do not add commands here without a documented/verified source.
"""
from __future__ import annotations

from datetime import timedelta

DOMAIN = "yamaha_soundbar_linkplay"
DEFAULT_NAME = "Yamaha Soundbar"

# --- REQ-3: coordinator polling interval -----------------------------------
UPDATE_INTERVAL = timedelta(seconds=5)

# --- Connection -------------------------------------------------------------
# The device httpapi.asp endpoint is served over HTTPS with a client
# certificate embedded in the firmware (identical across units of the same
# hardware family: LinkPlay A118-based Yamaha soundbars). Hostname/cert
# verification must be disabled, matching the reference implementation.
# Source: osk2/yamaha-soundbar media_player.py::async_call_yamaha_httpapi
CLIENT_CERT_FILENAME = "client.pem"
HTTP_TIMEOUT_FIRST = 10
HTTP_TIMEOUT = 8

CONF_SOURCES = "sources"
CONF_SOURCES_TEXT = "sources_text"

# --- httpapi.asp commands ----------------------------------------------------
CMD_GET_PLAYER_STATUS = "getPlayerStatus"
CMD_GET_STATUS_EX = "getStatusEx"
CMD_PAUSE = "setPlayerCmd:pause"
CMD_RESUME = "setPlayerCmd:resume"
CMD_STOP = "setPlayerCmd:stop"
CMD_NEXT = "setPlayerCmd:next"
CMD_PREV = "setPlayerCmd:prev"
CMD_VOLUME = "setPlayerCmd:vol:{value}"
CMD_MUTE = "setPlayerCmd:mute:{value}"
CMD_SWITCH_MODE = "setPlayerCmd:switchmode:{source}"
CMD_PLAY_URL = "setPlayerCmd:play:{url}"
CMD_YAMAHA_GET = "YAMAHA_DATA_GET"
CMD_YAMAHA_SET = "YAMAHA_DATA_SET:{payload}"

# --- getPlayerStatus field names (verified) ----------------------------------
FIELD_VOLUME = "vol"
FIELD_MUTE = "mute"
FIELD_STATUS = "status"
FIELD_MODE = "mode"
FIELD_CURPOS = "curpos"
FIELD_TOTLEN = "totlen"
FIELD_URI = "uri"

# --- getPlayerStatus status/mode values (verified) ---------------------------
STATUS_PLAY = "play"
STATUS_LOAD = "load"
STATUS_PAUSE = "pause"
STATUS_STOP = "stop"
MODE_IDLE_VALUES = ("-1", "0")

# Known switchmode input keys (LinkPlay/Yamaha standard set). There is no
# documented endpoint to enumerate the inputs actually wired on a given
# hardware model, so this fixed list is used as the "auto" default and can be
# narrowed/relabeled per-device via the Options Flow (manual fallback).
# Source: osk2/yamaha-soundbar media_player.py SOURCES_MAP / switchmode calls
DEFAULT_SOURCES: dict[str, str] = {
    "wifi": "Network",
    "line-in": "Line In",
    "line-in2": "Line In 2",
    "optical": "Optical",
    "co-axial": "Coaxial",
    "bluetooth": "Bluetooth",
    "HDMI": "HDMI",
    "RCA": "RCA",
    "XLR": "XLR",
    "cd": "CD",
    "FM": "FM",
    "udisk": "USB",
    "TFcard": "TF Card",
}

# Maps the numeric "mode" reported by getPlayerStatus to a source key above,
# used to reflect the *currently active* source read back from the device.
# Source: osk2/yamaha-soundbar media_player.py SOURCES_MAP
MODE_TO_SOURCE: dict[str, str] = {
    "40": "line-in",
    "41": "bluetooth",
    "43": "optical",
    "44": "RCA",
    "45": "co-axial",
    "46": "FM",
    "47": "line-in2",
    "48": "XLR",
    "49": "HDMI",
    "50": "cd",
    "51": "Soundcard",
    "11": "udisk",
    "16": "TFcard",
    "21": "udisk",
    "52": "TFcard",
    "10": "wifi",
    "1": "wifi",
    "2": "wifi",
    "3": "wifi",
    "30": "wifi",
    "31": "wifi",
}

# --- YAMAHA_DATA_GET / YAMAHA_DATA_SET JSON keys (verified) -------------------
YKEY_SOUND_PROGRAM = "sound program"
YKEY_SUBWOOFER_VOLUME = "subwoofer volume"
YKEY_SURROUND = "3D surround"
YKEY_CLEAR_VOICE = "clear voice"
YKEY_BASS_EXTENSION = "bass extension"
YKEY_POWER_SAVING = "power saving"

# Sound program options (verified against services.yaml selector in the
# reference repo, values are sent verbatim to the device, spaces preserved).
SOUND_PROGRAMS = ["music", "sports", "tv program", "game", "movie", "stereo"]

SUBWOOFER_MIN = -4
SUBWOOFER_MAX = 4
SUBWOOFER_STEP = 1

# --- Services ------------------------------------------------------------
SERVICE_SOUND_SETTINGS = "sound_settings"
ATTR_SOUND_PROGRAM = "sound_program"
ATTR_SUBWOOFER_VOLUME = "subwoofer_volume"
ATTR_SURROUND = "surround"
ATTR_CLEAR_VOICE = "clear_voice"
ATTR_BASS_EXTENSION = "bass_extension"
ATTR_POWER_SAVING = "power_saving"

# NOTE (known limitation, documented, not invented): there is no verified
# "true standby" command for these devices. The reference implementation
# aliases turn_on/turn_off to the power_saving flag. We replicate that
# behaviour faithfully rather than inventing an unverified standby command.
