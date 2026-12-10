#!/usr/bin/env python3
"""Stage Tour Controller Remap - unofficial patcher.

Rebinds the five lanes of the gamepad schemes ("Controle: classico" = Shoulders,
and Default) inside the game's own bundle. Works on YOUR copy of the game and
keeps a backup (<bundle>.orig). Nothing from the game is redistributed here.

Usage:
  python patch_controls.py                       # interactive: asks for each color
  python patch_controls.py --config layout.json  # layout from a file (see layout.example.json)
  python patch_controls.py --green LT --red LB --yellow RB --blue RT --orange A
  python patch_controls.py --scheme both         # shoulders | default | both
  python patch_controls.py --game-dir "D:/SteamLibrary/steamapps/common/STAGE TOUR"
  python patch_controls.py --restore             # put the original back
"""
import argparse, gc, glob, json, os, re, shutil, sys

BUTTONS = {
    "LT": "<Gamepad>/leftTrigger", "RT": "<Gamepad>/rightTrigger",
    "LB": "<Gamepad>/leftShoulder", "RB": "<Gamepad>/rightShoulder",
    "A": "<Gamepad>/buttonSouth", "B": "<Gamepad>/buttonEast",
    "X": "<Gamepad>/buttonWest", "Y": "<Gamepad>/buttonNorth",
    "DUP": "<Gamepad>/dpad/up", "DDOWN": "<Gamepad>/dpad/down",
    "DLEFT": "<Gamepad>/dpad/left", "DRIGHT": "<Gamepad>/dpad/right",
    "L3": "<Gamepad>/leftStickPress", "R3": "<Gamepad>/rightStickPress",
}
LANES = ["green", "red", "yellow", "blue", "orange"]
DEFAULTS = {"green": "LT", "red": "LB", "yellow": "RB", "blue": "RT", "orange": "A"}
SCHEMES = {"shoulders": "Gamepad.Controller.Shoulders", "default": "Gamepad.Controller.Default"}
# Windows build (also what Proton installs) and native Linux build.
PLATFORM_DIRS = ("StandaloneWindows64", "StandaloneLinux64")


