#!/usr/bin/env python3
"""Save Leader start/end joint deltas as a primitive (does not move Follower)."""

from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

from _so101_common import (
    connect_without_calibration, joints_for_mode, new_leader, now_iso,
    required_positions, require_live_opt_in, safe_disconnect, save_preset, validate_name,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--primitive-name", required=True)
    parser.add_argument("--leader-port", required=True)
    parser.add_argument("--leader-id", default="so101_leader")
    parser.add_argument("--record-seconds", type=float, default=3)
    parser.add_argument("--sample-hz", type=float, default=10)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--arm-only", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--i-understand-this-will-move-robot", action="store_true")
    args = parser.parse_args(argv)
    validate_name(args.primitive_name)
    if not math.isfinite(args.record_seconds) or not math.isfinite(args.sample_hz) or args.record_seconds <= 0 or not 0 < args.sample_hz <= 50:
        raise ValueError("Require positive record-seconds and sample-hz in (0, 50].")
    print(f"Read Leader {args.leader_port} for {args.record_seconds}s and save delta '{args.primitive_name}'")
    if not require_live_opt_in(args.execute, args.i_understand_this_will_move_robot):
        return 0
    if args.output.exists() and not args.overwrite:
        from _so101_common import load_catalog
        if args.primitive_name in load_catalog(args.output).get("presets", {}):
            raise FileExistsError("Preset name already exists; choose another name or --overwrite.")
    leader = None
    try:
        leader = new_leader(args.leader_port, args.leader_id)
        connect_without_calibration(leader)
        start = required_positions(leader.get_action(), arm_only=args.arm_only)
        deadline = time.monotonic() + args.record_seconds
        samples = 1
        end = start
        while time.monotonic() < deadline:
            time.sleep(min(1 / args.sample_hz, max(0, deadline - time.monotonic())))
            end = required_positions(leader.get_action(), arm_only=args.arm_only)
            samples += 1
    finally:
        safe_disconnect(leader)
    deltas = [{"motor": key, "delta": round(end[key] - start[key], 6)}
              for key in joints_for_mode(args.arm_only)]
    entry = {
        "enabled": True, "source": "leader_recorded", "execution_mode": "relative_delta",
        "record_mode": "start_end_delta", "start_state": start, "end_state": end,
        "target_state": end, "deltas": deltas, "sample_count": samples,
        "record_seconds": args.record_seconds, "sample_hz": args.sample_hz,
        "joint_names": list(joints_for_mode(args.arm_only)), "arm_only": args.arm_only,
        "recorded_at": now_iso(),
        "human_note": "Leader start/end delta only: not a replayable time-series or absolute pose.",
    }
    save_preset(args.output, args.primitive_name, entry, overwrite=args.overwrite)
    print(json.dumps({"saved_to": str(args.output), "preset": args.primitive_name,
                      "deltas": deltas}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
