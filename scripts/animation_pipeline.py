#!/usr/bin/env python3
"""Validate MotionSpec files and compose stable GIF meme artifacts."""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Any

try:
    from PIL import Image
except ImportError as exc:  # pragma: no cover - environment-specific failure
    raise SystemExit(
        "Pillow is required. Install it with: python -m pip install pillow"
    ) from exc


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def frame_path(directory: Path, index: int) -> Path:
    return directory / f"frame-{index:03d}.png"


def load_frames(directory: Path, count: int) -> list[Image.Image]:
    frames: list[Image.Image] = []
    missing: list[str] = []
    for index in range(1, count + 1):
        path = frame_path(directory, index)
        if not path.exists():
            missing.append(path.name)
            continue
        frames.append(Image.open(path).convert("RGBA"))
    if missing:
        raise ValueError(f"Missing frame files: {', '.join(missing)}")
    sizes = {frame.size for frame in frames}
    if len(sizes) != 1:
        raise ValueError(f"All frames must have one size; got {sorted(sizes)}")
    return frames


def clamp(value: int, low: int, high: int) -> int:
    return max(low, min(value, high))


def fit_effect(
    effect: Image.Image,
    canvas_size: tuple[int, int],
    origin: tuple[int, int],
    margin: int,
) -> tuple[Image.Image, dict[str, Any]]:
    effect = effect.convert("RGBA")
    bbox = effect.getbbox()
    canvas_w, canvas_h = canvas_size
    output = Image.new("RGBA", canvas_size, (0, 0, 0, 0))
    if bbox is None:
        return output, {"empty": True}

    crop = effect.crop(bbox)
    logical_left = origin[0] + bbox[0]
    logical_top = origin[1] + bbox[1]
    safe_w = canvas_w - 2 * margin
    safe_h = canvas_h - 2 * margin
    if safe_w <= 0 or safe_h <= 0:
        raise ValueError("Effect margin leaves no usable canvas area")

    scale = min(1.0, safe_w / crop.width, safe_h / crop.height)
    if scale < 1.0:
        crop = crop.resize(
            (max(1, round(crop.width * scale)), max(1, round(crop.height * scale))),
            Image.Resampling.LANCZOS,
        )

    desired_center_x = logical_left + (bbox[2] - bbox[0]) / 2
    desired_center_y = logical_top + (bbox[3] - bbox[1]) / 2
    target_left = round(desired_center_x - crop.width / 2)
    target_top = round(desired_center_y - crop.height / 2)
    target_left = clamp(target_left, margin, canvas_w - margin - crop.width)
    target_top = clamp(target_top, margin, canvas_h - margin - crop.height)
    output.alpha_composite(crop, (target_left, target_top))

    fitted_bbox = output.getbbox()
    report = {
        "empty": False,
        "source_bbox": list(bbox),
        "logical_origin": list(origin),
        "logical_bbox": [
            logical_left,
            logical_top,
            origin[0] + bbox[2],
            origin[1] + bbox[3],
        ],
        "scale": round(scale, 6),
        "fitted_bbox": list(fitted_bbox) if fitted_bbox else None,
        "translation": [target_left - logical_left, target_top - logical_top],
    }
    return output, report


def values_for_constraint(
    spec: dict[str, Any], constraint: dict[str, Any]
) -> list[float]:
    start, end = constraint["frames"]
    frames_by_index = {frame["index"]: frame for frame in spec["frames"]}
    values: list[float] = []
    for index in range(start, end + 1):
        frame = frames_by_index.get(index)
        if frame is None:
            raise ValueError(f"Constraint references missing frame {index}")
        channels = frame.get("channels", {})
        channel = constraint["channel"]
        if channel not in channels:
            raise ValueError(f"Frame {index} is missing channel {channel!r}")
        values.append(float(channels[channel]))
    return values


