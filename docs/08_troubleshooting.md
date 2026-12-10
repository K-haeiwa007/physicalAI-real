# 08. よくある問題

## 1. `/dev/ttyACM0` が見つからない

- USB・モーター電源・PCを確認
- `ls -l /dev/ttyACM*` で現在のデバイスを確認
- `udevadm info --query=property --name=/dev/ttyACM0` で識別番号を確認
- Leader/Followerが入れ替わっていないか確認
- Macでは `/dev/cu.usbmodem*` が使われる場合があります

**対処**：`.env` を実際のポートに修正します。再生コマンドをむやみに再試行しないでください。

## 2. `Permission denied`

- `ls -l /dev/ttyACM*` と `groups` で操作権限を確認
- Linuxでは `dialout` などのグループが関係する場合があります
- 管理者へ相談し、必要ならログインし直す

## 3. `Device or resource busy` / `PermissionError` / 通信失敗

- 別の `lerobot-*` プロセスがポートを使用中でないか調べる
- `lsof /dev/ttyACM0` などで占有を確認する（`lsof` がある場合）
- まず制御セッションを安全に終了し、切断状態を確認する
- 無関係なプロセスをまとめて強制終了しない

## 4. モーターID 6（グリッパ）が応答しない

過去の研究実験で一時的に確認された事象です。電源・ケーブル・モーターID・キャリブレーションを確認してください。

`SKIP_MOTOR_CHECK=true` は一部の事前確認を省略するだけです。モーター6を修理しないまま把持やグリッパ開閉の再生を行わないでください。

## 5. Leaderの動きにFollowerが追従しない

- `teleop --execute` で実際に制御プログラムを起動しているか
- LeRobotを**アームがつながっているPC上**で実行しているか
- LeaderとFollowerのポートが逆ではないか
- モーター電源が入っているか
- 使用した `id` がキャリブレーションと一致しているか

## 6. `lerobot-record` / `lerobot-replay` でImportError

既存プロジェクトのREADMEでは、`dataset` extraが不足するとこれらのコマンドが使えない場合があると記載されていました。

```bash
cd ~/so101-grounding-dino-grasp
uv sync --locked --extra dataset
```

研究室の共有環境を変更する前に、作業担当者と既存の `uv.lock` / `git status` を確認してください。

## 7. 記録先が既に存在する

意図しない上書きを防ぐため、本テンプレートは既存の `DATASET_ROOT` には収録しません。

`.env` の `DATASET_REPO_ID` と `DATASET_ROOT` を新しい名前に変更し、再実行してください。削除や再開（resume）はデータを確認してから個別に判断します。

## 8. 3台のカメラで1台だけ映らない

USB帯域、給電、カメラ番号、同一USBコントローラへの集中が候補です。[カメラの切り分け手順](07_cameras_usb.md)を参照してください。

## 9. `play-pose` で「Unsafe position jump」が表示される

現在のFollower姿勢と保存先姿勢との差が上限（既定12単位）を超えています。**自動移動はまだ開始していません。** 校正と目標姿勢を確認してから、Leader遠隔操作などで安全な初期姿勢へ近づけてください。上限を無闇に大きくしないでください。

`Preset not found` は `.env` の `POSE_OUTPUT` と `--name` の不一致です。`Delta primitives cannot be played as poses` は `save-delta` の結果を絶対姿勢として再生しようとしていることを意味します。

## 10. `cv2` が見つからない / カメラ診断が動かない

スクリプトをLeRobot環境のPythonから実行してください。`uv run` が使う仮想環境にOpenCVが含まれているか確認します。

```bash
cd ~/so101-grounding-dino-grasp
uv run python -c "import cv2; print(cv2.__version__)"
```

## 11. `lerobot.research` に関係するImportError

このテンプレートの姿勢保存・カメラ診断は `lerobot.research.*` を読み込みません。元の研究用スクリプトを誤って実行していないか、コマンドに **このテンプレートの `scripts/` の絶対パス** が表示されているか確認してください。

## 12. 再生直後に大きく動く

すぐに安全を確保し、操作を中断します。**記録時の初期姿勢と現在姿勢の差**、対象物配置、誤ったデータセット/エピソード指定などを確認します。

## 13. GitHub上では動くはずなのに研究室PCで動かない

GitHubにあるコードがそのままアームを動かすわけではありません。実機にUSBで接続されたPCで、適切な環境、権限、電源、キャリブレーションが必要です。

## 14. Macからpythagorasへは接続できるのに実行できない

Macからの接続例：

```bash
ssh -J cicero -p 10022 k-uryu@133.37.60.61
```

- `hostname`が`pythagoras`であること、`~/so101-lab-template`が存在することを確認してください。
- `git clone`が`could not read Username for 'https://github.com'`で失敗する場合は、**pythagoras側にPrivate GitHubリポジトリを読む認証がない**状態です。SSHが壊れたわけではありません。GitHubの認証設定を確認し、アクセストークンをコマンドに直書きしないでください。
- Macからディレクトリを`tar -cf - .`で転送すると、`._*`のAppleDoubleファイルが含まれ、Linux側のGitが`._pack-....idx is too small`と表示する場合があります。Macから転送するときは`git archive`などで**Git管理対象のコードのみ**を転送します。既に転送済みの場合は、対象を確認してからMac特有の`._*`ファイルだけを処理してください。
- `check`で`serial mismatch`が表示された場合、**終了コードが成功でも実機操作を開始しない**でください。2026-11-21のpythagorasでは`/dev/ttyACM0`がLeaderのシリアル番号、`/dev/ttyACM1`がFollowerのシリアル番号を報告し、`.env`の役割設定と食い違っていました。
- リーダー・フォロワーのUSBポートは`ls -l /dev/serial/by-id/`で確認し、現地で物理機体と照合してください。確認できるまでは`--execute`を使用しません。

詳細は[Macからpythagorasへの接続](11_pythagoras_ssh.md)。

---

調査するときは、以下をメモすると原因がわかりやすくなります。

```text
実行日時：
実行したPC（hostname）：
実行コマンド：
USBポートと識別番号：
使用したLeRobotのGitブランチ・コミット：
表示されたエラー全文：
実際に起きた現象：
その時点でのモーター電源とカメラの接続状態：
```

この情報は公開リポジトリへ投稿する前に、個人情報や機密情報が含まれていないか確認してください。
