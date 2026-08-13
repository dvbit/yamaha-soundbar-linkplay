# Yamaha Soundbar (LinkPlay) — Integrazione Home Assistant

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg?style=for-the-badge)](https://github.com/hacs/integration)

Integrazione Home Assistant standalone, basata su Config Flow, per
soundbar Yamaha costruite sulla piattaforma LinkPlay A118 (famiglia
testata: YAS-109, YAS-209, ATS-1090, ATS-2090, SR-X40A, SR-X50A, ATS-X500 —
stessa famiglia hardware del progetto di riferimento sotto).

Riscrittura moderna di [osk2/yamaha-soundbar](https://github.com/osk2/yamaha-soundbar),
con:
- Config Flow via UI (niente YAML) + auto-discovery Zeroconf (`_linkplay._tcp.local.`)
- Entità native `select`/`switch`/`number` per le impostazioni audio, oltre
  al servizio `sound_settings` originale
- `DataUpdateCoordinator` con polling ogni 5 secondi
- Log completi a livello DEBUG/INFO/WARNING
- Localizzazione EN/IT/FR/ES/DE

Il multiroom **non** è implementato (fuori scope per scelta progettuale).

## Installazione (HACS)

1. HACS → Integrazioni → ⋮ → Repository personalizzati → aggiungi l'URL di questo repo, categoria "Integrazione"
2. Installa "Yamaha Soundbar (LinkPlay)"
3. Riavvia Home Assistant
4. Impostazioni → Dispositivi e Servizi → Aggiungi integrazione → "Yamaha Soundbar (LinkPlay)"
   (oppure accetta la notifica di discovery Zeroconf se il dispositivo viene trovato automaticamente)

## Entità

| Entità | Descrizione |
|---|---|
| `media_player.*` | Accensione (best-effort, vedi nota sotto), volume, mute, selezione sorgente, controlli di riproduzione, `play_media` per URL/stream diretti |
| `select.*_sound_program` | `music` / `sports` / `tv program` / `game` / `movie` / `stereo` |
| `switch.*_3d_surround` | Surround 3D on/off |
| `switch.*_clear_voice` | Voce chiara on/off |
| `switch.*_bass_extension` | Estensione bassi on/off |
| `switch.*_power_saving` | Risparmio energetico on/off |
| `number.*_subwoofer_volume` | Volume subwoofer, -4..4 |

### ⚠️ Limite noto: accensione/spegnimento

Non esiste un comando di "standby reale" verificato e documentato per
questa famiglia di dispositivi. Come nell'implementazione di riferimento,
`media_player.turn_on` / `turn_off` sono un **mapping best-effort sul flag
`power_saving`**, non un vero standby hardware. È una scelta intenzionale:
non inventiamo comandi non documentati.

### Sorgenti

Non esiste un'API documentata per enumerare gli ingressi fisici cablati su
un dato modello hardware. L'integrazione fornisce di default l'insieme
noto di chiavi `switchmode` standard LinkPlay/Yamaha (wifi, line-in,
line-in2, optical, co-axial, bluetooth, HDMI, RCA, XLR, cd, FM, udisk,
TFcard). Puoi rietichettare o restringere questo elenco dalla schermata
**Configura** (Opzioni) dell'integrazione, come coppie `chiave:etichetta`
separate da virgola, es.:

```
optical:TV, bluetooth:Bluetooth, wifi:Rete
```

## Servizio: `yamaha_soundbar_linkplay.sound_settings`

Imposta una o più opzioni audio in un'unica chiamata. Ogni campo viene
inviato al dispositivo singolarmente e verificato via readback (stesso
comportamento di retry/verifica dell'implementazione originale).

```yaml
action: yamaha_soundbar_linkplay.sound_settings
data:
  entity_id: media_player.yamaha_soundbar
  sound_program: movie
  clear_voice: true
  surround: true
```

Campi: `sound_program`, `subwoofer_volume` (-4..4), `surround`,
`clear_voice`, `bass_extension`, `power_saving` — tutti opzionali.

## Base tecnica (fonti verificate, nulla di inventato)

- Endpoint del dispositivo: `https://<host>/httpapi.asp?command=<cmd>`,
  HTTPS con certificato client incluso nell'integrazione (`client.pem`,
  identico su tutte le unità di questa famiglia hardware — non è un
  segreto personale), verifica hostname disabilitata. Fonte:
  `osk2/yamaha-soundbar` `media_player.py`.
- Riproduzione/volume/sorgente: comandi LinkPlay standard
  `setPlayerCmd:*` e `getPlayerStatus`.
- Opzioni audio: comandi proprietari `YAMAHA_DATA_GET` /
  `YAMAHA_DATA_SET:{"chiave":"valore"}`, una chiave per chiamata, chiavi
  JSON `sound program`, `subwoofer volume`, `3D surround`, `clear voice`,
  `bass extension`, `power saving`.
- Tipo servizio Zeroconf `_linkplay._tcp.local.`: verificato contro il
  `manifest.json` dell'integrazione core `linkplay` di Home Assistant.

## Specifica originale (come confermata prima dell'implementazione)

- Architettura Config Flow (niente YAML)
- Discovery Zeroconf/SSDP + fallback manuale IP
- `DataUpdateCoordinator`, polling 5s
- `media_player`: accensione, volume, mute, selezione sorgente, controlli
  di riproduzione, `play_media` per URL/stream diretti, nessun multiroom
- `select.sound_program`, `switch.surround`, `switch.clear_voice`,
  `switch.bass_extension`, `switch.power_saving`, `number.subwoofer_volume`
  (-4..4)
- Servizio `sound_settings` (multi-campo, retrocompatibile con il progetto
  originale)
- Localizzazione EN/IT/FR/ES/DE
- Log DEBUG per ogni chiamata HTTP, INFO per cambi di stato rilevanti,
  WARNING/ERROR sui fallimenti di comunicazione
- Versione iniziale: `1.0.0`

## Licenza

MIT — vedi [LICENSE](LICENSE).
