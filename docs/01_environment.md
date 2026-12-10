# 01. SSHからの環境準備とLinux本体での実機操作

## 使い分け

**MacからSSHでpythagorasへ接続し、既存の`so101.sh`をそのまま実行できます。** ciceroへ直接接続する従来の方法も使用できます。実機のコマンドはUSBでSO-101を接続したLinuxで動かします。MacにLeRobotは不要です。[接続方法](11_pythagoras_ssh.md)

```text
自分のPCのブラウザ → Use this template → 個人GitHub
自分のPCのターミナル → SSH → cicero：Clone・編集・テスト・Push
cicero本体のログイン画面 → 同じLinuxユーザーでログイン → 実機操作
```

## 1. [自分のPC] SSH接続

```bash
ssh -J cicero -p 10022 k-uryu@133.37.60.61
```

ほかの利用者は、自分のLinuxユーザー名に変更します。接続したら`cicero`で以下を確認します。

```bash
hostname
whoami
pwd
command -v git
command -v uv
```

**SSH後の`~`は手元のMacではなく、`cicero`のLinuxユーザーのホームです。**

## 2. [SSH中] 自分のGitHubからClone

先にGitHubのブラウザで [研究室テンプレート](https://github.com/m-ochilab/so101-lab-template) の`Use this template`から、自分のPrivateリポジトリを作成します。

```bash
cd ~
git clone https://github.com/YOUR_GITHUB_USERNAME/so101-lab-template.git
cd ~/so101-lab-template
git remote -v
```

`YOUR_GITHUB_USERNAME`を自分のGitHubユーザー名に変更します。すでにCloneしている場合は再Cloneせず、`git remote -v`で自分のGitHubが`origin`か確認します。

## 3. [SSH中] LeRobotの環境を確認・準備

テンプレートにはLeRobot本体が入っていないため、`cicero`に別途LeRobotが必要です。以下は`~/lerobot`に公式LeRobotのチェックアウトがある場合の例です。

```bash
cd ~/lerobot
git status --short
git describe --tags --always
uv --version
uv run lerobot-teleoperate --help
uv run lerobot-record --help
uv run lerobot-replay --help
```

SO-ARM101のFeetechモーターを使用するため、導入事例では`uv sync --locked --extra feetech`が使われました。記録・再生の`datasets`が不足する場合、`--extra dataset`が必要になることがあります。既存環境へ`uv sync`する前に、`git status`と`uv.lock`、他の研究室メンバーの利用状況を確認してください。

```bash
cd ~/so101-lab-template
test -f .env || cp .env.example .env
nano .env
bash -n scripts/so101.sh
python -m unittest discover -s tests -v
bash scripts/so101.sh teleop
```

`.env`の`LEROBOT_DIR`には実際にLeRobotがあるLinuxのディレクトリを指定します。USBのポート割当は現物確認まで確定せず、**同梱の校正JSONは`USE_TEMPLATE_CALIBRATION=false`を維持**してください。

## 4. [cicero本体の前] Linuxにログインして実機確認

実機がUSB接続されたLinux（例：pythagoras）でコマンドを実行できます。MacからSSHで実行するときも、現地で機体・校正・安全を確認し電源遮断できる担当者を置いてください。

```bash
hostname
whoami
cd ~/so101-lab-template
ls -l /dev/serial/by-id/ 2>/dev/null
ls -l /dev/ttyACM* 2>/dev/null
bash scripts/so101.sh check
bash scripts/so101.sh teleop
```

実際のUSBケーブルとLeader/Followerの対応、校正値とモーター設定、初期姿勢、障害物、電源遮断手段を現物で確認します。同一機体の校正JSONに限り`USE_TEMPLATE_CALIBRATION=true`に変更できます。安全が確認できたときだけ`--execute`を付けて操作します。**`Ctrl+C`は非常停止ではありません。**

## 5. 実行場所の目安

| 作業 | 標準的な場所 |
| --- | --- |
| GitHubテンプレートから個人リポジトリ作成 | 自分のPCのブラウザ |
| Git Clone・編集・Push・環境確認 | 自分のPCからSSHで接続した`cicero` |
| `so101.sh teleop`（プレビュー） | SSH中の`cicero` |
| USBと物理機体・校正値の最終確認 | 実際の`cicero`の前 |
| `so101.sh teleop --execute` | 実機を接続したLinux。SSH経由なら現地監視者が必須 |

参考：[USBポート](02_usb_ports.md)・[校正](03_calibration.md)・[テレオペ](04_teleoperate.md)。
