# Stage Tour Controller Remap

Unofficial tool to remap the **5-lane gamepad** controls in *STAGE TOUR* (Steam, AppID 4452700) so the lanes sit where you want them, for example a Guitar Hero-style layout on a regular controller.

![In-game: LT, LB, RB, RT and A on the lane buttons](docs/ingame.png)

Default layout:

| Lane | Button |
|---|---|
| Green | LT |
| Red | LB |
| Yellow | RB |
| Blue | RT |
| Orange | A |

Star Power stays on Select. Menus are untouched. Every color can be moved to any button you like.

> Not affiliated with the game's developers or publisher. This tool does **not** contain or redistribute any game files: it edits the file in *your own* installation and keeps a backup next to it.
>
> **Status:** confirmed working in game on a handheld PC running Linux (Proton). The patcher is also verified at file level (patch, re-read, byte-identical restore). Reports from Windows and other setups are welcome: please open an issue with your result.

## Graphical editor (recommended)

Double-click **`start.bat`** (Windows) or run `python3 gui.py` (Linux). Your browser opens a local page (nothing leaves your PC) where you can:

- pick the button for **every** action: lanes, Star Power, track speed, menus, drums, vocals;
- switch the labels between **Xbox** (A/B/X/Y, LB/RB, LT/RT) and **PlayStation** (✕ ○ □ △, L1/R1, L2/R2);
- assign several buttons to one action, and get a warning when a button is used twice;
- load the **Guitar Hero preset** in one click, edit either scheme, restore the original.

**Important:** this *replaces* the game's built-in scheme **"Controller: classic"** (pt-BR "Controle: clássico") in your game files, so select that scheme in-game. A backup is kept and *Restore* brings it back.

## Command line (Windows)

1. Install [Python 3](https://www.python.org/downloads/) (tick **Add to PATH**).
2. Close the game.
3. Double-click `apply.bat`. It asks which button each color should use (Enter keeps the default).
4. In game, pick **Controller: classic** (pt-BR "Controle: clássico") as the control scheme with the 5-lane gamepad.

To undo: double-click `restore.bat`, or use Steam > Properties > Installed Files > *Verify integrity*.

## Use (Linux / Steam Deck / Proton)

```bash
python3 -m pip install UnityPy
python3 patch_controls.py            # interactive
```

On immutable distros without pip, run it from a venv or on another machine and copy the patched bundle over (back up the `.orig` first).

## Customize

Interactive, flags, or a file:

```bash
python patch_controls.py --green LT --red LB --yellow RB --blue RT --orange A
python patch_controls.py --config layout.json        # see layout.example.json
python patch_controls.py --scheme both               # shoulders (classic) | default | both
python patch_controls.py --game-dir "D:/SteamLibrary/steamapps/common/STAGE TOUR"
python patch_controls.py --restore
```

Buttons: `LT RT LB RB A B X Y DUP DDOWN DLEFT DRIGHT L3 R3`. Each color needs a different button. Priority: command line, then `--config`, then defaults.

## Requirements

Python 3.9+ and the `UnityPy` package (`start.bat` installs it for you). No other dependencies. The editor listens only on `127.0.0.1` and requires a random per-run token.

## Troubleshooting

- **"Game not found"**: paste the folder that contains `StageTour_Data` (Steam: right-click the game, Manage, Browse local files).
- **Nothing changed in game**: make sure the game was closed while applying, and that you selected **Controller: classic** in the game's settings.
- **The game won't start or shows errors after patching**: press *Restore original game file* (or `restore.bat`), or use Steam's *Verify integrity*, then open an issue with your setup.
- **After a game update the layout is gone**: the update replaced the file. Apply again.

## Notes

- Game updates or *Verify integrity* restore the original file. Run the tool again afterwards.
- The patcher always re-patches from the pristine `.orig`, so running it repeatedly never stacks changes.
- How it works: control schemes are JSON text assets in an Addressables bundle (`pcgroupb_*.bundle`). The tool rewrites `FiveLaneGamepad/Lane1..5` with [UnityPy](https://github.com/K0lb3/UnityPy).

## License

MIT, see `LICENSE`.
