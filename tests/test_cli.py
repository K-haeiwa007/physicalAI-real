"""Only hardware-free CLI tests: no physical arms connected in CI."""

import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'so101.sh'


class SafeCLITests(unittest.TestCase):
    def cli(self, *args, env=None):
        base_env = os.environ.copy()
        if env:
            base_env.update(env)
        return subprocess.run(
            ['bash', str(SCRIPT), *args],
            capture_output=True, text=True, env=base_env, check=False,
        )

    def test_help(self):
        result = self.cli('--help')
        self.assertEqual(result.returncode, 0)
        self.assertIn('Safe by default', result.stdout)
        self.assertIn('save-follower-pose', result.stdout)
        self.assertIn('diagnose-cameras', result.stdout)

    def test_teleop_preview(self):
        result = self.cli('teleop')
        self.assertEqual(result.returncode, 0)
        self.assertIn('Preview only', result.stdout)
        self.assertIn('lerobot-teleoperate', result.stdout)

    def test_record_preview_is_local(self):
        result = self.cli('record', '--seconds', '5', '--task', 'test motion')
        self.assertEqual(result.returncode, 0)
        self.assertIn('lerobot-record', result.stdout)
        self.assertIn('dataset.push_to_hub=false', result.stdout)
        self.assertIn('dataset.episode_time_s=5', result.stdout)

    def test_replay_preview(self):
        result = self.cli('replay', '--episode', '2')
        self.assertEqual(result.returncode, 0)
        self.assertIn('lerobot-replay', result.stdout)
        self.assertIn('dataset.episode=2', result.stdout)

    def test_local_pose_programs(self):
        for command, program in (
            ('save-pose', 'record_so101_leader_teleop_pose.py'),
            ('save-follower-pose', 'record_so101_follower_pose.py'),
            ('save-delta', 'record_so101_leader_primitive.py'),
            ('play-pose', 'move_so101_to_saved_pose.py'),
        ):
            with self.subTest(command=command):
                result = self.cli(command, '--name', 'front_view')
                self.assertEqual(result.returncode, 0)
                self.assertIn(program, result.stdout)
                self.assertIn('Preview only', result.stdout)
                self.assertIn(str(ROOT / 'scripts' / program), result.stdout)
                self.assertIn('i-understand-this-will-move-robot', result.stdout)

    def test_invalid_primitive_name(self):
        result = self.cli('save-pose', '--name', '../bad')
        self.assertNotEqual(result.returncode, 0)

    def test_execute_without_local_env_fails_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.cli('teleop', '--execute', env={'SO101_ENV_FILE': str(Path(tmp)/'missing')})
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Create and review .env', result.stderr)

    def test_camera_preview_requires_opt_in(self):
        result = self.cli('record')
        self.assertNotIn('robot.cameras=', result.stdout)
        enabled = self.cli('record', '--with-wrist-camera')
        self.assertIn('robot.cameras=', enabled.stdout)
        self.assertIn('wrist', enabled.stdout)

    def test_replay_requires_nonnegative_index(self):
        result = self.cli('replay', '--episode', '-1')
        self.assertNotEqual(result.returncode, 0)

    def test_camera_local_programs_preview(self):
        for command, expected in [('cameras', 'scan_cameras.py'),
                                  ('diagnose-cameras', 'diagnose_so101_opencv_multi_camera.py')]:
            with self.subTest(command=command):
                result = self.cli(command)
                self.assertEqual(result.returncode, 0)
                self.assertIn(expected, result.stdout)
                self.assertIn(str(ROOT / 'scripts'), result.stdout)

    def test_arm_only_not_allowed_for_standard_replay(self):
        result = self.cli('replay', '--arm-only')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('not standard LeRobot', result.stderr)

    def test_bundled_calibration_jsons(self):
        joints = ('shoulder_pan', 'shoulder_lift', 'elbow_flex',
                  'wrist_flex', 'wrist_roll', 'gripper')
        for path in (
            ROOT / 'calibration/robots/so_follower/so101_follower.json',
            ROOT / 'calibration/teleoperators/so_leader/so101_leader.json',
        ):
            with self.subTest(path=str(path)):
                data = json.loads(path.read_text(encoding='utf-8'))
                self.assertEqual(set(data), set(joints))
                self.assertEqual([data[name]['id'] for name in joints], list(range(1, 7)))
                for name in joints:
                    self.assertLess(data[name]['range_min'], data[name]['range_max'])

    def test_template_calibration_requires_opt_in(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / '.env'
            env = {'SO101_ENV_FILE': str(path), 'HF_LEROBOT_CALIBRATION': ''}
            path.write_text('USE_TEMPLATE_CALIBRATION=false\n', encoding='utf-8')
            result = self.cli('check', env=env)
            self.assertEqual(result.returncode, 0)
            self.assertIn('bundled data NOT selected', result.stdout)

            path.write_text('USE_TEMPLATE_CALIBRATION=true\n'
                            'FOLLOWER_ID=so101_follower\n'
                            'LEADER_ID=so101_leader\n', encoding='utf-8')
            result = self.cli('check', env=env)
            self.assertEqual(result.returncode, 0)
            self.assertIn('Calibration: BUNDLED OPT-IN', result.stdout)
            self.assertIn('Follower calibration file: found', result.stdout)
            self.assertIn('Leader calibration file: found', result.stdout)
            self.assertIn('No robot commands were sent', result.stdout)


if __name__ == '__main__':
    unittest.main()
