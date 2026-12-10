# Contributing

Thanks for helping! Bug reports, "it works / it doesn't" reports and pull requests are all welcome.

## Reporting

Open an issue with the *works or not* template and include your OS, whether the game runs natively or through Proton, and the full error message.

## Setup

You need Python 3.9+, `UnityPy` and your own installed copy of the game.

```bash
git clone https://github.com/lopesleo/stage-tour-remap
cd stage-tour-remap
python -m pip install UnityPy
python gui.py                    # graphical editor
python patch_controls.py --help  # command line
```

## Testing

There is no automated test suite. Test against a **copy** of your game folder so your install stays safe: copy `StageTour_Data/StreamingAssets/aa/<platform>/pcgroupb_*.bundle` into the same path under an empty folder, then:

```bash
python patch_controls.py --game-dir /path/to/copy
python patch_controls.py --game-dir /path/to/copy --restore
```

After restoring, the bundle must be byte-identical to the original. If you changed bindings or the editor, also check the result in game and say in the pull request which platform you tested.

## Rules

- **Never commit game files** (`*.bundle`, `*.orig`, extracted assets).
- `UnityPy` is the only dependency.
- Keep Windows, Proton / Steam Deck and native Linux working. Proton is Linux running the *Windows* build, so detect what is installed instead of checking the OS.
- Always patch from the `.orig` backup, so applying twice never stacks changes.
- User-facing text and docs are in English.

## Pull requests

Branch from `master`, keep the change focused, and use [Conventional Commits](https://www.conventionalcommits.org/) (`feat:`, `fix:`, `docs:`).

## Releases (maintainer)

Change the number in `VERSION` and push to `master`. GitHub Actions builds the zip and publishes the release. Pushes that don't change `VERSION` publish nothing.
