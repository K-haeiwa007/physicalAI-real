# Changelog

## v2 - Selected research programs included (2026-10-29)

- Added local versions of 6 essential SO-101 research workflows: leader teleop final pose, follower pose, leader delta primitive, interpolated pose move, OpenCV camera scan, concurrent multi-camera diagnosis.
- Added common SO-101 calibration-key/JSON preset helpers without importing `lerobot.research.*`.
- Extended `so101.sh` with `save-follower-pose`, `save-delta`, `play-pose`, and `diagnose-cameras`.
- Added explicit hardware opt-in and guards for preset names, missing joints, motion distance and default non-executing commands.
- Documented original-source mapping, licenses and handling of research-specific code not included.
- Added pure-logic, CLI, and mocked-hardware tests.

## v1 - Initial operation guide

- Documented environment, USB, calibration, teleoperation, record/replay and camera issues.
- Added initial safe preview shell wrapper.
