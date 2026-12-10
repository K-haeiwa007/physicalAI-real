# 06. 姿勢・差分を保存して再利用する

**実行場所：** MacからSSHで`pythagoras`など、SO-101がUSB接続されたLinux PCに入れば、コード編集・プレビュー・コマンド実行が可能です。**`--execute`はSSH経由でも実機に作用します。現地の監視者が機体・校正・可動範囲・停止手段を確認した場合のみ実行**してください。SSH切断で安全停止する保証はありません。[接続ガイド](11_pythagoras_ssh.md)


このテンプレートには、`so101-grounding-dino-grasp` にあった基本機能を整理した独立スクリプトが含まれています。元の `src/lerobot/research/so101_vlm_primitive_motion.py` （約14,000行）をコピーしておらず、`lerobot.research.*` も import しません。

## 「時系列」「最終姿勢」「差分」の違い

| 保存対象 | コマンド | 記録内容 | 再生方法 |
|---|---|---|---|
| 動作全体 | `record` | 関節値や動作を時刻付きで収録 | `replay` |
| 操作後の最終姿勢 | `save-pose` | Leader操作後のFollower関節位置 | `play-pose` |
| 現在のFollower姿勢 | `save-follower-pose` | 1時点の関節位置 | `play-pose` |
| Leaderの差分 | `save-delta` | 開始・終了関節位置と差 | `play-pose` **不可** |

## 使い方

初めはすべて `--execute` なしでプレビューし、物理的な安全確認をしてから実行します。

```bash
bash scripts/so101.sh save-pose --name front_view --seconds 3
bash scripts/so101.sh save-pose --name front_view --seconds 3 --execute

bash scripts/so101.sh save-follower-pose --name home_pose --execute
bash scripts/so101.sh save-delta --name move_left_small --seconds 3 --execute

bash scripts/so101.sh play-pose --name front_view
bash scripts/so101.sh play-pose --name front_view --execute
```

保存先は `.env` の `POSE_OUTPUT` です。既定は `~/so101-datasets/poses/basic_pose_presets.json`。プリセットは `presets` キーと `primitives` キーを含むJSONで、元の研究用カタログと似た構造を持ちます。新規の名前を推奨し、同名更新は `--overwrite` を付けて明示してください。

## 安全に関する条件

- **`save-pose`** はFollowerに実際に指令を送ります。LeaderとFollowerの姿勢差を確認してから開始してください。
- **`save-follower-pose`** はプログラム上では意図的な動作を送りませんが、Followerの接続処理がモーターの設定・トルク状態に影響することがあります。
- **`save-delta`** はLeaderの角度だけを読み取り、Followerへの動作指令は送りません。記録値をそのままロボットに適用する用途は想定していません。
- **`play-pose`** は関節値の線形補間です。衝突回避・障害物認識・IKなどは実装していません。開始姿勢が違うと危険なので**標準の最大差12単位**を超える場合に中断します。デフォルトの移動時間は4秒です。
- `--arm-only` を明示すると、グリッパ（モーター6）を記録・指令対象から除外します。グリッパが故障した環境での代替となり得ますが、モーター接続や通信エラーが必ず解消するわけではありません。標準の`record`/`replay`にこのオプションは適用されません。
- `--skip-motor-check` 相当の設定を使う場合はモーター存在確認を省略します。故障や配線の問題が解決するわけではありません。
- キャリブレーションは自動で実行しません。事前に[03](03_calibration.md)の手順で整備してください。

## 保存形式のイメージ

```json
{
  "version": "so101-lab-template-v1",
  "presets": {
    "front_view": {
      "source": "leader_teleop_follower_pose",
      "execution_mode": "absolute_pose",
      "recorded_robot_id": "so101_follower",
      "target_state": {
        "shoulder_pan": 0.0,
        "shoulder_lift": 0.0,
        "elbow_flex": 0.0,
        "wrist_flex": 0.0,
        "wrist_roll": 0.0,
        "gripper": 0.0
      }
    }
  }
}
```

上の角度・グリッパ値は**説明用の架空の値**であり、安全な姿勢を意味しません。コピーして実機再生しないでください。実際の登録では現在のキャリブレーションに基づく値を保存します。

## 研究用リポジトリとの関係

元ファイル：
- [record_so101_leader_teleop_pose.py](https://github.com/k-uryu224/so101-grounding-dino-grasp/blob/grounding-dino-linux/scripts/record_so101_leader_teleop_pose.py)
- [record_so101_follower_pose.py](https://github.com/k-uryu224/so101-grounding-dino-grasp/blob/grounding-dino-linux/scripts/record_so101_follower_pose.py)
- [record_so101_leader_primitive.py](https://github.com/k-uryu224/so101-grounding-dino-grasp/blob/grounding-dino-linux/scripts/record_so101_leader_primitive.py)
- [move_so101_to_saved_pose.py](https://github.com/k-uryu224/so101-grounding-dino-grasp/blob/grounding-dino-linux/scripts/move_so101_to_saved_pose.py)

元ファイルの一部は巨大な研究用モジュールへの呼び出しだけだったため、テンプレートでは必要な基本処理を別実装として移植しました。
