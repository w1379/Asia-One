"""Run the published Blender departments in order. Use a fresh, writable checkout."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SCENES = ROOT / "scenes"
# Each scene is read by the next process. The pre-fusion pass is a separate file.
STAGES = (
    ("v1", "Asia One.blend", "scene.py", ()),
    ("v2", "Asia One - Edition II.blend", "v2/assemble.py", ("--edit",)),
    ("pre-fusion", "Edition III - Pre-fusion.blend", "v3/build.py", ("--name", "Edition III - Pre-fusion.blend")),
    ("v3", "Asia One - Edition III.blend", "v3/solar_conform.py", ("--name", "Asia One - Edition III.blend")),
    ("districts", "Asia One - City Districts.blend", "v3/market_quarter/build.py", ()),
    ("south", "Asia One - Luyin South Bank.blend", "v3/river_ward/build.py", ()),
    ("twilight", "Asia One - Luyin South Bank - Twilight.blend", "v3/river_ward/twilight.py", ()),
    ("panorama", "Asia One - Luyin South Bank - Panorama.blend", "v3/river_ward/panorama_environment.py", ()),
    ("north", "Asia One - Luyin North Quay.blend", "v3/river_ward/north_front.py", ()),
    ("river", "Asia One - River Run.blend", "river_film/build.py", ()),
    ("city", "Asia One - Luyin City.blend", "river_city_film/build.py", ()),
)
NAMES = [stage[0] for stage in STAGES]
CHECKS = {
    "v2": ("v2/check_scene.py", ("--output", "proofs/v2-check.json")),
    "v3": ("v3/verify_scene.py", ()),
    "districts": ("v3/market_quarter/verify.py", ()),
    "south": ("v3/river_ward/verify.py", ()),
    "river": ("river_film/check_scene.py", ()),
    "city": ("river_city_film/inspect_edit.py", ()),
}


def run(program, *args):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1")
    env.pop("ASIA_BLEND", None)  # scene.py has a standalone filename override.
    cmd = [str(program), *map(str, args)]
    print(">", subprocess.list2cmdline(cmd), flush=True)
    subprocess.run(cmd, cwd=ROOT, env=env, check=True)


def blender(exe, script, seed=None, options=()):
    args = ["-b", "--factory-startup", "--disable-autoexec"]
    if seed:
        path = SCENES / seed
        if not path.is_file():
            raise SystemExit(f"Missing seed {path}. Run the preceding stage first.")
        args.append(path)
    args.extend(["--python-exit-code", "3", "-P", ROOT / "production" / script])
    if options:
        args.extend(["--", *options])
    run(exe, *args)


def prepare(exe, first_only):
    if not shutil.which("ffmpeg"):
        raise SystemExit("The soundtrack recipes need ffmpeg on PATH.")
    asset_options = ("--first-edition",) if first_only else ()
    run(sys.executable, "-B", ROOT / "tools/assets.py", "verify", *asset_options)
    blender(exe, "cloud_field.py")
    run(sys.executable, "-B", ROOT / "audio/mix.py")
    if first_only:
        return
    blender(exe, "v2/condensate.py")
    for mix in ("audio/v2/mix.py", "audio/v3/mix.py", "production/river_film/sound.py",
                "production/river_city_film/sound.py"):
        run(sys.executable, "-B", ROOT / mix)


def build_scenes(exe, first, last):
    start, end = NAMES.index(first), NAMES.index(last)
    if start > end:
        raise SystemExit("The first stage must precede the last stage.")
    for _, name, _, _ in STAGES[start:end+1]:
        if (SCENES / name).exists():
            raise SystemExit(f"Output already exists: {name}. Choose a fresh copy or a later --from-stage.")
    planned = NAMES[start:end+1]
    if "v2" in planned or "v1" in planned:
        options = () if "v2" in planned else ("--first-edition",)
        run(sys.executable, "-B", ROOT / "tools/assets.py", "verify", *options)
    prepared = {
        "v1": ("media/axial_condensate.vdb", "audio/master.wav"),
        "v2": ("media/axial_cirrus.vdb", "audio/v2/master.wav"),
        "pre-fusion": ("audio/v3/master.wav",),
        "river": ("audio/river_film/mix.wav",),
        "city": ("audio/river_city_film/mix.wav",),
    }
    for stage in planned:
        for path in prepared.get(stage, ()):
            if not (ROOT / path).is_file():
                raise SystemExit(f"Missing {path} for {stage}. Run the matching prepare step first.")
    SCENES.mkdir(exist_ok=True)
    for i in range(start, end+1):
        stage, name, script, options = STAGES[i]
        print(f"[{stage}] {name}", flush=True)
        blender(exe, script, STAGES[i-1][1] if i else None, options)
        output = SCENES / name
        if not output.is_file() or output.stat().st_size == 0:
            raise SystemExit(f"Blender exited without generating {output}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--blender", default=os.environ.get("BLENDER", "blender"),
                   help="Blender 5.2 executable (default: BLENDER or blender on PATH)")
    actions = p.add_subparsers(dest="action", required=True)
    actions.add_parser("list", help="print the stage IDs, seeds and scripts")
    prep = actions.add_parser("prepare", help="bake both VDBs and regenerate the five mainline mixes")
    prep.add_argument("--first-only", action="store_true", help="only generate the first-edition VDB and mix")
    model = actions.add_parser("scenes", help="build a contiguous range into scenes/")
    model.add_argument("--from-stage", choices=NAMES, default="v1")
    model.add_argument("--through", choices=NAMES, default="city")
    check = actions.add_parser("check", help="run the production checks on an already-built stage")
    check.add_argument("stage", choices=CHECKS)
    actions.add_parser("preview", help="render camera A at frame 499 into proofs/frame499.png")
    args = p.parse_args()
    if args.action == "list":
        for i, (stage, name, script, options) in enumerate(STAGES):
            seed = STAGES[i-1][1] if i else "empty scene"
            print(f"{stage:12} {seed} -> {name}   production/{script} {' '.join(options)}")
        return
    exe = shutil.which(args.blender)
    if not exe:
        p.error("Set BLENDER or pass --blender with the path to Blender 5.2.")
    (ROOT / "proofs/v3").mkdir(parents=True, exist_ok=True)
    if args.action == "prepare":
        prepare(exe, args.first_only)
    elif args.action == "scenes":
        build_scenes(exe, args.from_stage, args.through)
    elif args.action == "check":
        script, options = CHECKS[args.stage]
        blender(exe, script, STAGES[NAMES.index(args.stage)][1], options)
    elif args.action == "preview":
        blender(exe, "render.py", STAGES[0][1], ("--shot", "A", "--frames", "499",
                "--width", "320", "--height", "150", "--samples", "2", "--still", "--name", "frame499"))


if __name__ == "__main__":
    main()
