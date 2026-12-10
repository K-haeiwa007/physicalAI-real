# 09. GitHubテンプレートの利用と個人リポジトリでの開発

## 基本方針

研究室の [`m-ochilab/so101-lab-template`](https://github.com/m-ochilab/so101-lab-template) は**配布・共有用のテンプレート**です。研究室メンバーは、ここから**自分のGitHubに独立したリポジトリを作成し、個人のリポジトリで開発**します。

```text
m-ochilab/so101-lab-template（共通テンプレート）
    ↓ GitHub: Use this template
YOUR_GITHUB_USERNAME/so101-lab-template（個人のGitHub）
    ↓ 手元PCからSSHでciceroへ接続、その中でgit clone
cicero：~/so101-lab-template/（SSH先へ保存）
    ↓ SSHで変更・非実機テスト・git commit・git push
YOUR_GITHUB_USERNAME/so101-lab-template（個人のGitHubに反映）
    ↓ 実機を使う日だけcicero本体でLinuxにログイン
USBと校正を現物で確認 → ロボット操作
```

**「Use this template」と「git clone」は違う操作です。** 前者はGitHub上に自分専用のリポジトリを作る操作、後者はそのリポジトリをLinuxに取得する操作です。`git clone`だけでは自分のGitHubに新しいリポジトリは作られません。

## 1. [GitHubのブラウザ] 自分のリポジトリを作成

1. [研究室テンプレート](https://github.com/m-ochilab/so101-lab-template)を開く。
2. `Use this template` → `Create a new repository`を選択。
3. `Owner`は自分のGitHubアカウントを選択。
4. `Repository name`を決める（以下の例では`so101-lab-template`）。
5. **Private**を選択。研究室の実機専用キャリブレーションJSONを含むため、公開の可否は機材管理者に確認する。
6. `Create repository`を押して作成。

この操作は元のリポジトリのファイルをもとに、**個人用の独立リポジトリ**を作ります。元テンプレートのGitの変更履歴や、その後の更新を自動で引き継ぐ仕組みではありません。

## 2. [自分のPC] ciceroへSSH接続

接続例：

```bash
ssh -J cicero -p 10022 k-uryu@133.37.60.61
```

これはpythagorasへの接続実績例です。利用者は許可されたアカウント・接続先を使ってください。**SSH後は接続先Linuxでコマンドが実行されます。** 実機操作は現地の監視者と電源遮断手段を確保した場合のみ許可します。[接続ガイド](11_pythagoras_ssh.md)

## 3. [手元PCからSSH中] cicero上へClone

```bash
cd ~
git clone https://github.com/YOUR_GITHUB_USERNAME/so101-lab-template.git
cd ~/so101-lab-template

git remote -v
```

`YOUR_GITHUB_USERNAME`を実際のGitHubユーザー名に変更してください。リポジトリ名が異なる場合は、URL・フォルダ名を変更してください。PrivateリポジトリのCloneには、適切な認証（GitHub CLIやSSH鍵など）が必要です。

表示される`origin`が**自分のリポジトリ**になっていることを確認してください。**Clone先はMacではなく、SSH接続先の`cicero`にある`~/so101-lab-template`です。**

### Linuxに同名のフォルダが既にある場合

`git clone`は同名フォルダが存在すると失敗します。既存の研究室リポジトリを削除するのではなく、別のフォルダ名にCloneしてください。

```bash
cd ~
git clone https://github.com/YOUR_GITHUB_USERNAME/so101-lab-template.git so101-personal
cd ~/so101-personal
git remote -v
```

この場合、READMEの以後の`cd ~/so101-lab-template`は`cd ~/so101-personal`に読み替えます。テンプレートの`so101.sh`自体は**どこにCloneしても自分の親ディレクトリを判定する**構成です。

## 4. [手元PCからSSH中] 個人のプログラムを修正

テンプレートの`scripts/`、`docs/`、`README.md`を自由に編集します。研究用の新しいスクリプトも個人リポジトリに追加できます。

```bash
cd ~/so101-lab-template
git status --short
git diff
```

実機を動かさずに行える基本テスト：

```bash
bash -n scripts/so101.sh
python -m unittest discover -s tests -v
```

**校正JSONは特定の物理機体ペア専用**です。自分のGitHubへのコピーにも含まれていますが、`.env`の`USE_TEMPLATE_CALIBRATION`はデフォルトで`false`なので自動適用されません。別の機体にそのまま使わず、USB機器と校正値を確認してください。

## 5. [手元PCからSSH中] 自分のGitHubへPush

```bash
cd ~/so101-lab-template

git remote get-url origin
git status --short
git diff

git add README.md scripts/ docs/
git diff --cached --stat

git commit -m "Customize SO101 workflow"
git push origin main
```

実際に変更したファイルだけを`git add`してください。GitHub側のブランチ保護などで`main`に直接Pushできない場合は、ブランチを作成してPull Requestを使用します。

```bash
git switch -c feature/so101-improvements
git push -u origin feature/so101-improvements
```

**Push先が`m-ochilab`の共通テンプレートになっていないか**、事前に`git remote get-url origin`で必ず確認してください。

## 6. [cicero本体の前] ロボットを使うとき

実機がUSB接続されたLinux（例：pythagoras）で操作します。MacからSSHで操作する場合も、**機体の現地監視・USBと校正の一致・電源遮断手段**を必ず確認してください。

```bash
hostname
whoami
cd ~/so101-lab-template
ls -l /dev/serial/by-id/ 2>/dev/null
bash scripts/so101.sh check
bash scripts/so101.sh teleop
```

USBケーブルとLeader/Followerの物理的対応、校正値と実機の一致、周辺の安全を目視確認してから、担当者が監視できる状態で`bash scripts/so101.sh teleop --execute`を実行します。

**7. 2回目以降の開発**：普段は自分のPCからSSHで`cicero`に接続し、作業を継続します。

```bash
cd ~/so101-lab-template
git remote get-url origin
git status --short
git pull --ff-only origin main
```

未コミットの変更がある場合は、先に確認してください。個人のGitHubからの取得であり、研究室の共通テンプレートの更新は自動で反映されません。

## 8. 共通テンプレートへの改善提案

共通テンプレートに修正を還元したい場合は、機材管理者や研究室メンバーと相談し、共有すべき変更だけを別途レビュー・反映してください。個人のデータセット、秘密情報、各PCの`.env`を研究室の共通リポジトリに追加しないでください。

## GitHubに載せないもの

- `.env`（各PCのローカル設定）
- 撮影データ、動画、Parquet、収録したデータセット
- トークン、秘密情報、個人情報
- 管理者の承認を得ていない機材・校正・運用情報

研究室配布用の`calibration/`に既に含まれる2つのJSONも**機体固有のデータ**です。個人のコピーをPublicに変更する場合は、事前に研究室の公開方針を確認してください。
