# 04. LeaderでFollowerを動かす

## 作業場所

**MacからSSHでpythagorasに接続し、既存のテレオペコマンドを使えます。** 実機操作には現地の監視担当者、USB・校正・安全確認、電源遮断手段が必要です。SSH切断時の安全停止は保証されません。[接続ガイド](11_pythagoras_ssh.md)

## 1. [自分のPCからSSH] コマンドを事前確認

```bash
ssh -J cicero -p 10022 k-uryu@133.37.60.61
cd ~/so101-lab-template

bash -n scripts/so101.sh
python -m unittest discover -s tests -v
bash scripts/so101.sh teleop
```

`teleop`は`--execute`を付けない限りプレビューのみです。Clone・編集・環境準備・テストをSSH中に完了できます。

## 2. [cicero本体の前] 同じLinuxユーザーでログイン

ロボットがUSB接続されたLinux（例：pythagoras）にSSHで入っていても、実機の現地確認と監視ができるときだけ操作可能です。

```bash
hostname
whoami
cd ~/so101-lab-template
pwd
```

## 3. USB機器と安全の最終確認

Leader / Followerの物理USB接続とシリアル番号、`.env`の各ポート、校正データ、作業空間・ケーブル・初期姿勢・電源遮断手段を確認します。同梱校正JSONを使用するのは、データを取得した**同じ物理アームペア**と確認できた場合だけです。

```bash
ls -l /dev/serial/by-id/ 2>/dev/null
nano .env
bash scripts/so101.sh check
bash scripts/so101.sh teleop
```

`--execute`なしの`teleop`は実機への指令を送りません。

## 4. 実機操作

実機の近くに監視できる担当者を置き、安全確認が終わってから実行してください。

```bash
bash scripts/so101.sh teleop --execute
```

Leaderを小さく動かし、Followerの追従方向を確認してください。通常終了は`Ctrl+C`ですが、**非常停止ではありません**。衝突の恐れや想定外の動作があれば電源遮断手段で停止してください。

初回はカメラを使わず動作確認し、問題なければ[記録・再生](05_record_replay.md)や[カメラ診断](07_cameras_usb.md)へ進みます。手首カメラの番号を確認後、次のオプションを使用できます。

```bash
bash scripts/so101.sh teleop --with-wrist-camera
bash scripts/so101.sh teleop --with-wrist-camera --execute
```
