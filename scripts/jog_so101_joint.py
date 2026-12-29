#!/usr/bin/env python3
"""Move one SO101 joint by a small relative increment (preview by default)."""
from __future__ import annotations

import argparse
import json
import math
import time

from _so101_common import (
    connect_without_calibration, new_follower, require_live_opt_in,
    required_positions, safe_disconnect, to_action,
)

JOINTS = ("shoulder_pan", "shoulder_lift", "elbow_flex", "wrist_flex", "wrist_roll", "gripper")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--follower-port", required=True)
    parser.add_argument("--follower-id", default="so101_follower")
    parser.add_argument("--joint", choices=JOINTS, required=True)
    parser.add_argument("--delta", type=float, required=True,
                        help="relative increment; arm joints in degrees, gripper in 0..100 units")
    parser.add_argument("--hz", type=float, default=10.0)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--i-understand-this-will-move-robot", action="store_true")
    args = parser.parse_args(argv)
    if not math.isfinite(args.delta) or not 0 < abs(args.delta) <= 3:
        parser.error("--delta must be between -3 and 3 (nonzero)")
    if not math.isfinite(args.hz) or not 0 < args.hz <= 10:
        parser.error("--hz must be in (0,10]")

    print(json.dumps({
        "joint": args.joint, "relative_delta": args.delta,
        "units": "gripper units" if args.joint == "gripper" else "degrees",
        "max_single_step": 3,
    }, ensure_ascii=False, indent=2))
    if not require_live_opt_in(args.execute, args.i_understand_this_will_move_robot):
        return 0

    follower = None
    try:
        follower = new_follower(args.follower_port, args.follower_id)
        connect_without_calibration(follower)
        start = required_positions(follower.get_observation())
        target = dict(start)
        target[args.joint] += args.delta
        if args.joint == "gripper" and not 0 <= target[args.joint] <= 100:
            raise ValueError("The requested gripper target would leave the 0..100 range.")
        print("Current:", json.dumps(start, ensure_ascii=False))
        print("Target:", json.dumps(target, ensure_ascii=False))
        steps = max(1, math.ceil(abs(args.delta)))
        for i in range(1, steps + 1):
            alpha = i / steps
            command = dict(start)
            command[args.joint] = start[args.joint] + args.delta * alpha
            follower.send_action(to_action(command))
            time.sleep(1 / args.hz)
        observed = required_positions(follower.get_observation())
        print("Observed:", json.dumps(observed, ensure_ascii=False))
        print("Inspect the physical pose before issuing another increment.")
    finally:
        safe_disconnect(follower)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
