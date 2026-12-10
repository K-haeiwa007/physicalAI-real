# 03. キャリブレーションの利用・引継ぎ

キャリブレーションはSO-ARM101の各モーターの原点・可動範囲を登録するものです。**毎回実行する必要はありません。**

## GitHub同梱のデータ

2026年6月16日に取得された、特定の物理的なLeader / Followerペアの校正JSONを収録しています。

- [Follower（6関節）](../calibration/robots/so_follower/so101_follower.json)
- [Leader（6関節）](../calibration/teleoperators/so_leader/so101_leader.json)

**別の機体にそのまま適用しないでください。** 本テンプレートの初期設定は`USE_TEMPLATE_CALIBRATION=false`です。

### 同じ機体で再利用する

**MacからpythagorasへSSH接続してJSONや読み込みを確認できます。** ただし、`USE_TEMPLATE_CALIBRATION=true`を実機で使う前には、実機の設置場所で担当者が同一アーム・ケーブル・モーター設定を照合してください。

**[SSHから事前準備／機体の設置場所で最終確認]**

```bash
cd ~/so101-lab-template
test -f .env || cp .env.example .env
nano .env
```

`.env`のポート・シリアル番号・IDと物理機体を照合したうえで、次を指定します。

```bash
USE_TEMPLATE_CALIBRATION=true
```

```bash
bash scripts/so101.sh check
bash scripts/so101.sh teleop
```

`check`では校正ファイルの存在を表示します。`teleop`はプレビューのみです。`--execute`を付ける前に、実機の管理者が校正値とモーター構成を確認してください。

`so101.sh`は明示的に`true`に設定された場合だけ`HF_LEROBOT_CALIBRATION`をテンプレートの`calibration/`へ設定し、子プロセスに引き渡します。`~/.bashrc`を編集したり、LeRobotの標準保存先にファイルをコピーする必要はありません。

### USBなしでJSONの読込みを確認する

```bash
cd ~/so101-lab-template
python3 -m json.tool calibration/robots/so_follower/so101_follower.json >/dev/null
python3 -m json.tool calibration/teleoperators/so_leader/so101_leader.json >/dev/null
```

LeRobotのPythonクラスによる読込みも確認する場合、`.env`の設定を環境へ読み込みます。**以下ではモーターの`connect()`は呼びません。**

```bash
cd ~/so101-lab-template
set -a
source .env
set +a
if [ "${USE_TEMPLATE_CALIBRATION:-false}" = true ]; then
  export HF_LEROBOT_CALIBRATION="$PWD/calibration"
fi
cd "$LEROBOT_DIR"
uv run --locked --extra feetech python - <<'PY'
import os
from lerobot.robots.so_follower import SO101Follower, SO101FollowerConfig
from lerobot.teleoperators.so_leader import SO101Leader, SO101LeaderConfig

follower = SO101Follower(SO101FollowerConfig(
    id=os.environ["FOLLOWER_ID"], port=os.environ["FOLLOWER_PORT"], cameras={}
))
leader = SO101Leader(SO101LeaderConfig(
    id=os.environ["LEADER_ID"], port=os.environ["LEADER_PORT"]
))
for name, arm in (("Follower", follower), ("Leader", leader)):
    print(name, arm.calibration_fpath, len(arm.calibration), "motors")
    if len(arm.calibration) != 6:
        raise RuntimeError(f"{name}: calibration data must have six motors")
print("Calibration loading: OK (no USB connection)")
PY
```

読み込みが成功しても、**実際のモーター設定との一致や実機の安全性は未確認**です。LeRobotのバージョンによってはPython APIや追加依存関係が異なることがあります。

### ほかの校正データを使う場合

別のアームでは`USE_TEMPLATE_CALIBRATION=false`のままにします。LeRobot既定の保存先または別途指定した`HF_LEROBOT_CALIBRATION`を使用してください。後者の指定先は`robots/`と`teleoperators/`を含む親ディレクトリです。

### 新しく校正する必要がある場合

初めて組み立てた機体、モーター交換後、校正ファイルが欠落している場合、位置異常がある場合には校正が必要となることがあります。元のJSONをバックアップし、管理者と相談して[LeRobot公式SO-101ガイド](https://huggingface.co/docs/lerobot/so101)に沿って`lerobot-calibrate`を実行してください。`lerobot-setup-motors`は日常的な校正コマンドではありません。
