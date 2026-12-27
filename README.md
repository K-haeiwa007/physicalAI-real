# SO-ARM101 研究室共通操作テンプレート

研究室の **SO-ARM101（Leader / Follower）** を、共通の手順で操作・記録・再生するためのテンプレートです。初めて利用する人が、接続確認からLeaderによる操作、データ記録、姿勢保存、カメラ診断まで進められるよう、基本プログラムとマニュアルをまとめています。

**新しい利用方法：Macからciceroを経由してpythagorasへSSH接続し、既存の`scripts/so101.sh`をそのまま実行できます。** 従来のciceroへの直接SSHも維持しています。接続先のLinuxにLeRobotとUSBが必要で、Mac側にLeRobotをインストールする必要はありません。

```bash
# Macのターミナル
ssh -J cicero -p 10022 k-uryu@133.37.60.61

# SSH先（pythagoras）に入ってから実行
cd ~/so101-lab-template
bash scripts/so101.sh check
bash scripts/so101.sh teleop
bash scripts/so101.sh record
```

`check`は診断、`teleop`と`record`は**`--execute`がない限りプレビューのみ**です。2026-11-21の実行ではSSH接続・環境認識・コマンドプレビューに成功しました。一方で、**FollowerとLeaderのUSBシリアル番号が現在の`.env`設定と逆でした**。機体の現物を確認し、設定を修正するまでは`--execute`を使わないでください。詳しくは[pythagoras接続ガイド](docs/11_pythagoras_ssh.md)。

> **安全：** SSH越しでも`--execute`を付ければLinux上で実機にアクセスできます。実機の設置場所に監視担当者と電源遮断手段を用意し、USBと校正、動作空間を現物確認した場合に限ります。SSH切断や`Ctrl+C`は非常停止を保証しません。実機テレオペ・記録・再生はこの接続方法では未検証です。

## 1. 作業場所と実行場所を分ける

```text
自分のMac ──SSH（cicero経由）──> pythagoras
     │                                  ├── 個人のテンプレート
     └── GitHub・コード編集               ├── LeRobot・USB
                                        └── SO-101（Leader/Follower）
実機がある現地 ──安全確認・監視・電源遮断
```

| 作業 | 実行場所 |
| --- | --- |
| GitHubで自分用のテンプレートを作成 | Macのブラウザ |
| Clone・編集・環境診断・非実機テスト | MacまたはSSH先のLinux |
| 実機コマンド | SO-101がUSB接続されたLinux（SSH経由でも可） |
| 現物・校正・安全確認 | 実機の設置場所の担当者 |

ciceroで作業する利用者は従来の手順を利用できます。**SSH経由で実行できることは、無人実機操作を認める意味ではありません。**

## 2. [GitHub・ブラウザ] 自分の開発用リポジトリを作る

まず、研究室の共通テンプレートを**自分のGitHubアカウントにコピー**します。GitHubの`git clone`はローカルPCへダウンロードする操作なので、**GitHub上に自分専用のリポジトリを作るには「Use this template」を使用**します。

