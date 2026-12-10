# 02. USBポートの確認

**実機とUSBケーブルの現物照合は、そのSO-101が置かれている場所で行います。** MacからSSHで接続した`pythagoras`などでもデバイス一覧を確認できますが、画面上の値だけで物理的なLeader/Followerを断定しないでください。[Macからpythagorasへの接続手順](11_pythagoras_ssh.md)も参照してください。

## なぜ毎回確認するのか

Linuxの `/dev/ttyACM0` / `/dev/ttyACM1` は**物理的に固定された名前ではありません**。ケーブルを抜き差しするとLeaderとFollowerが入れ替わる可能性があります。間違ったポートで再生を実行しないでください。

### 過去の研究室Linux記録

| 機器 | 過去のポート名 | USB識別番号 |
|---|---|---|
| Follower | `/dev/ttyACM0` | `5C4C128506` |
| Leader | `/dev/ttyACM1` | `5C4C127008` |

この表は過去の記録です。**2026-11-21のpythagorasでの診断では、現在のUSB割当は次のように表示されました**（物理的な機体との最終照合はまだ必要です）。

| pythagorasで検出されたポート | 検出したUSBシリアル番号 | 既存の役割設定と照らした用途 |
|---|---|---|
| `/dev/ttyACM0` | `5C4C127008` | Leaderのシリアル番号 |
| `/dev/ttyACM1` | `5C4C128506` | Followerのシリアル番号 |

一方、確認時の`.env`ではFollowerが`/dev/ttyACM0`、Leaderが`/dev/ttyACM1`になっており、**役割とUSBのシリアル番号が逆でした**。現地で機体と番号を確認してから設定を修正し、再度`bash scripts/so101.sh check`を実行してください。**警告が出ている間は`--execute`禁止**です。 `check`は警告が出ても終了コードが0になる場合があります。

## コマンド

```bash
ls -l /dev/ttyACM*
ls -l /dev/serial/by-id/
```

`/dev/serial/by-id/` が利用できれば、ポート番号より安定した名前を `.env` に設定できます。ただし、実際のシンボリックリンクの名称を確認してから使用してください。

識別番号の確認：

```bash
for port in /dev/ttyACM*; do
  echo "=== $port ==="
  udevadm info --query=property --name="$port" | grep -E 'ID_SERIAL_SHORT|ID_PATH'
done
```

LeRobotのポート検出コマンドもあります。

```bash
cd ~/so101-lab-template
source .env
cd "$LEROBOT_DIR"
uv run lerobot-find-port
```

この機能では画面の指示でケーブルを一時的に抜くことがあります。**機体が設置されたPCの前で、制御プログラムを停止した後**に実行してください。

### Macの場合

```bash
ls /dev/cu.usbmodem*
```

過去のMacではFollower=`/dev/cu.usbmodem5C4C1285061`、Leader=`/dev/cu.usbmodem5C4C1270081` でした。Linuxの `/dev/ttyACM*` と混同しないでください。

## このテンプレートでの診断

```bash
bash scripts/so101.sh check
```

USBポートの存在と、Linuxで取得可能な識別番号を表示します。識別番号が取得できない場合、実機操作前に人が確認してください。

## ポート権限

`Permission denied` が出たら、まず権限を確認します。

```bash
ls -l /dev/ttyACM*
groups
```

Linuxでは `dialout` グループが必要な場合があります。追加は研究室PC管理者に相談し、変更を適用するためにログインし直します。`sudo` による設定変更や `chmod 666` を、原因を確認せずに実施しないでください。
