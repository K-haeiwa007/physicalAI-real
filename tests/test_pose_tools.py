"""Pure-logic tests for locally selected SO-101 scripts (no LeRobot required)."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))

from _so101_common import (  # noqa: E402
    ARM_JOINT_NAMES, JOINT_NAMES, bounded_positions, load_pose, normalize_positions,
    required_positions, save_preset, to_action,
)
import record_so101_leader_teleop_pose as teleop_pose  # noqa: E402
import move_so101_to_saved_pose as move_pose  # noqa: E402
import scan_cameras as camera_scan  # noqa: E402
import diagnose_so101_opencv_multi_camera as multi_scan  # noqa: E402


class PresetTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.file = Path(self.tmp.name) / 'pose_catalog.json'
        self.target = {k: 1.5 for k in JOINT_NAMES}

    def test_required_positions_supports_lerobot_suffix(self):
        self.assertEqual(required_positions(to_action(self.target)), self.target)

    def test_arm_only_handles_missing_gripper(self):
        partial = to_action({k: 1.0 for k in ARM_JOINT_NAMES})
        self.assertEqual(len(required_positions(partial, arm_only=True)), 5)
        with self.assertRaises(ValueError):
            required_positions(partial)

    def test_non_finite_rejected(self):
        with self.assertRaises(ValueError):
            normalize_positions({'shoulder_pan.pos': float('nan')})

    def test_save_and_read_catalog(self):
        entry = {'execution_mode': 'absolute_pose', 'target_state': self.target,
                 'recorded_robot_id': 'so101_follower'}
        save_preset(self.file, 'front_view', entry)
        pos, restored = load_pose(self.file, 'front_view')
        self.assertEqual(pos, self.target)
        self.assertEqual(restored['recorded_robot_id'], 'so101_follower')
        data = json.loads(self.file.read_text())
        self.assertEqual(data['primitives'], data['presets'])

    def test_existing_name_refuses_overwrite(self):
        entry = {'execution_mode': 'absolute_pose', 'target_state': self.target}
        save_preset(self.file, 'front_view', entry)
        with self.assertRaises(FileExistsError):
            save_preset(self.file, 'front_view', entry)
        entry['target_state'] = {k: 2 for k in JOINT_NAMES}
        save_preset(self.file, 'front_view', entry, overwrite=True)
        self.assertEqual(load_pose(self.file, 'front_view')[0]['shoulder_pan'], 2)

    def test_delta_preset_cannot_be_played(self):
        save_preset(self.file, 'move_left', {'execution_mode': 'relative_delta',
                                            'target_state': self.target})
        with self.assertRaisesRegex(ValueError, 'not an absolute pose'):
            load_pose(self.file, 'move_left')

    def test_old_plain_pose_file_supported(self):
        self.file.write_text(json.dumps(to_action(self.target)))
        self.assertEqual(load_pose(self.file, None)[0], self.target)

    def test_bounded_action(self):
        current = {k: 0.0 for k in ARM_JOINT_NAMES}
        goal = {k: 30.0 for k in ARM_JOINT_NAMES}
        self.assertEqual(set(bounded_positions(current, goal).values()), {3.0})

    def test_motion_gate_and_interpolation(self):
        current = {k: 0.0 for k in JOINT_NAMES}
        target = {k: 8.0 for k in JOINT_NAMES}
        move_pose.validate_target(current, target, max_delta=12)
        with self.assertRaises(ValueError):
            move_pose.validate_target(current, target, max_delta=5)
        actions = list(move_pose.interpolated_actions(current, target, steps=4))
        self.assertEqual(actions[0]['elbow_flex'], 2.0)
        self.assertEqual(actions[-1], target)

    def test_python_cli_preview_does_not_access_hardware(self):
        with patch.object(teleop_pose, 'new_leader', side_effect=AssertionError('Hardware accessed')):
            result = teleop_pose.main([
                '--primitive-name', 'test_pose', '--leader-port', '/dev/no-leader',
                '--follower-port', '/dev/no-follower', '--output', str(self.file),
            ])
        self.assertEqual(result, 0)
        self.assertFalse(self.file.exists())

    def test_python_live_requires_separate_confirmation(self):
        with self.assertRaisesRegex(ValueError, 'requires'):
            teleop_pose.main([
                '--primitive-name', 'test_pose', '--leader-port', '/dev/no-leader',
                '--follower-port', '/dev/no-follower', '--output', str(self.file), '--execute',
            ])

    def test_mocked_leader_follower_flow_saves_actual_pose(self):
        class FakeLeader:
            is_connected = False
            def connect(self, calibrate=False): self.is_connected = True
            def disconnect(self): self.is_connected = False
            def get_action(self): return to_action({k: 2.0 for k in JOINT_NAMES})
        class FakeFollower:
            is_connected = False
            def __init__(self): self.state = {k: 0.0 for k in JOINT_NAMES}; self.actions = []
            def connect(self, calibrate=False): self.is_connected = True
            def disconnect(self): self.is_connected = False
            def get_observation(self): return to_action(self.state)
            def send_action(self, action):
                self.state = normalize_positions(action)
                self.actions.append(action)
        follower = FakeFollower()
        with patch.object(teleop_pose, 'new_leader', return_value=FakeLeader()), \
             patch.object(teleop_pose, 'new_follower', return_value=follower):
            result = teleop_pose.main([
                '--primitive-name', 'test_pose', '--leader-port', '/dev/fake0',
                '--follower-port', '/dev/fake1', '--record-seconds', '0.001',
                '--sample-hz', '50', '--output', str(self.file),
                '--execute', '--i-understand-this-will-move-robot',
            ])
        self.assertEqual(result, 0)
        self.assertGreaterEqual(len(follower.actions), 1)
        self.assertEqual(load_pose(self.file, 'test_pose')[0], {k: 2.0 for k in JOINT_NAMES})

    def test_pose_preflight_blocks_bad_start_even_when_mocked_live(self):
        entry = {'execution_mode': 'absolute_pose', 'target_state': {k: 80.0 for k in JOINT_NAMES}}
        save_preset(self.file, 'unsafe_pose', entry)
        class FakeFollower:
            is_connected = False
            def __init__(self): self.actions = []
            def connect(self, calibrate=False): self.is_connected = True
            def disconnect(self): self.is_connected = False
            def get_observation(self): return to_action({k: 0.0 for k in JOINT_NAMES})
            def send_action(self, action): self.actions.append(action)
        follower = FakeFollower()
        with patch.object(move_pose, 'new_follower', return_value=follower):
            with self.assertRaisesRegex(ValueError, 'Unsafe position jump'):
                move_pose.main([
                    '--pose-path', str(self.file), '--name', 'unsafe_pose',
                    '--follower-port', '/dev/fake1', '--max-delta', '10',
                    '--execute', '--i-understand-this-will-move-robot',
                ])
        self.assertEqual(follower.actions, [])

    def test_camera_previews_do_not_need_opencv(self):
        self.assertEqual(camera_scan.main(['--max-index', '2', '--out-dir', self.tmp.name]), 0)
        self.assertEqual(multi_scan.main(['--indexes', '0,1,2']), 0)
        with self.assertRaises(Exception):
            multi_scan.parse_indexes('0,0')


class AdditionalHardwareMocks(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.file = Path(self.tmp.name) / 'positions.json'

    def test_arm_only_teleop_never_sends_gripper_and_is_step_bounded(self):
        class Leader:
            is_connected = False
            def connect(self, calibrate=False): self.is_connected = True
            def disconnect(self): self.is_connected = False
            def get_action(self): return to_action({k: 50.0 for k in JOINT_NAMES})
        class Follower:
            is_connected = False
            def __init__(self): self.sent = []; self.state = {k: 0.0 for k in ARM_JOINT_NAMES}
            def connect(self, calibrate=False): self.is_connected = True
            def disconnect(self): self.is_connected = False
            def get_observation(self): return to_action(self.state)
            def send_action(self, action):
                self.sent.append(action)
                self.state.update(normalize_positions(action, arm_only=True))
        robot = Follower()
        with patch.object(teleop_pose, 'new_leader', return_value=Leader()), \
             patch.object(teleop_pose, 'new_follower', return_value=robot):
            teleop_pose.main([
                '--primitive-name', 'arm_only_pose', '--leader-port', '/dev/fake0',
                '--follower-port', '/dev/fake1', '--record-seconds', '0.001',
                '--sample-hz', '50', '--output', str(self.file), '--arm-only',
                '--execute', '--i-understand-this-will-move-robot',
            ])
        self.assertTrue(robot.sent)
        self.assertTrue(all('gripper.pos' not in command for command in robot.sent))
        self.assertTrue(all(0 <= v <= 3 for command in robot.sent for v in command.values()))
        target, entry = load_pose(self.file, 'arm_only_pose', arm_only=True)
        self.assertEqual(len(target), 5)
        self.assertTrue(entry['arm_only'])

    def test_mocked_pose_player_interpolates_not_single_large_jump(self):
        target = {k: 8.0 for k in JOINT_NAMES}
        save_preset(self.file, 'target', {'execution_mode': 'absolute_pose', 'target_state': target})
        class Follower:
            is_connected = False
            def __init__(self): self.actions = []; self.state = {k: 0.0 for k in JOINT_NAMES}
            def connect(self, calibrate=False): self.is_connected = True
            def disconnect(self): self.is_connected = False
            def get_observation(self): return to_action(self.state)
            def send_action(self, action):
                self.actions.append(action)
                self.state = normalize_positions(action)
        robot = Follower()
        with patch.object(move_pose, 'new_follower', return_value=robot), \
             patch.object(move_pose.time, 'sleep', return_value=None):
            move_pose.main([
                '--pose-path', str(self.file), '--name', 'target',
                '--follower-port', '/dev/fake1', '--duration', '0.1', '--hz', '10',
                '--execute', '--i-understand-this-will-move-robot',
            ])
        self.assertGreater(len(robot.actions), 1)
        positions = [0.0] + [p['shoulder_pan.pos'] for p in robot.actions]
        self.assertTrue(all(0 < b - a <= 2.5 for a, b in zip(positions, positions[1:])))
        self.assertEqual(positions[-1], 8.0)


if __name__ == '__main__':
    unittest.main()
