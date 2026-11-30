# macOS・Linux で Codex と Claude Code を使う Docker Sandbox 構成例

English: [README.md](README.md)

一つのローカル Sandbox に Codex と Claude Code を入れ、必要に応じてホスト上の Git リポジトリを共有する構成例です。初期設定で共有するのは、このリポジトリ内の作業用ディレクトリ `workspace/` です。

## 1. ホストに Docker Sandboxes をインストールする

### macOS

Apple silicon 搭載の Mac と macOS 14 Sonoma 以降が必要です。Homebrew で `sbx` と GitHub CLI をインストールします。[Docker の macOS 向け手順](https://docs.docker.com/ai/sandboxes/install/#install-on-macos)

```sh
brew trust docker/tap
brew install docker/tap/sbx gh
```

### Linux（Ubuntu）

Docker が案内している対応環境は Ubuntu 24.04 以降の AMD64 または ARM64 です。ローカル Sandbox には KVM が必要です。KVM を利用できることと、実行するユーザーが `kvm` グループに属していることを確認してください。グループを追加した場合はログインし直します。[Docker の Linux 動作要件](https://docs.docker.com/ai/sandboxes/install/#linux)

Docker の APT リポジトリを追加し、`sbx` と GitHub CLI をインストールします。[Docker の Ubuntu 向け手順](https://docs.docker.com/ai/sandboxes/install/#install-on-ubuntu)

```sh
curl -fsSL https://get.docker.com | sudo REPO_ONLY=1 sh
sudo apt install docker-sbx gh git openssh-client
```

上の手順では、ホストに `sbx` と補助ツールを入れます。エージェントが使う Docker Engine は Sandbox 内で動きます。[Docker のインストール要件](https://docs.docker.com/ai/sandboxes/install/) · [Docker Engine の分離](https://docs.docker.com/ai/sandboxes/security/isolation/#docker-engine-isolation)

## 2. 認証とスキルを準備する

1. ホストで `sbx version` を実行し、`sbx login` で Docker にサインインします。[Docker のサインイン手順](https://docs.docker.com/ai/sandboxes/install/#sign-in)
2. Codex を ChatGPT アカウントで使う場合は、ホストで `sbx secret set openai --oauth` を実行します。OpenAI API キーを使う場合は `sbx secret set openai` で登録します。[Codex mixin の認証手順](https://hub.docker.com/r/sbx/codex-mixin)
3. Claude Code を Claude の契約で使う場合は、Sandbox の起動後に `claude` を開き、`/login` を実行します。Anthropic API キーを使う場合は、ホストで `sbx secret set anthropic` を実行します。kit が認証情報の利用承認を求めたら、サービスとドメインを確認します。[Claude Code mixin の認証手順](https://hub.docker.com/r/sbx/claude-mixin)
4. ホストで `gh auth status --hostname github.com` を実行します。未ログインの場合は `gh auth login --hostname github.com --web` でサインインします。Sandbox を作るとき、`sbx` がホストの `PATH` から `gh` を探し、認証情報を取得します。[Docker のシークレット取得コマンドの仕様](https://docs.docker.com/ai/sandboxes/configuration/credentials/#use-a-dynamic-secret-source)
5. ホストで `ssh-add -l` を実行し、GitHub 用の SSH 鍵が読み込まれていることを確認します。SSH agent の準備は[設定ガイド](docs/configuration.ja.md#sandbox-内から-git-に-ssh-で接続する)を参照してください。

ホストで使っているスキルがあれば、起動前に共有ストアへ取り込みます。この構成では、両方のエージェントが共有ストアを読み取り専用で使います。スキルを追加した場合は、取り込み後に Sandbox を再起動します。[Docker のスキル取り込み手順](https://docs.docker.com/ai/sandboxes/workflows/agent-skills/#import-skills-from-the-host)

```sh
sbx skills import --dry-run
sbx skills import
sbx skills ls
```

## 3. 共有するディレクトリを指定する

クローンしたこのリポジトリのルートで作業します。[sbxenv.yaml](sbxenv.yaml) の `additionalWorkspaces` には、読み書き可能な `../repoA` と読み取り専用の `../repoB` の例をコメントで記載しています。初期状態の `additionalWorkspaces: []` では追加マウントはありません。

別のリポジトリを共有するには、`additionalWorkspaces:` の右側にある `[]` を削除し、必要な項目のコメントを外してパスを書き換えます。相対パスの基準は `sbxenv.yaml` があるディレクトリです。マウント先を省略すると、Sandbox 内でもホストと同じ絶対パスで開けます。読み書き可能なマウントでの編集は、ホストのファイルに反映されます。[Docker の追加ワークスペース設定](https://docs.docker.com/ai/sandboxes/configuration/environment-files/#additionalworkspaces)

## 4. 起動してエージェントを選ぶ

このリポジトリのルートで次のコマンドを実行します。プレビューでマウントのパスと権限、ホスト上で実行される認証コマンドと `postCreate` を確認してから起動します。[Docker の環境ファイル仕様](https://docs.docker.com/ai/sandboxes/configuration/environment-files/)

```sh
sbx env plan ./sbxenv.yaml
sbx env run ./sbxenv.yaml
```

`my-sandbox` のシェルが `workspace/` で開きます。`codex` または `claude` を実行してください。初回作成時は、mise で `ast-grep`、`fd`、`jq`、`rg`、`yq` をインストールし、Codex の設定を適用します。ツールの一覧は [provision/mise-tools.toml](provision/mise-tools.toml) で変更できます。

### Codex と Claude Code を並行して使う

ホスト側でターミナルを二つ開き、どちらもこのリポジトリのルートに移動します。それぞれのターミナルで次のコマンドを一つずつ実行します。

```sh
sbx env exec -it ./sbxenv.yaml -- codex
sbx env exec -it ./sbxenv.yaml -- claude
```

同じリポジトリを同時に編集するなら、担当する Git worktree を分けます。作業ディレクトリを指定するには `sbx env exec -it -w "/path/to/repoA" ./sbxenv.yaml -- codex` のように `-w` を使います。[sbx env exec の仕様](https://docs.docker.com/reference/cli/sbx/env/exec/)

### Docker と GitHub の動作を確認する

Sandbox のシェルで実行します。

```sh
docker version
docker compose version
gh api user --silent
```

Compose ファイルがあるリポジトリをマウントした場合は、Sandbox 内でそのディレクトリに移動して `docker compose build` などを実行できます。`dockerd` と作成したコンテナは同じ Sandbox 内で動きます。[Docker Engine の分離](https://docs.docker.com/ai/sandboxes/security/isolation/#docker-engine-isolation)

### 停止と再開

| 操作 | ホストで実行するコマンド |
|---|---|
| 一覧と状態を見る | `sbx ls` |
| 停止する | `sbx stop my-sandbox` |
| シェルを開き直す | `sbx env run ./sbxenv.yaml` |

## 設定を追加する・起動で困ったとき

- [ChatGPT Desktop から SSH で接続する](docs/configuration.ja.md#chatgpt-desktop-から接続する)
- [Sandbox 内から Git に SSH で接続する](docs/configuration.ja.md#sandbox-内から-git-に-ssh-で接続する)
- [Codex と Claude Code をカスタム API に接続する](docs/configuration.ja.md#カスタム-api-に接続する)
- [既存の Sandbox に設定の変更を反映する](docs/configuration.ja.md#設定の変更を既存の-sandbox-に反映する)
- [起動・権限・認証のトラブルシューティング](docs/troubleshooting.ja.md)
