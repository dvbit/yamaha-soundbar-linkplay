# Yamaha Soundbar (LinkPlay) — Home Assistant Integration

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg?style=for-the-badge)](https://github.com/hacs/integration)

Standalone, Config Flow based Home Assistant integration for Yamaha
soundbars built on the LinkPlay A118 platform (tested lineage: YAS-109,
YAS-209, ATS-1090, ATS-2090, SR-X40A, SR-X50A, ATS-X500 — same device
family as the reference project below).

This is a modern rewrite of [osk2/yamaha-soundbar](https://github.com/osk2/yamaha-soundbar),
rebuilt with:
- UI Config Flow (no YAML) + Zeroconf auto-discovery (`_linkplay._tcp.local.`)
- Native `select`/`switch`/`number` entities for sound settings, in addition
  to the original `sound_settings` service
- `DataUpdateCoordinator` polling every 5 seconds
- Full logging at DEBUG/INFO/WARNING levels
- EN/IT/FR/ES/DE localization

Multiroom is **not** implemented (out of scope by design for this project).

## Installation (HACS)

1. HACS → Integrations → ⋮ → Custom repositories → add this repo URL, category "Integration"
2. Install "Yamaha Soundbar (LinkPlay)"
3. Restart Home Assistant
4. Settings → Devices & Services → Add Integration → "Yamaha Soundbar (LinkPlay)"
   (or accept the Zeroconf discovery notification if your device was found automatically)

## Entities

| Entity | Description |
|---|---|
| `media_player.*` | Power (best-effort, see note below), volume, mute, source select, transport controls, `play_media` for direct stream URLs |
| `select.*_sound_program` | `music` / `sports` / `tv program` / `game` / `movie` / `stereo` |
| `switch.*_3d_surround` | 3D surround on/off |
| `switch.*_clear_voice` | Clear voice on/off |
| `switch.*_bass_extension` | Bass extension on/off |
| `switch.*_power_saving` | Power saving mode on/off |
| `number.*_subwoofer_volume` | Subwoofer volume, -4..4 |

### ⚠️ Known limitation: power on/off

There is no verified, documented "true standby" command for this device
family. Like the reference implementation, `media_player.turn_on` /
`turn_off` are a **best-effort mapping to the `power_saving` flag**, not a
real hardware standby. This is intentional — we do not invent undocumented
commands.

### Sources

There is no documented API to enumerate the physical inputs wired on a
given hardware model. The integration ships a default set of known
LinkPlay/Yamaha `switchmode` keys (wifi, line-in, line-in2, optical,
co-axial, bluetooth, HDMI, RCA, XLR, cd, FM, udisk, TFcard). You can
relabel or narrow this list from the integration's **Configure** (Options)
screen, as `key:label` comma-separated pairs, e.g.:

```
optical:TV, bluetooth:Bluetooth, wifi:Network
```

## Service: `yamaha_soundbar_linkplay.sound_settings`

Set one or more sound options in a single call. Each field is sent to the
device individually and verified via readback (matches the reference
implementation's retry/verify behaviour).

```yaml
action: yamaha_soundbar_linkplay.sound_settings
data:
  entity_id: media_player.yamaha_soundbar
  sound_program: movie
  clear_voice: true
  surround: true
```

Fields: `sound_program`, `subwoofer_volume` (-4..4), `surround`,
`clear_voice`, `bass_extension`, `power_saving` — all optional.

## Technical basis (verified sources, nothing invented)

- Device endpoint: `https://<host>/httpapi.asp?command=<cmd>`, HTTPS with a
  client certificate bundled with the integration (`client.pem`, identical
  across units of this hardware family — not a personal secret), hostname
  verification disabled. Source: `osk2/yamaha-soundbar` `media_player.py`.
- Playback/volume/source: standard LinkPlay `setPlayerCmd:*` and
  `getPlayerStatus` commands.
- Sound options: proprietary `YAMAHA_DATA_GET` / `YAMAHA_DATA_SET:{"key":"value"}`
  commands, one key per call, JSON keys `sound program`, `subwoofer volume`,
  `3D surround`, `clear voice`, `bass extension`, `power saving`.
- Zeroconf service type `_linkplay._tcp.local.`: verified against Home
  Assistant core's own `linkplay` integration `manifest.json`.

## Original specification (as confirmed before implementation)

- Config Flow architecture (no YAML)
- Zeroconf/SSDP discovery + manual IP fallback
- `DataUpdateCoordinator`, 5s polling
- `media_player`: power, volume, mute, source select, transport controls,
  `play_media` for direct URL/stream, no multiroom
- `select.sound_program`, `switch.surround`, `switch.clear_voice`,
  `switch.bass_extension`, `switch.power_saving`, `number.subwoofer_volume`
  (-4..4)
- `sound_settings` service (multi-field, backward compatible with the
  original project)
- EN/IT/FR/ES/DE localization
- DEBUG logging for every HTTP call, INFO for relevant state changes,
  WARNING/ERROR on communication failures
- Initial version: `1.0.0`

## License

MIT — see [LICENSE](LICENSE).
