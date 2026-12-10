# 07. USBカメラ・帯域問題

**実行場所：** MacからSSHで`pythagoras`など、USBカメラが接続されたLinux PCに入れば、設定・プレビュー・カメラ診断のコマンドを実行できます。**カメラを開く`--execute`では、接続先PCの番号やアクセス権を先に確認**してください。アームを動かす操作は別途現地監視が必要です。[接続ガイド](11_pythagoras_ssh.md)


過去にMacで3台のカメラを同時に使う際、1台のフレーム取得に失敗した事例がありました。原因を判別するため、**先にアームを動かさずカメラだけで検証**します。

## 過去のカメラ番号（固定値ではない）

| 役割 | 過去のMac側の番号 |
|---|---|
| wrist | 0 |
| side | 1 |
| overhead | 2 |

Linuxでは番号も接続順も変わり得ます。`/dev/video*` の存在とUSBツリーを確認します。

```bash
lsusb -t
ls -l /dev/video*
```

## テンプレート内のカメラスキャン

```bash
bash scripts/so101.sh cameras
bash scripts/so101.sh cameras --execute
```

実装ファイル：`scripts/scan_cameras.py`。0～4番を順番に開き、`results/camera_scan/` に画像・`camera_scan.csv` を保存します。`--execute` がなければカメラに接続しません。前の記録・プレビュー処理がカメラを占有していないことを確認します。

## 同時取得の診断

```bash
bash scripts/so101.sh diagnose-cameras --indexes 0,1,2
bash scripts/so101.sh diagnose-cameras --indexes 0,1,2 --execute
```

実装ファイル：`scripts/diagnose_so101_opencv_multi_camera.py`。例では 320×240 / 10 FPS / 約5秒間の並列取得を行い、`results/camera_diagnostics/multi_camera_diagnosis.json` に各カメラの開閉結果・成功/失敗フレーム数を保存します。**指定番号が実際に対応するカメラであることを先に確認**してください。

## 切り分け順序

1. 1台だけで正常取得できるか確認
2. USB接続が違うコントローラに分散しているか確認（`lsusb -t`）
3. 2台同時で試す
4. 3台同時で解像度・FPSを落として試す
5. 必要に応じ給電可能なUSBハブ、ケーブル品質、バックエンドを確認

`frames_ok` が0になっただけでUSB帯域が原因とは断定できません。カメラ番号違い、アクセス権、他プロセスとの競合、ドライバ・給電などを順番に調べます。

## 出典

- [元のカメラスキャン](https://github.com/k-uryu224/so101-grounding-dino-grasp/blob/grounding-dino-linux/scripts/scan_cameras.py)
- [元の同時カメラ診断](https://github.com/k-uryu224/so101-grounding-dino-grasp/blob/grounding-dino-linux/scripts/diagnose_so101_opencv_multi_camera.py)

テンプレート内の両実装は研究用のcamera utilityに依存しない、コンパクトな独立版です。
