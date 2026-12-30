#!/usr/bin/env python3
"""Assert visible outcomes in disposable fleet jobs using Pillow. No reference images required."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import NamedTuple

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
TAPE = ROOT / "mod/assets/measurements/textures/item/tape_measure.png"
VIEW = (320, 85, 950, 580)


class Ink(NamedTuple):
    labels: int
    gold: int
    cyan: int
    red: int
    green: int
    blue: int


def require(ok: bool, message: str) -> None:
    if not ok:
        raise AssertionError(message)


def shot(job: Path, name: str, size: tuple[int, int] = (1280, 720)) -> Image.Image:
    path = job / (name + ".png")
    with Image.open(path) as raw:
        require(raw.size == size, f"{path} has size {raw.size}, expected {size}")
        return raw.convert("RGB")


def colors(image: Image.Image, area: tuple[int, int, int, int] = VIEW) -> Ink:
    """Ignore HUD and hand pixels. Allow lighting and renderer rounding at edges."""
    x0, y0, x1, y1 = area
    labels = gold = cyan = red = green = blue = 0
    data = image.load()
    for y in range(y0, y1):
        for x in range(x0, x1):
            r, g, b = data[x, y]
            if r > 229 and g >= 229 and b < 40:
                labels += 1
            if r >= 220 and 175 <= g <= 230 and b < 117 and r > g + 15:
                gold += 1
            if r < 56 and 129 <= g < 190 and 129 <= b < 190:
                cyan += 1
            if r >= 220 and g < 44 and b < 44:
                red += 1
            if g >= 220 and r < 44 and b < 44:
                green += 1
            if b >= 220 and r < 44 and g < 44:
                blue += 1
    return Ink(labels, gold, cyan, red, green, blue)


def check_icon(image: Image.Image, x0: int, y0: int, name: str) -> None:
    """The driver uses GUI scale two. Sample each opaque source texel in its 2×2 square."""
    with Image.open(TAPE) as raw:
        sprite = raw.convert("RGBA")
    checked = 0
    for x in range(16):
        for y in range(16):
            r, g, b, a = sprite.getpixel((x, y))
            if a == 255:
                sample = image.getpixel((x0 + 2 * x + 1, y0 + 2 * y + 1))
                delta = max(abs(v - actual) for v, actual in zip((r, g, b), sample))
                require(delta <= 5, f"{name} sprite mismatch at ({x}, {y})")
                checked += 1
    require(checked == 88, "Expected 88 opaque tape pixels")


def check_box(image: Image.Image, name: str, edges: bool = True) -> None:
    # At x=2.5, z=-5.5, pitch=2, the near edge labels for X, Z and Y
    # project into three separate small windows. SimHost checks their strings.
    for region in ((620, 181, 655, 212), (853, 198, 876, 221), (875, 324, 899, 353)):
        require(colors(image, region).labels > 20, f"{name} lost a label near {region}")
    count = colors(image)
    if edges:
        require(count.gold > 2350, f"{name} is missing box edges, got {count}")
    else:
        require(count.gold == 0, f"{name} leaks wireframe through the wall, got {count}")


def check_default(job: Path) -> None:
    check_icon(shot(job, "held"), 464, 682, "hotbar")
    check_icon(shot(job, "inventory"), 462, 448, "creative inventory")
    check_icon(shot(job, "container"), 480, 478, "chest screen")
    for name in ("held", "away", "reset", "offundo", "container"):
        ink = colors(shot(job, name))
        require(ink.labels == ink.gold == 0, f"{name} retained a mark, got {ink}")
    for name in ("first", "afterair", "offhand"):
        ink = colors(shot(job, name))
        require(ink.labels > 350 and ink.gold > 600, f"{name} missing starting cube, got {ink}")
    for name in ("drag", "locked"):
        ink = colors(shot(job, name))
        require(ink.labels > 580 and ink.gold > 1450, f"{name} missing extended box, got {ink}")
    for name in ("box", "f1", "night", "undone", "airundo", "another", "offlock", "handchange"):
        check_box(shot(job, name), name)
    check_box(shot(job, "obscured"), "obscured", edges=False)
    glass = colors(shot(job, "glass"))
    wall = colors(shot(job, "partial"))
    require(glass.gold > wall.gold > 200 and min(glass.labels, wall.labels) > 80,
            f"Partly hidden edges failed, got {glass} and {wall}")
    for name in ("angle", "flat", "flatagain", "cube", "flatfirst", "flatdrag"):
        ink = colors(shot(job, name))
        require(ink.labels > 50 and ink.gold > 550, f"{name} is missing, got {ink}")
    flat = colors(shot(job, "flat"))
    again = colors(shot(job, "flatagain"))
    plane = colors(shot(job, "plane"))
    require(plane.gold > flat.gold * 1.2 and abs(again.gold - flat.gold) < 60,
            f"Extra selection or its undo failed, got {flat}, {plane}, {again}")
    two = shot(job, "two")
    # Downward view at 39 degrees tests the world-space text anchor.
    for region, center in (((619, 403, 654, 462), 436), ((746, 330, 779, 377), 356),
                           ((749, 482, 782, 532), 512)):
        left, top, right, bottom = region
        rows = [y for y in range(top, bottom) if colors(two, (left, y, right, y + 1)).labels]
        require(colors(two, region).labels > 135, f"Missing close label near {region}")
        mid = (rows[0] + rows[-1]) / 2
        require(abs(mid - center) <= 2, f"Label near {region} shifted to row {mid}")
    far = colors(shot(job, "far"))
    distant = colors(shot(job, "distant"))
    require(far.gold > distant.gold > 250, f"Missing distant lines, got {far} and {distant}")


def check_variant(job: Path) -> None:
    near, far, beyond, clear = [colors(shot(job, n)) for n in ("custom", "customfar", "customdistant", "gone")]
    require(near.gold == near.labels == 0 and near.cyan > 4500, f"Line color or width failed, got {near}")
    require(min(near.red, near.green, near.blue) > 105, f"Large XYZRGB labels missing, got {near}")
    require(min(far.red, far.green, far.blue) > 8 and far.cyan > 1400, f"Far box missing, got {far}")
    require(beyond.cyan > 880, f"Far width did not switch, got {beyond}")
    require(max(clear) == 0, f"Putting the tape away failed, got {clear}")


def check_dimensions(job: Path) -> None:
    # Reject loading screens even where the expected outcome is no wireframe.
    for name in ("start", "hidden", "back", "nether", "restored", "undo", "kept"):
        check_icon(shot(job, name), 464, 682, name)
    for name in ("hidden", "undo"):
        ink = colors(shot(job, name))
        require(ink.labels == ink.gold == 0, f"{name} leaked a box into another dimension, got {ink}")
    ink = colors(shot(job, "start"))
    require(ink.labels > 350 and ink.gold > 600, f"Missing starting cube, got {ink}")
    for name in ("back", "nether", "restored", "kept"):
        check_box(shot(job, name), name)


def check_client_log(path: Path) -> None:
    """Accept an offline login or an unavailable Vulkan backend only with a working game."""
    log = path.read_text(errors="replace")
    require("Measurements ready" in log, f"Mod absent in {path}")
    for forbidden in ("TRAP_", "SVC_ERR_", "QUARANTINE", "CMD_EXEC_FAIL"):
        require(forbidden not in log, f"{forbidden} in {path}")
    for line in log.splitlines():
        if "/ERROR]" not in line:
            continue
        if "Failed to fetch user properties" in line or "Failed to fetch Realms feature flags" in line:
            continue
        if "Failed to create backend Vulkan" in line and "Using graphics backend OpenGL" in log:
            continue
        raise AssertionError(f"Unexpected client error in {path.name}: {line}")


def check_multiplayer(job: Path) -> None:
    rounds = ("before", "west_only", "both", "after_rejoin")
    for name, visible in (("RuleWest", (False, True, True, False)), ("RuleEast", (False, False, True, True))):
        client = job / "clients" / name
        sessions = list(client.glob("console-session*.log"))
        require(len(sessions) == (2 if name == "RuleWest" else 1), f"Unexpected session count for {name}")
        for path in sessions:
            check_client_log(path)
        for stage, expected in zip(rounds, visible):
            image = shot(client, stage, (960, 540))
            all_marks = colors(image, (85, 65, 860, 385))
            local = colors(image, (335, 115, 625, 412))
            if expected:
                require(local.labels > 165 and local.gold > 620, f"{name} lost its own box in {stage}")
                require(all_marks.labels <= local.labels + 4 and all_marks.gold <= local.gold + 6,
                        f"{name} saw a second player's box in {stage}")
            else:
                require(all_marks.labels == all_marks.gold == 0, f"{name} saw a stale or foreign box in {stage}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    checks = {
        "default": check_default,
        "variant": check_variant,
        "dimensions": check_dimensions,
        "multiplayer": check_multiplayer,
    }
    parser.add_argument("suite", choices=checks)
    parser.add_argument("jobs", type=Path, nargs="+", help="Job directory containing result.json and screenshots")
    args = parser.parse_args()
    for job in args.jobs:
        reports = ["result.json"]
        if args.suite != "multiplayer":
            reports.append("report.json")
        for filename in reports:
            require(json.loads((job / filename).read_text())["ok"], f"{job} failed {filename}")
        if args.suite != "multiplayer":
            check_client_log(job / "latest.log")
        checks[args.suite](job)
        print(f"{args.suite} image checks passed for {job.name}")


if __name__ == "__main__":
    main()
