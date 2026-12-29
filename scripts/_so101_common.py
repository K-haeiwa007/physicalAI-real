"""Small, self-contained SO-101 helpers adapted from the research workflows.

LeRobot hardware imports are intentionally lazy: importing this module or running
non-executing CLI previews does NOT open any USB device or energize a motor.
"""

from __future__ import annotations

import json
import math
import os
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

JOINT_NAMES = (
    "shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "gripper"
)
ARM_JOINT_NAMES = JOINT_NAMES[:-1]
NAME_PATTERN = re.compile(r"^[a-zA-Z][a-zA-Z0-9_-]{0,63}$")


def validate_name(name: str) -> str:
    if not NAME_PATTERN.fullmatch(name):
        raise ValueError("Name must start with a letter and use only letters, digits, '-' or '_'.")
    return name


def joints_for_mode(arm_only: bool = False) -> tuple[str, ...]:
    return ARM_JOINT_NAMES if arm_only else JOINT_NAMES


def normalize_positions(values: dict[str, Any], arm_only: bool = False) -> dict[str, float]:
    """Normalize LeRobot '<joint>.pos' or preset '<joint>' keys, ignoring cameras."""
    if not isinstance(values, dict):
        raise ValueError("Motor state must be a JSON object / dict")
    result = {}
    for joint in joints_for_mode(arm_only):
        key = f"{joint}.pos" if f"{joint}.pos" in values else joint
        if key in values:
            try:
                val = float(values[key])
            except (TypeError, ValueError) as exc:
                raise ValueError(f"Invalid numeric position for {joint}") from exc
            if not math.isfinite(val):
                raise ValueError(f"Non-finite position for {joint}")
            result[joint] = val
    return result


def required_positions(values: dict[str, Any], arm_only: bool = False) -> dict[str, float]:
    pos = normalize_positions(values, arm_only=arm_only)
    missing = sorted(set(joints_for_mode(arm_only)) - pos.keys())
    if missing:
        raise ValueError(f"Joint observation is incomplete (missing: {', '.join(missing)}). "
                         "Check calibration, USB, motor 6; or explicitly use --arm-only.")
    return pos


def to_action(positions: dict[str, float]) -> dict[str, float]:
    return {f"{joint}.pos": float(value) for joint, value in positions.items()}


def bounded_positions(current: dict[str, float], goal: dict[str, float], max_step: float = 3.0) -> dict[str, float]:
    """Limit each commanded joint increment, including gripper units."""
    if max_step <= 0 or current.keys() != goal.keys():
        raise ValueError("Invalid input for bounded joint motion")
    return {key: current[key] + max(-max_step, min(max_step, goal[key] - current[key]))
            for key in current}


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_leader(port: str, robot_id: str):
    # Exact API in research LeRobot checkout (0.5.2); not a research module import.
    from lerobot.teleoperators.so_leader import SO101Leader, SO101LeaderConfig
    return SO101Leader(SO101LeaderConfig(id=robot_id, port=port, use_degrees=True))


def new_follower(port: str, robot_id: str, *, skip_motor_check: bool = False, arm_only: bool = False):
    """Build a Follower config across LeRobot versions with different config fields."""
    import inspect

    from lerobot.robots.so_follower import SO101Follower, SO101FollowerConfig

    requested = {
        "id": robot_id,
        "port": port,
        "cameras": {},
        "use_degrees": True,
        "skip_motor_check": skip_motor_check,
        "disable_torque_on_disconnect": True,
        # Avoid absent-gripper read in arm-only mode when the installed version supports this guard.
        "max_relative_target": None if arm_only else 3.0,
    }
    parameters = inspect.signature(SO101FollowerConfig).parameters
    accepts_extra = any(parameter.kind is inspect.Parameter.VAR_KEYWORD for parameter in parameters.values())
    kwargs = {key: value for key, value in requested.items() if key in parameters or accepts_extra}
    if skip_motor_check and "skip_motor_check" not in kwargs:
        raise TypeError(
            "This LeRobot version does not support --skip-motor-check in SO101FollowerConfig. "
            "Leave SKIP_MOTOR_CHECK=false and use the default motor check."
        )
    return SO101Follower(SO101FollowerConfig(**kwargs))


def connect_without_calibration(device: Any) -> None:
    # Auto-calibration can disable torque and ask for a new motor range. Do not do that
    # implicitly as part of a beginner operation.
    device.connect(calibrate=False)


def safe_disconnect(device: Any) -> None:
    if device is not None:
        try:
            if getattr(device, "is_connected", False):
                device.disconnect()
        except Exception as exc:
            print(f"WARNING: disconnect failed: {exc}")


def require_live_opt_in(execute: bool, acknowledgement: bool) -> bool:
    if not execute:
        print("Preview only: no USB device will be opened; no robot command will be sent.")
        print("Specify --execute AND --i-understand-this-will-move-robot after physical safety check.")
        return False
    if not acknowledgement:
        raise ValueError("Hardware access requires --i-understand-this-will-move-robot as well as --execute.")
    return True


def _atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as output:
            json.dump(payload, output, ensure_ascii=False, indent=2, allow_nan=False)
            output.write("\n")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def load_catalog(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"version": "so101-lab-template-v1", "units": "degrees (gripper: 0..100)",
                "description": "Saved Leader/Follower SO-101 pose and delta presets", "presets": {}, "primitives": {}}
    obj = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(obj, dict) or not isinstance(obj.get("presets", {}), dict):
        raise ValueError(f"Not a supported SO-101 preset catalog: {path}")
    return obj


def save_preset(path: Path, name: str, entry: dict[str, Any], *, overwrite: bool = False) -> None:
    validate_name(name)
    if not isinstance(entry, dict):
        raise ValueError("Preset entry must be an object")
    catalog = load_catalog(path)
    presets = dict(catalog.get("presets", {}))
    if name in presets and not overwrite:
        raise FileExistsError(f"Preset '{name}' already exists in {path}. Use another name or --overwrite.")
    presets[name] = entry
    catalog["presets"] = presets
    # Match the keys historically used by the SO-101 research primitive catalog.
    catalog["primitives"] = dict(presets)
    _atomic_json(path, catalog)


def load_pose(path: Path, name: str | None, arm_only: bool = False) -> tuple[dict[str, float], dict[str, Any]]:
    obj = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(obj, dict):
        raise ValueError("Pose file must contain a JSON object")
    entry = obj
    if "presets" in obj:
        if not name:
            raise ValueError("--name is required when reading a preset catalog")
        try:
            entry = obj["presets"][name]
        except (KeyError, TypeError) as exc:
            raise ValueError(f"Preset not found: {name}") from exc
        if entry.get("execution_mode") != "absolute_pose":
            raise ValueError("This preset is not an absolute pose. Delta primitives cannot be played as poses.")
        entry = dict(entry)
        values = entry.get("target_state", {})
    else:
        # Original move_so101_to_saved_pose.py accepted a plain mapping of
        # 'shoulder_pan.pos' -> value, with no containing catalog.
        values = obj.get("target_state", obj)
    return required_positions(values, arm_only=arm_only), entry
