# AGENTS.md

Instructions for AI coding agents. Human-oriented docs: `README.md` and `CONTRIBUTING.md`.

## What this is

Unofficial controller remapper for the game STAGE TOUR. It edits control scheme JSON TextAssets inside one of the game's Unity Addressables bundles (`pcgroup*.bundle`) in the user's own install.

## Layout

| File | Role |
|---|---|
| `patch_controls.py` | Core logic and command line: find the game and bundle, patch, restore |
| `gui.py` | Local HTTP server for the editor; imports `patch_controls` |
| `ui.html` | The editor page (single file, no build step) |
| `start.bat`, `apply.bat`, `restore.bat` | Windows launchers |
| `VERSION` | Release version |

## Checks

```bash
python -m py_compile gui.py patch_controls.py
```

There are no tests. To verify behaviour, patch and restore a copy of a bundle with `--game-dir` and confirm the restored file is byte-identical.

## Hard rules

- Never commit or redistribute game files.
- No dependencies besides `UnityPy`.
- Pick the platform folder (`StandaloneWindows64` / `StandaloneLinux64`) by what exists, never by `os.name`: Proton runs the Windows build on Linux.
- Detect the game by `StageTour_Data`, not `StageTour.exe`.
- Patch from the `.orig` backup and never overwrite that backup.
- The editor server must stay bound to `127.0.0.1`, keep the token and Host checks, and only accept whitelisted bindings.

## Releases

Bumping `VERSION` on `master` publishes a release (`.github/workflows/release.yml`). Don't bump it unless asked. A new file that users need must be added to the `cp` line in that workflow.