1. 研究室の [m-ochilab/so101-lab-template](https://github.com/m-ochilab/so101-lab-template) をブラウザで開く。
2. `Use this template` → `Create a new repository` を選ぶ。
3. `Owner` に**自分のGitHubアカウント**を選ぶ。
4. `Repository name` を入力する。以下のコマンド例では `so101-lab-template` という名前を使用する。
5. **Private** を選んで作成する。校正JSONは特定の実機ペアのデータなので、利用権限と公開範囲を確認する。
6. 作成後、自分のリポジトリに `README.md`、`scripts/`、`calibration/` が含まれていることを確認する。

```text
研究室GitHub（テンプレートの配布元）
m-ochilab/so101-lab-template
          |
          | Use this template（GitHub上でコピー）
          v
自分のGitHub（開発用の独立リポジトリ）
YOUR_GITHUB_USERNAME/so101-lab-template
          |
          | 自分のPCからSSHでciceroへ接続し、その中でgit clone
          v
cicero：~/so101-lab-template/
          |
          | SSHで編集・テスト → git commit → git push
          v
自分のGitHubへ変更を反映
          |
          | 実機操作するときだけcicero本体でログイン
          v
USB・機体を現物確認 → ロボット実行
```

**通常の研究開発では自分のリポジトリを更新します。** `m-ochilab`側の共通テンプレートは更新されません。後で改良を研究室全体に共有したい場合は、管理者と相談して共通テンプレートへ別途反映します。

「Use this template」で作ったリポジトリは元テンプレートと独立しており、元の更新は自動的には入ってきません。機能の違いは[GitHub運用手順](docs/09_github_publish.md)を参照してください。

## 3. [MacからSSH] Linuxへ接続

手元のPCのターミナルを開き、次のように接続します。

```bash
ssh -J cicero -p 10022 k-uryu@133.37.60.61
```

これはpythagorasに接続する実績例です。他の利用者は許可されたアカウントとホストを使ってください。ciceroへ直接接続する場合は従来の`ssh USER@cicero`を利用できます。

```bash
hostname
whoami
pwd
command -v git
command -v uv
```

`hostname`が`pythagoras`などの目的のLinuxを示す場合、SSH上で準備・診断できます。USBと物理アームの対応・校正の一致は現地の担当者が確認します。

## 4. [SSHでcicero上に] 自分のGitHubからClone・更新する

SSH接続したまま、前の手順で作成した**自分のGitHubリポジトリを`cicero`上へCloneします。手元のPCではなく`cicero`のホームディレクトリに保存されます。****`m-ochilab/so101-lab-template`を直接Cloneして個人の開発を進める手順ではありません。**

**初回：まだLinuxにCloneしていない場合**

```bash
cd ~
git clone https://github.com/YOUR_GITHUB_USERNAME/so101-lab-template.git
cd ~/so101-lab-template
git remote -v
```

`YOUR_GITHUB_USERNAME`は自分のGitHubユーザー名に置き換えます。リポジトリ名を変えた場合はURLと`cd`先も変更してください。PrivateリポジトリへのCloneにはGitHub認証が必要です。

`git remote -v`の`origin`が**自分のGitHubのURL**になっていることを確認します。もし`m-ochilab`が表示された場合、研究室の共通テンプレートを直接Cloneしています。その作業フォルダから誤って`git push`しないでください。既存のフォルダは削除せず、[別のフォルダへ個人リポジトリをCloneする方法](docs/09_github_publish.md)を確認します。

**2回目以降：すでに自分のリポジトリをClone済みの場合**

```bash
cd ~/so101-lab-template
git remote get-url origin
git status --short
git pull --ff-only origin main
```

`git status --short`で未コミットの変更がないことを確認してから`git pull`します。これは**自分のGitHubから取得**する操作です。作業中のファイルを破棄する`git reset --hard`や`git clean -fd`は使用しません。

### 4-1. SSHで編集した内容を自分のGitHubに保存する

以降の手順でスクリプトやREADMEなどを変更した場合は、**Linuxの個人リポジトリ**で変更を確認し、GitHubへ反映します。

```bash
cd ~/so101-lab-template
git remote get-url origin
git status --short
git diff

# 編集内容を確認した後、必要なファイルだけを追加
git add README.md scripts/ docs/

git diff --cached --stat
git commit -m "Customize SO101 workflow"
git push origin main
```

`git add`するファイルは実際に変更したものに合わせてください。**`.env`、収録データ、秘密情報や個人情報をGitHubに追加しない**でください。もし`origin`が研究室の`m-ochilab`になっていたらPushを中止します。ほかの人と共同開発する場合は作業ブランチとPull Requestも利用できます。

## 5. [SSHでcicero上に] LeRobotと設定ファイルを準備する

### 5-1. LeRobotの配置

**LeRobot本体はテンプレートに含まれていません。** SSH接続先の`cicero`に、対応するLeRobotが別途必要です。既存のLeRobot環境が動作する場合は、その環境を利用します。

テンプレートの`.env`にある`LEROBOT_DIR`は、**Linux側でLeRobotの`uv run`コマンドを実行できるプロジェクトディレクトリ**の指定です。Macのディレクトリではありません。

このテンプレートの姿勢操作スクリプトは`lerobot`のPython APIを使用しますが、`lerobot.research.*`は使用しません。**公式LeRobotのすべてのバージョンとの互換性は未確認**です。特に`skip_motor_check`は環境によって定義が異なります。事前の確認を省略する目的で無闇に有効化しないでください。

参考：[LeRobot公式導入ガイド](https://huggingface.co/docs/lerobot/installation)・[SO-101公式ガイド](https://huggingface.co/docs/lerobot/so101)


### 5-1補足. 新しいLinux PCに公式LeRobotを用意した場合

導入記録では、公式LeRobotをLinuxの`$HOME/lerobot`に配置し、**Python 3.12.3・uv 0.13.7・LeRobot v0.7.0付近**の環境で作業しました。バージョンは作業記録上の値で、厳密なGitコミットは記録されていません。別PCへの導入時は必ず使用するLeRobotの版と依存関係を確認してください。

以下は、**公式LeRobotのチェックアウトが既に`~/lerobot`にある場合**の例です。`uv sync`は環境を変更するため、既存の共有環境では担当者に確認してから行ってください。

```bash
cd ~/lerobot
git status --short
git describe --tags --always
uv --version
uv sync --locked --extra feetech
uv run --locked --extra feetech lerobot-teleoperate --help
```

この`feetech`を含む環境構築とテレオペレーションCLIの`--help`成功は、導入事例で確認されています。ただし、**`--help`が通るだけで実機のモーター通信まで検証できたわけではありません**。

`lerobot-record`・`lerobot-replay`は当初`datasets`パッケージが不足していました。次の追加手順は記録にある候補ですが、**導入事例では実行完了と記録・再生の成功が未確認**です。

```bash
cd ~/lerobot
uv sync --locked --extra feetech --extra dataset
```

なお、本テンプレートの`so101.sh`は`uv run`でLeRobot標準コマンドを呼びます。`--extra feetech`を付けた`--help`の成功だけでは、ラッパーからの実機実行の互換性は保証できません。使用中の環境で標準の`uv run`でも必要なライブラリが読み込めることを、実機操作前に確認してください。

### 5-2. Linux専用の`.env`を用意する

```bash
cd ~/so101-lab-template
test -f .env || cp .env.example .env
nano .env
```

`.env`がすでにあれば再生成しません。編集するのは**SSH先の`cicero`にあるファイル**です。USBの現在のポートなどは現物確認まで仮設定に留めてください。次の項目を確認してください。

| 設定項目 | 内容 |
| --- | --- |
| `LEROBOT_DIR` | LinuxにあるLeRobot実行環境のディレクトリ |
| `FOLLOWER_PORT` / `LEADER_PORT` | Linuxで確認したUSBシリアルポート |
| `FOLLOWER_SERIAL` / `LEADER_SERIAL` | 接続機体のUSB識別番号 |
| `FOLLOWER_ID` / `LEADER_ID` | キャリブレーションに対応するID |
| `SKIP_MOTOR_CHECK` | 通常は`false`。例外的な利用は管理者と相談 |
| `USE_TEMPLATE_CALIBRATION` | 同じ実機ペアでのみ`true`。初期値は`false` |
| `DATASET_REPO_ID` / `DATASET_ROOT` | 動作データの識別名と保存先 |
| `POSE_OUTPUT` | 姿勢プリセットの保存先 |

`.env.example`の値は過去の環境に基づく**参考値**です。`LEROBOT_DIR`が実際に存在することと、USBポートが現在の機体に対応することを確認してください。`nano`では通常、`Ctrl+O`で保存、`Enter`で確定、`Ctrl+X`で終了できます。


### 導入事例：`pythagoras`の設定値（そのPCの確認結果）

記録では次の対応が確認されています。**ほかのPCにこのポート番号をそのまま転記しないでください。** USBケーブルが実際にどちらのアームに接続されているかは、記録時点では最終確認前でした。

| 機体 | USBシリアル番号 | `pythagoras`でのポート |
| --- | --- | --- |
| Leader | `5C4C127008` | `/dev/ttyACM0` |
| Follower | `5C4C128506` | `/dev/ttyACM1` |

`.env`に設定した主な値（抜粋）：

```bash
LEROBOT_DIR="$HOME/lerobot"
FOLLOWER_PORT=/dev/ttyACM1
LEADER_PORT=/dev/ttyACM0
FOLLOWER_SERIAL=5C4C128506
LEADER_SERIAL=5C4C127008
FOLLOWER_ID=so101_follower
LEADER_ID=so101_leader
SKIP_MOTOR_CHECK=false
```

この例は、現在のシリアル番号とポートの対応を基準に設定したものです。過去の別PCで使ったポートと逆でも、**USBシリアル番号を優先**します。`.env`の設定が二重にならないよう、編集後に重複行がないことも確認してください。

### 5-3. LinuxのLeRobotコマンドを確認する

`.env`を保存したら、Linuxで実行します。

```bash
cd ~/so101-lab-template
source .env
cd "$LEROBOT_DIR"

uv --version
uv run lerobot-teleoperate --help >/dev/null
uv run lerobot-record --help >/dev/null
uv run lerobot-replay --help >/dev/null
```

`--help`の確認は**動作指令を送らない**操作です。`lerobot-record`や`lerobot-replay`で`datasets`の`ImportError`が出る場合、Linux側のLeRobot環境に`dataset`用の追加依存関係が不足している可能性があります。**Mac側のパッケージを追加しても解決しません。**

既存のLinux環境を変更する前に`git status`・`uv.lock`・利用中のLeRobotのバージョンを確認し、環境の管理担当者と相談してください。`pyproject.toml`に`dataset` extraが定義されている環境なら、対応方法の例は次のとおりです。

```bash
uv sync --locked --extra dataset
```

これはLinuxのPython環境を変更する操作です。**必要と確認した場合にのみ実行**してください。

### 5-4. テンプレートの設定を確認する

```bash
cd ~/so101-lab-template
bash scripts/so101.sh check
```

ここでは`LEROBOT_DIR`、設定値、USBポートの存在、取得できるUSB識別番号を表示します。`check`はモーターを動かしません。ただし、**警告が出ても終了コードが成功になる場合があるため、必ず出力を読んでください**。USBの存在確認だけではキャリブレーションやモーター通信の正常性は証明できません。

## 6. [SSHで準備／実機前に最終確認] キャリブレーション

**研究室テンプレートに収録した、特定のSO-ARM101 Leader / Followerペアで2026年6月16日に取得した校正データは、個人リポジトリを「Use this template」で作成した時点でコピーされています。** 別の機体には適用しないでください。

- [Follower校正JSON](calibration/robots/so_follower/so101_follower.json)
- [Leader校正JSON](calibration/teleoperators/so_leader/so101_leader.json)

同梱データは**初期設定では無効**です。自分のリポジトリをLinuxにCloneしただけでは選択されません。

### 6-1. [Linux] 校正ファイルを確認

```bash
cd ~/so101-lab-template
git status --short
git pull --ff-only origin main  # 自分のGitHubから取得

python3 -m json.tool calibration/robots/so_follower/so101_follower.json >/dev/null
python3 -m json.tool calibration/teleoperators/so_leader/so101_leader.json >/dev/null
```

`git pull`の前には未コミットの変更を確認してください。ここで確認できるのはJSONの形式だけです。

### 6-2. 実機の前で同一機体を確認してから有効化

```bash
test -f .env || cp .env.example .env
nano .env
```

**実機が設置された場所で**USB識別番号・現物のLeader/Follower・機体IDと校正の対応を確認した場合に限り、`.env`に次を設定します。SSHだけで準備している間は`false`を維持します。

```bash
USE_TEMPLATE_CALIBRATION=true
```

`true`のときのみ`scripts/so101.sh`は`HF_LEROBOT_CALIBRATION`を`calibration/`に設定してLeRobotを起動します。**LeRobot本体へのファイルコピーや`~/.bashrc`の変更は不要です。**

```bash
bash scripts/so101.sh check
bash scripts/so101.sh teleop
```

`check`で`Calibration: BUNDLED OPT-IN`と両方の`calibration file: found`を確認してください。`teleop`は`--execute`なしならプレビューのみです。LeRobotのJSON読み込みを確認するための追加手順は[キャリブレーションガイド](docs/03_calibration.md)を参照してください。

### 6-3. 別の機体・外部の校正データ

`USE_TEMPLATE_CALIBRATION=false`のままにしてください。既存の`HF_LEROBOT_CALIBRATION`環境変数が設定されていれば、それを優先します。校正データの参照先には、`robots/`と`teleoperators/`を含む親ディレクトリを指定します。

**注意：** JSONが存在して読み込めたとしても、現在の実機のモーター設定に合致するとは限りません。現物と校正値の整合性を確認してから、担当者の監視下で初めて実機を動かしてください。

導入事例`pythagoras`では、別ディレクトリからの校正データ読み込み（両機体各6モーター）とテレオペレーションのプレビューまで確認済みです。**実機の追従・記録・再生は未確認**です。

---

## 7. [現地監視下] Linuxにログインして実機を操作する

ロボットが接続されたLinux（例：pythagoras）にMacからSSHで入れば、操作コマンドの実行も可能です。ただし現地に監視担当者と電源遮断手段が必要です。USB・校正・安全を現物確認してから実行してください。

```bash
hostname
whoami
cd ~/so101-lab-template
pwd
```

`hostname`と`whoami`を確認し、SSHで作業していたものと同じユーザーのフォルダを開いてください。次に**実際のUSBケーブルとLeader/Followerの対応を目で確認**し、現在のポートを調べます。

```bash
ls -l /dev/serial/by-id/ 2>/dev/null
ls -l /dev/ttyACM* 2>/dev/null
for dev in /dev/ttyACM*; do
  [ -e "$dev" ] || continue
  echo "=== $dev ==="
  udevadm info --query=property --name="$dev" | grep '^ID_SERIAL_SHORT='
done
```

`/dev/ttyACM0`と`/dev/ttyACM1`は接続順で変わる場合があります。USBシリアル番号と実際の機体を照合してください。**同一機体用の校正データを使うと確認できた場合に限り`USE_TEMPLATE_CALIBRATION=true`へ変更**します。

```bash
cd ~/so101-lab-template
nano .env
bash scripts/so101.sh check
bash scripts/so101.sh teleop
```

`teleop`は`--execute`なしでは**コマンドのプレビューのみ**です。周囲の安全、校正、初期姿勢、ケーブル、電源遮断手段を現物で確認し、監視者がいる状態でのみ実機を操作します。

```bash
bash scripts/so101.sh teleop --execute
```

Leaderを小さく動かし、Followerの追従方向を確かめます。通常終了の`Ctrl+C`は非常停止ではありません。異常動作時はモーター電源を安全に遮断してください。

## 8. [現地監視下] 動作を記録・再生する

### 7-1. Leader操作を記録する

`record`はLeRobot標準の`lerobot-record`を使用し、**関節の時系列データ**を保存します。

```bash
bash scripts/so101.sh record --seconds 20 --episodes 1 --task "Move the robot arm"
bash scripts/so101.sh record --seconds 20 --episodes 1 --task "Move the robot arm" --execute
```

最初のコマンドはプレビュー、2番目が実際の記録です。`.env`の`DATASET_ROOT`に保存され、Hugging Face Hubへの自動アップロードは無効になっています。**記録のたびに`DATASET_REPO_ID`と`DATASET_ROOT`を新しい名前に変更**し、既存データを保護してください。

### 7-2. 保存した動作を再生する

`replay`はLeRobot標準の`lerobot-replay`を使用します。

```bash
bash scripts/so101.sh replay --episode 0
bash scripts/so101.sh replay --episode 0 --execute
```

再生はLeaderで手動操作する場合よりも危険になることがあります。**記録時と現在の初期姿勢・作業空間の違い**を必ず確認してください。記録済みエピソードがなければ再生はできません。

詳細：[記録・再生手順](docs/05_record_replay.md)

## 9. [現地監視下] 姿勢保存・カメラ診断

時系列記録とは別に、**最終姿勢（1時点の関節値）**やLeaderの前後差分をJSONに保存できます。

| コマンド | 機能 |
| --- | --- |
| `save-pose` | LeaderでFollowerを操作し、Followerの最終姿勢を保存 |
| `save-follower-pose` | Followerの現在姿勢を保存 |
| `save-delta` | Leaderの開始・終了の関節差分を保存（Followerへの指令なし） |
| `play-pose` | 保存した絶対姿勢へ補間移動（時系列の再生ではない） |

```bash
bash scripts/so101.sh save-pose --name front_view --seconds 3
bash scripts/so101.sh save-pose --name front_view --seconds 3 --execute

bash scripts/so101.sh save-follower-pose --name home_pose --execute
bash scripts/so101.sh save-delta --name move_left_small --seconds 3 --execute

bash scripts/so101.sh play-pose --name front_view
bash scripts/so101.sh play-pose --name front_view --execute
```

いずれも**まず`--execute`なしでコマンドを確認**してください。`save-follower-pose`も接続時にモーター状態が変わる可能性があります。`play-pose`は衝突回避・経路計画を行いません。`save-delta`の差分データを`play-pose`で再生することはできません。

カメラを利用する場合は、先にLinux上のカメラ番号を確認します。

```bash
bash scripts/so101.sh cameras
bash scripts/so101.sh cameras --execute

bash scripts/so101.sh diagnose-cameras --indexes 0,1,2
bash scripts/so101.sh diagnose-cameras --indexes 0,1,2 --execute
```

カメラ診断ではアームへ動作指令を送りませんが、USBカメラへのアクセスは行います。番号は接続環境ごとに異なります。

詳細：[姿勢保存](docs/06_pose_presets.md)・[カメラ診断](docs/07_cameras_usb.md)

## 10. 2回目以降の作業

**普段は自分のMacからSSHでSO-101の接続先Linux（例：pythagoras）に入り、開発を継続できます。**

```bash
# [自分のPC]
ssh -J cicero -p 10022 k-uryu@133.37.60.61

# [SSH先のcicero]
cd ~/so101-lab-template
git remote get-url origin
git status --short
bash -n scripts/so101.sh
python -m unittest discover -s tests -v
bash scripts/so101.sh teleop
```

必要なときだけ自分のGitHubから`git pull --ff-only origin main`します。変更は`git commit`・`git push`で自分のGitHubへ保存します。実機を使わない日はここまでで終了して構いません。

実機を使う場合は、SSHで実行する場合も**現地監視者がUSB・校正・安全と電源遮断手段を確認してから**`--execute`を付けてください。

## 11. テンプレートに含まれるもの

```text
so101-lab-template/
├── README.md
├── .env.example
├── scripts/
│   ├── so101.sh
│   ├── _so101_common.py
│   ├── record_so101_*.py
│   ├── move_so101_to_saved_pose.py
│   ├── scan_cameras.py
│   └── diagnose_so101_opencv_multi_camera.py
├── configs/
├── calibration/                 # 同一機体ペア専用の校正JSON（既定では無効）
├── docs/
├── tests/
└── .github/workflows/
```

- `so101.sh`は`check`以外、原則`--execute`なしで**コマンド表示のみ**を行います。
- このテンプレートのプログラムはLeRobot本体の代わりにはなりません。
- `.env`はLinux PC固有のローカル設定なので、GitHubにコミットしません。
- 校正JSONは特定の物理的な機体ペア専用として登録しています。**初期設定では選択されません。** 別の実機の校正JSON、取得した動画・データセット、秘密情報や個人情報は共通リポジトリへ追加しないでください。

**非実機テスト（手元PCからSSHで接続した`cicero`上で実行）：**

```bash
cd ~/so101-lab-template
bash -n scripts/so101.sh
python -m unittest discover -s tests -v
```

## 12. 詳細マニュアル

| 内容 | 説明 |
| --- | --- |
| [00 安全上の注意](docs/00_safety.md) | 実機操作前の確認 |
| [01 Linux・LeRobot環境](docs/01_environment.md) | 接続先PCとPython環境 |
| [02 USBポート](docs/02_usb_ports.md) | Leader / Followerの識別 |
| [03 キャリブレーション](docs/03_calibration.md) | 校正が必要な場合 |
| [04 遠隔操作](docs/04_teleoperate.md) | LeaderでFollowerを操作 |
| [05 記録・再生](docs/05_record_replay.md) | 時系列データの保存・再生 |
| [06 姿勢プリセット](docs/06_pose_presets.md) | 最終姿勢と差分の保存 |
| [07 カメラ診断](docs/07_cameras_usb.md) | USBカメラ・複数台取得 |
| [08 トラブルシューティング](docs/08_troubleshooting.md) | エラーの切り分け |
| [09 GitHubへの登録・更新](docs/09_github_publish.md) | 個人リポジトリ作成・開発・共有 |
| [10 元コードとの対応](docs/10_source_mapping.md) | 出典・機能選定 |
| [11 Macからpythagorasへ](docs/11_pythagoras_ssh.md) | SSH接続・USB診断・注意点 |
| [12 ペン挿入待ちシーケンス](docs/12_pen_loading_sequence.md) | 待機姿勢・グリッパー開放・カメラ検出 |
| [13 ペン設置実験](docs/13_pen_placement_trial.md) | 先行研究を参考にした保存姿勢列の試作・制約 |

**不具合の報告時に残す情報：** 実行したコマンド、エラー全文、`hostname`、LeRobotのバージョン、使用したUSBポート、実際の現象。トークンなどの機密情報は共有しないでください。

## ライセンス・出典

LeRobotは[Hugging Faceの別プロジェクト](https://github.com/huggingface/lerobot)です。本テンプレートのライセンス・出典は[LICENSE](LICENSE)、[NOTICE.md](NOTICE.md)および[元コードとの対応](docs/10_source_mapping.md)を参照してください。
