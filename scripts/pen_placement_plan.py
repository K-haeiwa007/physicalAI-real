"""Experimental saved-pose placement stages inspired by prior tilt/regrasp work.

Reference: JS-RML/dexterous_ungrasping, script/tilt.py and
script/motion_primitives.py (MIT; see docs/13_pen_placement_trial.md).
Those files use ROS/MoveIt Cartesian planning for UR10, which is not directly
compatible with this SO101/LeRobot setup. This adaptation uses measured joint
pose presets with operator confirmations; it does not copy their tilt geometry.
"""
import json
import math
import time
from _so101_common import load_pose, required_positions, to_action

def load_plan(path, pose_path, robot_id):
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError("Plan must be a JSON object")
    plan = []
    for key in ("upright", "contact", "retreat"):
        pose, entry = load_pose(pose_path, data[key], arm_only=True)
        recorded_id = entry.get("recorded_robot_id")
        if recorded_id and recorded_id != robot_id:
            raise ValueError(f"{key}: recorded robot ID must match")
        plan.append((key, pose))
    close = float(data["grasp_position"])
    if not math.isfinite(close) or not 0 <= close <= 100:
        raise ValueError("Invalid grasp_position")
    return close, plan

def move(follower, target, max_delta, duration, hz, tolerance=1.0):
    current = required_positions(follower.get_observation())
    goal = dict(current)
    goal.update(target)
    delta = max(abs(goal[k]-current[k]) for k in goal)
    if delta > max_delta:
        raise ValueError(f"Stage delta {delta:.2f} exceeds {max_delta}")
    steps = max(1, math.ceil(duration*hz), math.ceil(delta))
    for i in range(1, steps+1):
        actual = required_positions(follower.get_observation())
        command = {k: current[k]+(goal[k]-current[k])*i/steps for k in goal}
        if any(abs(command[k]-actual[k]) > 3 for k in goal):
            raise RuntimeError("Tracking error: stop sequence")
        follower.send_action(to_action(command))
        time.sleep(1/hz)
    time.sleep(1)
    actual = required_positions(follower.get_observation())
    if any(abs(actual[k]-goal[k]) > tolerance for k in goal):
        raise RuntimeError("Target not reached; inspect before continuing")

def confirm(message):
    if input(message + " Type YES to continue: ").strip() != "YES":
        raise RuntimeError("Operator cancelled")

def run_plan(follower, plan, open_position, max_delta, duration, hz):
    close, poses = plan
    confirm("Verify pen placement, hands clear, and guarded work area")
    # A blocked gripper is not proof of a secure grasp. Use a verified target.
    move(follower, {"gripper": close}, 100, max(duration, 5), hz)
    confirm("Verify secure grasp and clear path")
    for name, pose in poses:
        if name == "retreat":
            confirm("Verify pen is supported and release is safe")
            move(follower, {"gripper": open_position}, 100, max(duration, 5), hz)
        confirm(f"Verify clear path for {name}")
        move(follower, pose, max_delta, duration, hz)
    print("Sequence complete. Observe and record standing duration manually.")