def check_constraint(spec: dict[str, Any], constraint: dict[str, Any]) -> str | None:
    kind = constraint["type"]
    values = values_for_constraint(spec, constraint)
    tolerance = float(constraint.get("tolerance", 0.0))

    if kind == "hold" and max(values) - min(values) > tolerance:
        return f"hold failed for {constraint['channel']}: {values}"
    if kind == "monotonic_nondecreasing" and any(
        current > following + tolerance
        for current, following in zip(values, values[1:])
    ):
        return f"monotonic_nondecreasing failed for {constraint['channel']}: {values}"
    if kind == "monotonic_nonincreasing" and any(
        current + tolerance < following
        for current, following in zip(values, values[1:])
    ):
        return f"monotonic_nonincreasing failed for {constraint['channel']}: {values}"
    if kind == "return_to_start" and abs(values[0] - values[-1]) > tolerance:
        return f"return_to_start failed for {constraint['channel']}: {values[0]} vs {values[-1]}"
    if kind == "bounded":
        lower = float(constraint["min"])
        upper = float(constraint["max"])
        if any(
            value < lower - tolerance or value > upper + tolerance for value in values
        ):
            return f"bounded failed for {constraint['channel']}: {values} not in [{lower}, {upper}]"
    if kind == "single_peak":
        peak = max(range(len(values)), key=values.__getitem__)
        rising = all(
            a <= b + tolerance for a, b in zip(values[: peak + 1], values[1 : peak + 1])
        )
        falling = all(
            a + tolerance >= b for a, b in zip(values[peak:], values[peak + 1 :])
        )
        if not (rising and falling):
            return f"single_peak failed for {constraint['channel']}: {values}"
    if kind not in {
        "hold",
        "monotonic_nondecreasing",
        "monotonic_nonincreasing",
        "return_to_start",
        "bounded",
        "single_peak",
    }:
        return f"Unsupported constraint type: {kind}"
    return None


