# 05. 動作を記録・保存・再生する

**実行場所：** MacからSSHで`pythagoras`などの、SO-101がUSB接続されたLinux PCに入れば、編集・プレビュー・コマンド実行ができます。**`--execute`は遠隔のLinux上でも実機を動かすため、実機のそばに監視者と電源遮断手段があり、USB・校正・安全確認が済んだときだけ許可**してください。SSH切断時の安全停止は保証されません。[接続ガイド](11_pythagoras_ssh.md)


ここでは、**LeaderでFollowerを動かした全時系列を記録**します。後述の最終姿勢だけを保存する機能とは異なります。

## 1. 記録するデータの設定

`.env` の例：

```bash
DATASET_REPO_ID=local/so101-basic-demo
DATASET_ROOT="$HOME/so101-datasets/so101-basic-demo"
RECORD_TASK="Move the robot arm"
RECORD_EPISODES=1
RECORD_SECONDS=20
RESET_SECONDS=10
```

- `DATASET_REPO_ID`：LeRobotDatasetの識別名（`namespace/dataset` 形式）
- `DATASET_ROOT`：実際に保存するローカルディレクトリ
- `RECORD_EPISODES`：収録エピソード数
- `RECORD_SECONDS`：1エピソードの収録時間（秒）
- `RESET_SECONDS`：複数エピソード間のリセット時間（秒）

**新しい収録ではIDと保存先を新しい名前に変更してください。** 上書き事故を避けるため、テンプレートは既存の `DATASET_ROOT` に書き込みません。

## 2. コマンドを確認

```bash
bash scripts/so101.sh record --seconds 20 --episodes 1 --task "Move the robot arm"
```

表示だけで記録は開始しません。

## 3. 記録開始

```bash
bash scripts/so101.sh record --seconds 20 --episodes 1 --task "Move the robot arm" --execute
```

Leaderを動かすとFollowerが追従し、その操作中のアクション・状態（カメラ指定時は画像）をLeRobotDatasetとして保存します。カメラを付けない場合は関節状態とアクションが中心となり、VLAなど画像を必要とする学習用には不十分な場合があります。

本テンプレートでは `--dataset.push_to_hub=false` に固定してあり、Hugging Faceに自動アップロードしません。

### 記録時の操作

LeRobotのバージョンにより多少異なりますが、記録画面の主な操作は次のとおりです。

| 操作 | 意味 |
|---|---|
| `→` / `n` | 現在のエピソードを終了して次へ |
| `←` / `r` | 現在のエピソードを破棄してやり直す |
| `Esc` / `q` | 記録セッションを終了 |

SSH環境・端末によってキー入力の扱いが異なる場合があります。実際の操作は使用中のLeRobot版の画面表示に従ってください。

## 4. 保存データの確認

```bash
ls -la ~/so101-datasets/so101-basic-demo
```

LeRobotDatasetは通常、状態・動作などの表形式データと、カメラ使用時の動画やメタデータを管理します。具体的な階層はLeRobotのデータセットバージョンによって異なります。

**GitHubに大容量データセット本体をコミットしないでください。** コードと設定はGitHub、データセットはローカルストレージ（あるいは許可されたデータストレージ）で管理します。

## 5. 再生（慎重に）

事前に記録時の初期姿勢へ近づけ、机上の障害物を取り除き、安全を確認します。

```bash
bash scripts/so101.sh replay --episode 0
```

最初は実行コマンドだけを確認します。

```bash
bash scripts/so101.sh replay --episode 0 --execute
```

Followerが保存されたアクション列を実行します。Leaderを手で動かす必要はありません。

**注意：保存軌道と現在の姿勢・配置が違うと急に動く恐れがあります。初回の再生は対象物なしで監視しながら行ってください。**

## 6. 元のLeRobotコマンド

```bash
cd ~/so101-grounding-dino-grasp

uv run lerobot-record \
  --robot.type=so101_follower --robot.port=/dev/ttyACM0 --robot.id=so101_follower \
  --teleop.type=so101_leader --teleop.port=/dev/ttyACM1 --teleop.id=so101_leader \
  --dataset.repo_id=local/so101-basic-demo \
  --dataset.root="$HOME/so101-datasets/so101-basic-demo" \
  --dataset.num_episodes=1 \
  --dataset.episode_time_s=20 \
  --dataset.reset_time_s=10 \
  --dataset.single_task="Move the robot arm" \
  --dataset.push_to_hub=false \
  --display_data=false
```

```bash
uv run lerobot-replay \
  --robot.type=so101_follower --robot.port=/dev/ttyACM0 --robot.id=so101_follower \
  --dataset.repo_id=local/so101-basic-demo \
  --dataset.root="$HOME/so101-datasets/so101-basic-demo" \
  --dataset.episode=0
```

直接実行する際は必ずポートを確認してください。

## カメラを含む収録

まずカメラの接続・番号を確認したうえで、手首カメラを1台追加できます。

```bash
bash scripts/so101.sh record --with-wrist-camera
bash scripts/so101.sh record --with-wrist-camera --execute
```

**カメラを変更した場合も、既存のデータセットへ上書きせず新しいIDと保存先を設定**してください。
