# 10. 元リポジトリから選んだプログラム

参照リポジトリ：[`k-uryu224/so101-grounding-dino-grasp`](https://github.com/k-uryu224/so101-grounding-dino-grasp/tree/grounding-dino-linux) ／ `grounding-dino-linux` ブランチ。参照したチェックアウトでは `pyproject.toml` に `lerobot==0.5.2` が記載されています。**同じコードでも研究室のPC側のバージョンが異なる可能性があるため、実機接続前に確認してください。**

## 取り込んだ機能（プログラムはこのテンプレート内に配置）

| 元のプログラム | 本テンプレートのファイル | 変更点 |
|---|---|---|
| [`scripts/record_so101_leader_teleop_pose.py`](https://github.com/k-uryu224/so101-grounding-dino-grasp/blob/grounding-dino-linux/scripts/record_so101_leader_teleop_pose.py) | `scripts/record_so101_leader_teleop_pose.py` | 元の薄いラッパーの機能を独立実装。Leader→Followerの短時間操作とFollower最終姿勢保存を両立 |
| [`scripts/record_so101_follower_pose.py`](https://github.com/k-uryu224/so101-grounding-dino-grasp/blob/grounding-dino-linux/scripts/record_so101_follower_pose.py) | `scripts/record_so101_follower_pose.py` | 現在姿勢を単体で読取り・保存 |
| [`scripts/record_so101_leader_primitive.py`](https://github.com/k-uryu224/so101-grounding-dino-grasp/blob/grounding-dino-linux/scripts/record_so101_leader_primitive.py) | `scripts/record_so101_leader_primitive.py` | 開始／終了位置の差分をJSON保存。Followerに動作指令を送らない |
| [`scripts/move_so101_to_saved_pose.py`](https://github.com/k-uryu224/so101-grounding-dino-grasp/blob/grounding-dino-linux/scripts/move_so101_to_saved_pose.py) | `scripts/move_so101_to_saved_pose.py` | 複雑なRobotClientConfigを排除し、距離制限と明示的な実行許可を追加 |
| [`scripts/scan_cameras.py`](https://github.com/k-uryu224/so101-grounding-dino-grasp/blob/grounding-dino-linux/scripts/scan_cameras.py) | `scripts/scan_cameras.py` | `lerobot.research.robot_camera` 依存を削除し、OpenCVで再実装 |
| [`scripts/diagnose_so101_opencv_multi_camera.py`](https://github.com/k-uryu224/so101-grounding-dino-grasp/blob/grounding-dino-linux/scripts/diagnose_so101_opencv_multi_camera.py) | `scripts/diagnose_so101_opencv_multi_camera.py` | 元のプリセット機能を整理し、カメラ番号指定・並列取得だけに限定 |

共通処理は `scripts/_so101_common.py` にまとめています。出典に基づいて**必要機能だけ再実装**したもので、元ファイルのそのままのコピーではありません。

## あえて取り込まなかったコード

- `src/lerobot/research/so101_vlm_primitive_motion.py`：VLM、座標校正、各種primitives、カメラ処理などを含む約14,000行の研究用モジュール。基本操作テンプレートには過剰です。
- `scripts/run_so101_lab.py` / `src/lerobot/research/so101_lab.py`：研究用の複数モード・再生・CSV評価・画像アーティファクトをまとめたラッパー。一般利用では標準 `lerobot-replay` を使用します。
- `scripts/record_so101_smolvla_grasp_dataset.py`：SmolVLA向けのカメラ配列・タスク・データスキーマに依存する研究特化の収録器。基本テンプレートでは標準 `lerobot-record` を使用します。
- LeRobot本体の `src/lerobot`、学習済みモデル、実験データ、実機校正JSON：コピーせず既存環境を利用します。

## 互換性と安全の境界

- `lerobot-teleoperate` / `lerobot-record` / `lerobot-replay` はLeRobot本体のCLIであり、本テンプレートにはコピーしていません。
- 姿勢JSONは研究用primitive catalogの `presets` と `primitives` に近い形ですが、すべての研究用VLM/primitive executorとの互換を保証するものではありません。
- 安全な初期姿勢・カメラ番号・USBポート・モーターIDは機体ごとに異なります。ここでは固定しません。
- 現在のテストはPythonの純粋関数、模擬Leader/Follower、およびシェルの非実行プレビューを確認するものです。**実機評価ではありません。**
