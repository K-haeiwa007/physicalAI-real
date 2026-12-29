# Pen placement trial (experimental, untested on hardware)

## Reference and adaptation

This experiment references [JS-RML/dexterous_ungrasping](https://github.com/JS-RML/dexterous_ungrasping), specifically script/tilt.py and script/motion_primitives.py. The repository is MIT licensed; its LICENSE.md copyright is HKUST-RML (2019).

The research tilt primitive rotates the tool around a specified point and axis, interpolates orientation with quaternion SLERP, and asks MoveIt to compute a Cartesian path. Its implementation is tied to ROS/MoveIt and a UR10 manipulator. It cannot be executed as-is on SO101 with the current LeRobot template.

The SO101 adaptation in scripts/pen_placement_plan.py does not copy that geometry. It reuses the experiment structure—separate grasp, reorientation, contact, and retreat stages—but represents each arm target as an absolute pose preset recorded on the actual SO101. The stages are joined with slow joint interpolation, per-stage displacement limits, tracking checks, and operator confirmations. This is a conservative first hardware-trial scaffold, not a Cartesian trajectory planner.

## Configure and use

Existing pen-wait behavior is unchanged unless an explicit plan file is passed. Use the shell wrapper:

```bash
bash scripts/so101.sh pen-wait --name pen_wait
bash scripts/so101.sh pen-wait --name pen_wait --placement-plan configs/pen_placement_plan.json --execute
```

The preview must be read before any live run. Do not use a plan until the named poses and the gripper positions have been recorded and inspected on the same physical robot.

Create an operator-specific JSON plan outside the Git repository, with these fields:
- upright: saved preset name for the pen-upright arm pose
- contact: saved preset name for the pen touching the table
- retreat: saved preset name for the arm after releasing the pen
- grasp_position: measured SO101 gripper target in the range 0..100

No joint values or gripper targets are guessed in this example. A matching schema example is in configs/pen_placement_plan.example.json. Save poses with the existing pose tools and verify each by previewing/trying it separately at low speed. The wait pose is selected with --name; the placement plan supplies the other three poses.

After pen presence is detected, the program asks the operator to confirm that hands are clear before closing the gripper, then asks for confirmation before moving through each stage. Before opening at the contact pose, it asks the operator to confirm that the pen is supported. These prompts are checks by the operator, not automatic sensing or safety interlocks. Detection can be triggered by a hand, shadow, illumination change, or camera movement.

## Limits and next research steps

This trial runner does not guarantee collision avoidance, verticality, contact force, or a straight Cartesian path. The gripper opening/closing targets must be verified for the actual arm. A blocked gripper or an unreachable target should cause a stop for inspection; it is not proof that the pen is held safely. The SO101 disconnect configuration may disable torque, so support the arm and keep a power cutoff accessible.

The next research improvement is to estimate/measure the pen orientation and center-of-mass location, then compare a pivot-preserving tilt path with the manually recorded pose sequence. The current program does not estimate center of mass and does not implement the original MoveIt Cartesian tilt algorithm.

This is unvalidated code. Before using the robot, inspect the CLI preview and review the sequence with the lab supervisor. No physical validation has been completed.