def steam_libraries():
    roots = []
    if os.name == "nt":
        try:
            import winreg
            for hive, key in ((winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam"),
                              (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam")):
                try:
                    with winreg.OpenKey(hive, key) as k:
                        for name in ("SteamPath", "InstallPath"):
                            try: roots.append(winreg.QueryValueEx(k, name)[0])
                            except OSError: pass
                except OSError: pass
        except ImportError: pass
        roots += [r"C:\Program Files (x86)\Steam", r"C:\Program Files\Steam"]
    else:
        h = os.path.expanduser("~")
        roots += [h + "/.local/share/Steam", h + "/.steam/steam",
                  h + "/.var/app/com.valvesoftware.Steam/.local/share/Steam"]
    libs = []
    for r in roots:
        if not os.path.isdir(r): continue
        libs.append(r)
        vdf = os.path.join(r, "steamapps", "libraryfolders.vdf")
        if os.path.isfile(vdf):
            txt = open(vdf, encoding="utf-8", errors="replace").read()
            libs += [p.replace("\\\\", "\\") for p in re.findall(r'"path"\s+"([^"]+)"', txt)]
    return list(dict.fromkeys(libs))


def is_game(path):
    # Not StageTour.exe: the native Linux build has no .exe.
    return os.path.isdir(os.path.join(path, "StageTour_Data"))


def bundle_dir(game):
    """Pick by what is installed, not by OS: Proton runs the Windows build on Linux."""
    aa = os.path.join(game, "StageTour_Data", "StreamingAssets", "aa")
    for name in PLATFORM_DIRS:
        d = os.path.join(aa, name)
        if glob.glob(os.path.join(d, "pcgroup*.bundle")):
            return d
    return os.path.join(aa, PLATFORM_DIRS[0])


def find_game(arg):
    if arg:
        return arg
    for lib in steam_libraries():
        p = os.path.join(lib, "steamapps", "common", "STAGE TOUR")
        if is_game(p):
            return p
    sys.exit("Could not find STAGE TOUR. Pass --game-dir \"<path to the STAGE TOUR folder>\".")


def find_bundle(game):
    import UnityPy
    for f in sorted(glob.glob(os.path.join(bundle_dir(game), "pcgroup*.bundle"))):
        env = UnityPy.load(f)
        for o in env.objects:
            if o.type.name == "TextAsset" and o.read().m_Name.startswith("Gamepad."):
                del env, o
                gc.collect()
                return f
    sys.exit("Could not find the gamepad schemes bundle. Is the game up to date / unmodified?")


def text_of(d):
    s = d.m_Script
    return s if isinstance(s, str) else bytes(s).decode("utf8")


def patch(src, dst, lanes, schemes):
    import UnityPy
    env = UnityPy.load(src)
    done = []
    for o in env.objects:
        if o.type.name != "TextAsset":
            continue
        d = o.read()
        if d.m_Name not in schemes:
            continue
        raw = text_of(d)
        bom = raw.startswith("\ufeff")
        j = json.loads(raw.lstrip("\ufeff"))
        b = j["Schemes"][0]["Bindings"]
        if "FiveLaneGamepad/Lane1" not in b:
            print("  skip", d.m_Name, "(no FiveLaneGamepad bindings)"); continue
        for i, color in enumerate(LANES, 1):
            b["FiveLaneGamepad/Lane%d" % i] = [BUTTONS[lanes[color]]]
        if "FiveLaneGamepad/Lane3Alt" in b:
            b["FiveLaneGamepad/Lane3Alt"] = []
        d.m_Script = ("\ufeff" if bom else "") + json.dumps(j, indent=2, ensure_ascii=False)
        d.save()
        done.append(d.m_Name)
    if not done:
        sys.exit("Nothing was patched.")
    with open(dst, "wb") as fh:
        fh.write(env.file.save(packer="original"))
    return done


def read_schemes(src, wanted):
    """{asset name: Bindings dict} for the wanted scheme assets in a bundle."""
    import UnityPy
    out = {}
    for o in UnityPy.load(src).objects:
        if o.type.name == "TextAsset":
            d = o.read()
            if d.m_Name in wanted:
                out[d.m_Name] = json.loads(text_of(d).lstrip("\ufeff"))["Schemes"][0]["Bindings"]
    gc.collect()
    return out


def patch_bindings(src, dst, edits):
    """edits = {scheme asset name: {action: [binding paths]}}. Writes a new bundle to dst."""
    import UnityPy
    env = UnityPy.load(src)
    done = []
    for o in env.objects:
        if o.type.name != "TextAsset":
            continue
        d = o.read()
        if d.m_Name not in edits:
            continue
        raw = text_of(d)
        j = json.loads(raw.lstrip("\ufeff"))
        b = j["Schemes"][0]["Bindings"]
        for action, paths in edits[d.m_Name].items():
            b[action] = list(paths)
        d.m_Script = ("\ufeff" if raw.startswith("\ufeff") else "") + json.dumps(j, indent=2, ensure_ascii=False)
        d.save()
        done.append(d.m_Name)
    if not done:
        raise RuntimeError("Nothing was patched.")
    with open(dst, "wb") as fh:
        fh.write(env.file.save(packer="original"))
    del env
    gc.collect()
    return done


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game-dir")
    ap.add_argument("--config", help="JSON file with green/red/yellow/blue/orange/scheme")
    ap.add_argument("--scheme", choices=["shoulders", "default", "both"], default="shoulders")
    ap.add_argument("--restore", action="store_true")
    for c in LANES:
        ap.add_argument("--" + c, default=None, type=str.upper, help="button for the %s lane (default %s)" % (c, DEFAULTS[c]))
    a = ap.parse_args()
    interactive = len(sys.argv) == 1 and sys.stdin.isatty()
    cfg = {}
    if a.config:
        cfg = json.load(open(a.config, encoding="utf-8"))
    if "scheme" in cfg and "--scheme" not in sys.argv:
        a.scheme = str(cfg["scheme"]).lower()
    for c in LANES:  # priority: command line > config file > default
        if getattr(a, c) is None:
            setattr(a, c, str(cfg.get(c, DEFAULTS[c])).upper())
    if interactive:
        print("Stage Tour layout - press Enter to keep the value in [brackets].")
        print("Buttons:", ", ".join(sorted(BUTTONS)))
        for c in LANES:
            while True:
                v = (input("%s lane [%s]: " % (c.capitalize(), getattr(a, c))).strip().upper()
                     or getattr(a, c))
                if v in BUTTONS: setattr(a, c, v); break
                print("  unknown button")
        v = input("Scheme shoulders/default/both [%s]: " % a.scheme).strip().lower()
        if v in ("shoulders", "default", "both"): a.scheme = v
    for c in LANES:
        if getattr(a, c) not in BUTTONS:
            sys.exit("Unknown button for %s: %s (valid: %s)" % (c, getattr(a, c), ", ".join(sorted(BUTTONS))))

    game = find_game(a.game_dir)
    print("Game:", game)
    if a.restore:
        origs = glob.glob(os.path.join(bundle_dir(game), "pcgroup*.bundle.orig"))
        if not origs:
            sys.exit("No backup found - nothing to restore (or use Steam > Verify integrity of game files).")
        for o in origs:
            shutil.copyfile(o, o[:-5]); print("Restored", os.path.basename(o[:-5]))
        return

    lanes = {c: getattr(a, c) for c in LANES}
    if len(set(lanes.values())) != 5:
        sys.exit("Each color needs a different button: %s" % lanes)
    bundle = find_bundle(game)
    backup = bundle + ".orig"
    if not os.path.exists(backup):
        shutil.copyfile(bundle, backup); print("Backup created:", os.path.basename(backup))
    names = list(SCHEMES.values()) if a.scheme == "both" else [SCHEMES[a.scheme]]
    tmp = bundle + ".tmp"
    done = patch(backup, tmp, lanes, names)   # always patch from the pristine backup
    gc.collect()
    try:
        os.replace(tmp, bundle)
    except PermissionError:
        shutil.copyfile(tmp, bundle); os.remove(tmp)
    print("Patched:", ", ".join(done))
    print("Layout:", ", ".join("%s=%s" % (c.capitalize(), lanes[c]) for c in LANES))
    print("Close the game before patching. In-game use 'Controller: classic' with the 5-lane gamepad.")


if __name__ == "__main__":
    try:
        import UnityPy  # noqa: F401
    except ImportError:
        sys.exit("Missing dependency. Run:  python -m pip install UnityPy")
    main()
