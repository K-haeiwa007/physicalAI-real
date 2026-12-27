# Pen placement trial (experimental, untested on hardware)

Existing pen-wait behavior is unchanged. Optional placement is implemented in
scripts/pen_placement_plan.py and exposed by the Python wait-for-pen command
via --placement-plan. The shell wrapper does not yet expose this option.

Use the existing pose-saving tools to record absolute arm poses on the same
robot: pen_wait, pen_upright, pen_contact, pen_retreat. Verify each path without
a pen first. The JSON plan must contain upright, contact, retreat (preset names)
and grasp_position (verified numeric gripper target in 0..100). No guessed
angles or gripper targets are provided. The default max arm delta is 12 degrees
per stage; do not increase it blindly.

The operator must confirm hands clear, secure grasp, clear paths, and support
before release. This is not an automatic safety interlock. The detector is
background difference, not semantic pen recognition. Joint interpolation does
not guarantee collision avoidance, verticality, contact force, or a straight
Cartesian path. A blocked gripper may fail the arrival check. On disconnect
torque may be disabled; arrange physical support and an accessible power cutoff.

Before live trials, run bash -n scripts/so101.sh, python3 -m py_compile
scripts/pen_setup_sequence.py scripts/pen_placement_plan.py, and the existing
unit tests. No hardware validation or new automated tests have been completed.
Inspect Python CLI help in the LeRobot environment for --placement-plan.
Record standing duration manually. Do not merge until reviewed and tested.
