# ペン挿入待ちシーケンス

scripts/so101.sh pen-wait は、保存した待機姿勢への移動、グリッパー開放、カメラでのペン挿入待ちを行います。ペンを検出した時点で表示を出し、立てる動作には進みません。

## 事前準備

1. 実機を監視できる場所で、ペンを差し込める安全な待機姿勢をLeader操作で作ります。
2. その姿勢を保存します。既存の save-follower-pose を使えます。

```bash
bash scripts/so101.sh save-follower-pose --name pen_wait --execute
```

--execute は実機に接続します。アームの周囲を空け、電源をすぐ切れる状態で行ってください。POSE_OUTPUT のカタログに pen_wait が保存されます。

3. .envでカメラ番号、ペンを置く範囲（ROI）、グリッパー開位置を設定します。

```bash
PEN_CAMERA_INDEX=0
PEN_CAMERA_ROI=200,100,240,180
PEN_BACKGROUND="$HOME/so101-datasets/poses/pen-loading-empty.png"
PEN_OPEN_POSITION=...
```

PEN_OPEN_POSITIONは、使用中のアームで「開く」方向を確認してから0〜100の値を設定してください。値の向きを推測して入力しないでください。ROIはカメラ画像内でペンを置く範囲に合わせます。初回は bash scripts/so101.sh cameras --execute で利用するカメラ番号を確認します。

4. アームを pen_wait の姿勢にし、グリッパーを空にして開いた状態で背景画像を撮ります。

```bash
bash scripts/so101.sh pen-capture-background --execute
```

背景画像はGit管理外の PEN_BACKGROUND の場所に保存します。撮影中はROIに手やペンを入れず、照明とカメラの位置を固定してください。アームの待機姿勢やカメラ位置を変えた場合は背景を撮り直します。

## 実行

まずプレビューを確認します。

```bash
bash scripts/so101.sh pen-wait --name pen_wait
```

待機姿勢・ポート・カメラ・背景画像・開位置が正しいと確認し、現地監視者と電源遮断手段を確保したうえで実行します。

```bash
bash scripts/so101.sh pen-wait --name pen_wait --execute
```

アームは保存姿勢との初期関節差が既定の12度を超えると移動を拒否します。近い姿勢へ手動で移動してから再実行してください。待機後は背景との差分が4%以上の状態を10フレーム連続で検出すると「PEN PRESENCE DETECTED」と表示し、その姿勢を保ったまま停止待ちになります。終了にはCtrl+Cを使います。異常時はCtrl+Cだけに頼らず、モーター電源を遮断してください。

## 現時点の検出方式と限界

検出は、固定カメラROI内の空背景画像との差分です。これはペン専用の物体認識ではありません。手、影、照明変化、カメラのずれでも検出することがあります。ペンを置く位置を固定し、周囲の変化を減らしてから閾値を調整してください。最初は検出結果を画面で確かめる実験として扱います。ペン検出から自動で立てる動作へつなぐ処理は、この段階には含めていません。
