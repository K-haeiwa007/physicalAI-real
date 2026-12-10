# 11. MacからpythagorasにSSH接続してSO-101を利用する

このページは**2026年11月21日にMacからpythagorasに接続し、`so101-lab-template`の`check`・`teleop`・`record`の非実行プレビューが成功した記録**に基づく手順です。新しいランチャーは不要です。従来の`scripts/so101.sh`をそのまま使います。元のcicero向け手順も残します。

## 1. Macから接続する

```bash
ssh -J cicero -p 10022 k-uryu@133.37.60.61
```

`k-uryu`は実績のあるLinuxアカウントの例であり、他の利用者は**自分のSSHアクセス権・アカウント**を使用してください。研究室ネットワーク・SSH認証が必要です。接続後は以下を確認します。

```bash
hostname
whoami
pwd
```

`hostname`が`pythagoras`なら、以後のコマンドと`~`は**pythagoras上**のものです。MacにはLeRobotをインストールする必要はありません。

## 2. 既存のテンプレートを確認する

```bash
cd ~/so101-lab-template
bash scripts/so101.sh check
bash scripts/so101.sh teleop
bash scripts/so101.sh record
```

- `check`：設定・LeRobotフォルダ・USBシリアル番号を表示し、**モーターを動かしません**。
- `teleop`、`record`：**`--execute`なしではコマンドのプレビューだけ**です。
- 2026年11月21日の結果では`LEROBOT_DIR=/home/k-uryu/so101-grounding-dino-grasp`が存在し、`uv`も利用可能でした。ただし、コマンドのプレビュー成功はLeRobotの実機接続・記録成功を意味しません。

## 3. 2026年11月21日に見つかったUSB設定の不一致

| `pythagoras`のデバイス | 診断で検出したシリアル番号 | 研究室の役割記録 |
| --- | --- | --- |
| `/dev/ttyACM0` | `5C4C127008` | Leader |
| `/dev/ttyACM1` | `5C4C128506` | Follower |

同日、`~/so101-lab-template/.env`にはFollower=`/dev/ttyACM0`、Leader=`/dev/ttyACM1`と設定されていました。**役割とシリアル番号が逆です。**

本番の実機操作前に、**ロボットの設置場所で現物・USBケーブル・モーターID・校正データを確認**し、`.env`のポートを正してください。可能なら`/dev/serial/by-id/`の安定したデバイス名を使用します。

```bash
ls -l /dev/serial/by-id/
bash scripts/so101.sh check
```

`check`は`WARN`が出ても終了コードが0の場合があります。**シリアル番号不一致のまま`--execute`しないでください。** テンプレート同梱の校正JSONは、同一の物理アームペアと確認できた場合だけ使用します。

## 4. SSH経由の実機操作について

SSH経由でもLinux上のLeRobotコマンドを実行できますが、それは**無人でロボットを動かしてよい**ことを意味しません。

- 運用者が現地で実機・作業範囲・ケーブル・キャリブレーション・モーター電源を確認する
- 現地で電源遮断できる人が監視し、他のテレオペ・VLA・Control Centerの読み取り専用USB使用を停止してから実行する
- SSH切断や`Ctrl+C`では安全停止を保証できないため、別の確実な停止手段を用意する
- これらを満たさない場合は`--execute`を使用せず、プレビューと診断に留める

[実機安全ガイド](00_safety.md)、[USB確認](02_usb_ports.md)、[キャリブレーション](03_calibration.md)も参照してください。

## 5. Private GitHubリポジトリの配置で困った場合

pythagorasでPrivate GitHubを`git clone`するには、**pythagoras側にGitHubの認証**が必要です。SSHでMacからログインできることと、pythagorasがGitHubからCloneできることは別です。認証情報は`.env`やREADME、GitHubコマンド文字列へ貼り付けないでください。

Mac側に既にGit管理されたコピーがある場合、**一時的なコード配置**はMacからGitの追跡ファイルだけを転送する方法もあります。

```bash
# Mac側。SSH先に既存ファイルがないことを確認してから実行
cd ~/so101-lab-template
git archive --format=tar HEAD | ssh -J cicero -p 10022 k-uryu@133.37.60.61 \
  'mkdir -p ~/so101-lab-template && tar -xf - -C ~/so101-lab-template'
```

この方法では`.git`の履歴や個人用`.env`は転送されません。継続的に`git pull`・`push`するなら、**pythagoras自身が認証できるGit Clone**を推奨します。Macのフォルダ全体を`tar -cf - .`で転送すると、`._*`のMacメタデータが混入しLinuxでGitエラーになることがあります。

## 6. ciceroを使っている人は？

これまでどおり`ssh USER@cicero`で接続し、**SO-101を実際にUSB接続しているLinux PC**の同じスクリプトを使ってください。環境設定・USB名・LeRobotの配置は**PCごと**に異なります。pythagoras向けのポートをciceroへそのままコピーしないでください。
