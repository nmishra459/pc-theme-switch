# PC theme switch

One Stream Deck key switches the whole desk setup between four colour themes:
**Cyan & Red**, **Purple**, **Cyan** and **Black & White**.

## What changes with the theme

| Part | How |
|---|---|
| Fans, Strimers, AIO pump ring (Lian Li) | L-Connect 3 service local HTTP API (`windows/LConnect/lconnect_apply.py`) |
| AIO screen template, 8.8" screen picture | Same API (`screens.json` maps theme → template / image) |
| RAM, keyboard, motherboard | OpenRGB SDK client (`windows/OpenRGB/orgb.py`); RAM colour is saved to the module |
| Both wallpapers | Wallpaper Engine CLI (`-control openWallpaper` / `applyProperties`) |
| Desktop background | `SystemParametersInfo` |
| Stream Deck | One profile per theme; each key has its own animated GIF |

Main entry point: `windows/Switch-Theme.ps1 -Theme cyanred|purple|cyan|bw`.

## Stream Deck keys

| Column | Top | Middle | Bottom |
|---|---|---|---|
| 1 | Genshin (door) | Star Rail (express train) | ZZZ (video tape) |
| 2 | Record | Mic | Audio output |
| 3 | Sleep | OBS stream | Twitch |
| 4 | Monitor off | OBS | Close window |
| 5 | Lights on/off | **Theme** | Wallpaper pause |

Icons are drawn in code (`streamdeck/generator`, Pillow) and rendered per theme into
`streamdeck/icons/<theme>/`. Every icon has its own subtle loop.

## Background helpers

- **`orgb.py watch`**: started automatically, once a minute it repaints any RGB device that drifted
  off the theme (e.g. after sleep). Single instance, no work when colours already match.
- **`Toggle-Lights.ps1`**: all RGB off (brightness 0 on Lian Li gear, AIO panel off, 8.8" shows
  black), and back on in the current theme.
- **`Toggle-Wallpaper.ps1`**: pause / resume Wallpaper Engine.
- **`led_guard.py`**: at logon, makes sure L-Connect owns the 8.8" screen's LED strip.

## Scheduled tasks (created by `Setup-ThemeSwitch.ps1`)

`\ThemeSwitch\OpenRGB-Server` (OpenRGB SDK server, elevated), `\ThemeSwitch\OpenRGB-Reapply`
(logon → `orgb.py apply-current`), plus the per-theme L-Connect preset tasks (legacy).

## Known issue

The 8.8" screen's LED edge strip can be grabbed by a second OpenRGB instance (Windows service).
`Fix OpenRGB (admin, once).bat` removes that service.

## Not included

Wallpaper Engine projects and the 4K wallpaper renders (large, based on Workshop wallpapers),
L-Connect preset snapshots (device-specific), logs.