def validate_spec(spec: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    count = int(spec.get("frame_count", 0))
    frames = spec.get("frames", [])
    indices = [frame.get("index") for frame in frames]
    if count <= 0:
        errors.append("frame_count must be positive")
    if indices != list(range(1, count + 1)):
        errors.append(f"Frame indices must be contiguous 1..{count}; got {indices}")

    events = {event["name"]: int(event["frame"]) for event in spec.get("events", [])}
    phases: dict[str, list[int]] = {}
    for frame in frames:
        phases.setdefault(frame.get("phase", ""), []).append(int(frame["index"]))
    for relation in spec.get("relations", []):
        if relation.get("type") != "event_before_phase":
            errors.append(f"Unsupported relation type: {relation.get('type')}")
            continue
        event = relation.get("event")
        phase = relation.get("phase")
        if event not in events or phase not in phases:
            errors.append(f"Invalid event_before_phase relation: {relation}")
        elif events[event] >= min(phases[phase]):
            errors.append(f"Event {event!r} must precede phase {phase!r}")

    for constraint in spec.get("constraints", []):
        try:
            error = check_constraint(spec, constraint)
        except (KeyError, TypeError, ValueError) as exc:
            errors.append(str(exc))
        else:
            if error:
                errors.append(error)
    return errors


def load_origins(path: Path | None) -> dict[str, tuple[int, int]]:
    if path is None:
        return {}
    data = load_json(path)
    return {key: (int(value[0]), int(value[1])) for key, value in data.items()}


def split_sheet(args: argparse.Namespace) -> int:
    sheet = Image.open(args.sheet).convert("RGBA")
    if args.columns * args.rows < args.frame_count:
        raise ValueError(
            f"Grid {args.columns}x{args.rows} cannot hold {args.frame_count} frames"
        )
    if sheet.width % args.columns or sheet.height % args.rows:
        raise ValueError(
            f"Sheet size {sheet.size} is not divisible by grid {args.columns}x{args.rows}"
        )
    cell_w = sheet.width // args.columns
    cell_h = sheet.height // args.rows
    args.out_dir.mkdir(parents=True, exist_ok=True)
    for index in range(args.frame_count):
        column = index % args.columns
        row = index // args.columns
        frame = sheet.crop(
            (
                column * cell_w,
                row * cell_h,
                (column + 1) * cell_w,
                (row + 1) * cell_h,
            )
        )
        frame.save(frame_path(args.out_dir, index + 1))
    print(f"Split {args.frame_count} frames at {cell_w}x{cell_h} into {args.out_dir}")
    return 0


def compose(args: argparse.Namespace) -> int:
    spec = load_json(args.motion_spec)
    errors = validate_spec(spec)
    if errors:
        raise ValueError("Invalid MotionSpec: " + "; ".join(errors))

    count = int(spec["frame_count"])
    frames = load_frames(args.frames_dir, count)
    cell_size = frames[0].size
    margin = int(spec.get("grid", {}).get("effect_safe_margin", 12))
    origins = load_origins(args.effect_origins)
    reports: dict[str, Any] = {}
    composed: list[Image.Image] = []

    for index, subject in enumerate(frames, start=1):
        frame = subject.copy()
        name = f"frame-{index:03d}.png"
        if args.effects_dir is not None:
            effect_path = args.effects_dir / name
            if effect_path.exists():
                origin = origins.get(name, origins.get(str(index), (0, 0)))
                effect = Image.open(effect_path).convert("RGBA")
                fitted, report = fit_effect(effect, cell_size, origin, margin)
                frame.alpha_composite(fitted)
                reports[name] = report
        composed.append(frame)

    if args.out_frames_dir is not None:
        args.out_frames_dir.mkdir(parents=True, exist_ok=True)
        for index, frame in enumerate(composed, start=1):
            frame.save(frame_path(args.out_frames_dir, index))

    grid = spec.get("grid", {})
    columns = int(grid.get("columns") or math.ceil(math.sqrt(count)))
    rows = int(grid.get("rows") or math.ceil(count / columns))
    if columns * rows < count:
        raise ValueError(f"Grid {columns}x{rows} cannot hold {count} frames")
    sheet = Image.new(
        "RGBA", (columns * cell_size[0], rows * cell_size[1]), (0, 0, 0, 0)
    )
    for index, frame in enumerate(composed):
        x = (index % columns) * cell_size[0]
        y = (index // columns) * cell_size[1]
        sheet.alpha_composite(frame, (x, y))
    args.out_sheet.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(args.out_sheet)

    durations = [int(frame.get("duration_ms", 100)) for frame in spec["frames"]]
    args.out_gif.parent.mkdir(parents=True, exist_ok=True)
    composed[0].save(
        args.out_gif,
        save_all=True,
        append_images=composed[1:],
        duration=durations,
        loop=0 if spec.get("loop", True) else 1,
        disposal=2,
        optimize=False,
    )
    if args.report is not None:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        with args.report.open("w", encoding="utf-8") as handle:
            json.dump(
                {"effects": reports, "sheet_size": list(sheet.size)}, handle, indent=2
            )
            handle.write("\n")
    return 0


def compare_locked_region(
    frames: list[Image.Image],
    reference: Image.Image,
    mask: Image.Image,
    pixel_tolerance: int,
    max_changed: int,
) -> list[str]:
    reference = reference.convert("RGBA")
    mask = mask.convert("L")
    if reference.size != frames[0].size or mask.size != frames[0].size:
        return ["Locked reference and mask must match the frame size"]
    reference_pixels = reference.load()
    mask_pixels = mask.load()
    errors: list[str] = []
    for index, frame in enumerate(frames, start=1):
        frame_pixels = frame.load()
        changed = 0
        for y in range(frame.height):
            for x in range(frame.width):
                if mask_pixels[x, y] == 0:
                    continue
                if (
                    max(
                        abs(a - b)
                        for a, b in zip(frame_pixels[x, y], reference_pixels[x, y])
                    )
                    > pixel_tolerance
                ):
                    changed += 1
        if changed > max_changed:
            errors.append(
                f"Frame {index} changed {changed} locked pixels (limit {max_changed})"
            )
    return errors


def validate(args: argparse.Namespace) -> int:
    spec = load_json(args.motion_spec)
    errors = validate_spec(spec)
    count = int(spec.get("frame_count", 0))
    try:
        frames = load_frames(args.frames_dir, count)
    except ValueError as exc:
        errors.append(str(exc))
        frames = []

    if frames and args.locked_reference and args.locked_mask:
        errors.extend(
            compare_locked_region(
                frames,
                Image.open(args.locked_reference),
                Image.open(args.locked_mask),
                args.locked_pixel_tolerance,
                args.max_locked_changed_pixels,
            )
        )

    if frames and args.effects_dir:
        margin = int(spec.get("grid", {}).get("effect_safe_margin", 12))
        origins = load_origins(args.effect_origins)
        for index in range(1, count + 1):
            name = f"frame-{index:03d}.png"
            effect_path = args.effects_dir / name
            if not effect_path.exists():
                continue
            fitted, report = fit_effect(
                Image.open(effect_path),
                frames[0].size,
                origins.get(name, origins.get(str(index), (0, 0))),
                margin,
            )
            bbox = fitted.getbbox()
            if bbox and (
                bbox[0] < margin
                or bbox[1] < margin
                or bbox[2] > frames[0].width - margin
                or bbox[3] > frames[0].height - margin
            ):
                errors.append(
                    f"Effect {name} violates safe margin after fitting: {report}"
                )

    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1
    print(f"Validated {count} frames and MotionSpec successfully")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    split_parser = subparsers.add_parser(
        "split", help="Split a regular work sheet into ordered RGBA frames"
    )
    split_parser.add_argument("--sheet", type=Path, required=True)
    split_parser.add_argument("--frame-count", type=int, required=True)
    split_parser.add_argument("--columns", type=int, required=True)
    split_parser.add_argument("--rows", type=int, required=True)
    split_parser.add_argument("--out-dir", type=Path, required=True)
    split_parser.set_defaults(func=split_sheet)

    compose_parser = subparsers.add_parser(
        "compose", help="Fit effects and create frames, sheet, and GIF"
    )
    compose_parser.add_argument("--motion-spec", type=Path, required=True)
    compose_parser.add_argument("--frames-dir", type=Path, required=True)
    compose_parser.add_argument("--effects-dir", type=Path)
    compose_parser.add_argument("--effect-origins", type=Path)
    compose_parser.add_argument("--out-frames-dir", type=Path)
    compose_parser.add_argument("--out-sheet", type=Path, required=True)
    compose_parser.add_argument("--out-gif", type=Path, required=True)
    compose_parser.add_argument("--report", type=Path)
    compose_parser.set_defaults(func=compose)

    validate_parser = subparsers.add_parser(
        "validate", help="Validate MotionSpec, frames, effects, and locked pixels"
    )
    validate_parser.add_argument("--motion-spec", type=Path, required=True)
    validate_parser.add_argument("--frames-dir", type=Path, required=True)
    validate_parser.add_argument("--effects-dir", type=Path)
    validate_parser.add_argument("--effect-origins", type=Path)
    validate_parser.add_argument("--locked-reference", type=Path)
    validate_parser.add_argument("--locked-mask", type=Path)
    validate_parser.add_argument("--locked-pixel-tolerance", type=int, default=0)
    validate_parser.add_argument("--max-locked-changed-pixels", type=int, default=0)
    validate_parser.set_defaults(func=validate)
    return parser


def main() -> int:
    args = build_parser().parse_args()
    try:
        return args.func(args)
    except (OSError, ValueError, json.JSONDecodeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
