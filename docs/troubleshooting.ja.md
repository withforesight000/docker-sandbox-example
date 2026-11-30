# Docker Sandbox 導入時のつまずきと確認手順

English: [troubleshooting.md](troubleshooting.md)

ホストでの起動、認証、共有設定を確認する手順です。基本の手順は [README](../README.ja.md)、設定例は [設定ガイド](configuration.ja.md) を参照してください。

## プレビューは成功するのに Sandbox を起動できない

`sbx env plan` はパス、権限、kit、作成時に実行するコマンドを確認するためのものです。Docker のログイン、VM の起動、MCP の接続は、実際に Sandbox を起動して確認します。Mac の制限付き実行環境では `sbx ls` がログインサービスのエラー `-50` を返しました。同じ Mac でも、キーチェーンにアクセスできる環境から実行すると `sbx ls` と Sandbox の起動が成功しました。[Docker のログイン手順](https://docs.docker.com/ai/sandboxes/install/#sign-in) · [Docker の環境設定ファイル仕様](https://docs.docker.com/ai/sandboxes/configuration/environment-files/)

`agent: shell` と二つのエージェント mixin を使う構成では、`kits:` の先頭に Shell workload も指定します。macOS ホストの `sbx v0.54.1` では workload の指定を省略すると、作成済みの Sandbox を開くときに `resolve kits` エラーが出ました。[Docker の v3 kit 設定](https://docs.docker.com/ai/sandboxes/configuration/environment-files/#add-v3-kits)

## `config.toml` に書き込めず、MCP が登録されない

起動ログに `touch: cannot touch '/home/agent/.codex/config.toml': Permission denied` が出たら、Sandbox 側のユーザー ID とファイルの所有者 ID を確認します。`sbx cp` はホスト側の所有者とモードを保持するため、ホストと Sandbox で UID が異なると `agent` が書き込めないことがあります。[`sbx cp` の所有者と権限の仕様](https://docs.docker.com/reference/cli/sbx/cp/)

```sh
sbx exec -u agent my-sandbox sh -c \
  'id -u; stat -c "%u:%g %a %n" "$HOME/.codex/config.toml"; test -w "$HOME/.codex/config.toml"'
sbx exec my-sandbox cat /var/log/sbx-kit-startup.log
sbx exec my-sandbox codex mcp list
```

設定の適用は `agent` として行います。移行前に `sbx cp` で配置した設定が残っている場合は、ファイルの所有者を `agent` に戻してから Sandbox を停止・再開します。`codex mcp list` の `mcp-gateway` で登録を確認できます。接続を確かめるには、MCP クライアントから `initialize` と `tools/list` を実行します。[MCP の通信仕様](https://modelcontextprotocol.io/specification/2025-03-26/basic/transports)

## `mise` はあるが、プロジェクトのツールを取得できない

`mise --version` は実行ファイルの確認です。`mise install` には、プロジェクトが指定するツールの配布元への通信が必要です。公式 mise kit を既存 Sandbox に追加した際は、GitHub API とリリースを配布するホストへの通信に承認が必要でした。`sbx kit add --no-input` はこの確認画面を出せずに止まるため、追加する権限を確認できるターミナルで実行します。別の配布元で失敗した場合は `sbx policy log` で拒否されたホストを調べ、仕事用の環境では組織の許可範囲を確認します。[Docker の mise kit](https://hub.docker.com/r/sbx/mise) · [Docker の kit と実行時の権限](https://docs.docker.com/ai/sandboxes/customize/use-kits/#runtime-access-and-instructions)

作成時の `mise install` が失敗した場合は、配布元への通信を確認し、[既存 Sandbox への設定反映手順](configuration.ja.md#設定の変更を既存の-sandbox-に反映する)を再実行します。`sbx env run` で作成済みの Sandbox に接続しても、`postCreate` は再実行されません。[Docker のライフサイクル仕様](https://docs.docker.com/ai/sandboxes/configuration/environment-files/#lifecycle)

## ホストでは認証できるのに、Sandbox では認証できない

| 状況 | 確認すること |
|---|---|
| `gh` はあるが GitHub API が `401` を返す | ホストで `gh auth status --hostname github.com` を確認します。Sandbox では `gh api user --silent` で認証を確認できます。`sbxenv.yaml` の `secrets.github.command` はホスト上で実行されます。`sbx` の実行環境で `gh` が `PATH` にあるか確認します。 |
| カスタム API が `401` を返す | `env:` の代替値が `--placeholder` と一致し、API のホスト名が `--host` と一致するか確認します。Claude Code では、接続先が Bearer 認証の `ANTHROPIC_AUTH_TOKEN` と `x-api-key` の `ANTHROPIC_API_KEY` のどちらを求めるか確認します。 |
| CLI ではカスタム API に接続できるが、ChatGPT Desktop では失敗する | `sbx env run` や `sbx run -e` の環境と、SSH が起動する Codex の環境を個別に確認します。SSH でホストの環境変数は転送されません。設定ガイドの `test -n` で、値を表示せずに変数の有無を確認できます。 |

仕事用の環境へ移す際は、使う GitHub アカウント、トークンの権限、プロキシがキーを送れる宛先を決めてから認証を設定します。`bindings` の承認はホスト全体に保存されます。`secrets:` の値や取得コマンドは、この設定では Sandbox 名で分かれます。[Docker の認証とバインディング](https://docs.docker.com/ai/sandboxes/configuration/credentials/) · [環境ファイルの変数展開](https://docs.docker.com/ai/sandboxes/configuration/environment-files/#parameterize-an-environment) · [SSH での環境変数](https://docs.docker.com/ai/sandboxes/integrations/#environment-variables)

### SSH のホスト候補に `.sbx` が表示されない

`sbx setup ssh` は OpenSSH の `Match` 設定を使うため、ChatGPT Desktop の候補一覧に Sandbox 名が表示されないことがあります。`ssh -G my-sandbox.sbx` の出力に `proxycommand` があるか確認し、アプリでは `.sbx` まで含めた名前を手動で追加します。ホスト上の Unix ドメインソケットを経由して接続するため、Sandbox の TCP 22番ポートを公開する必要はありません。[Docker の SSH 設定](https://docs.docker.com/ai/sandboxes/integrations/#how-ssh-connections-work)

## ホストで追加したスキルが見えない

ホストの `~/.agents/skills` などから `sbx skills import` で共有ストアを更新し、`sbx skills ls` で登録を確認してから Sandbox とエージェントを開き直します。この構成では `skills: readonly` を使用します。複数の Sandbox が同じストアを使うので、仕事用と個人用のスキルを同じホストで扱う場合は、取り込み対象と共有範囲を確認します。[Docker のスキル取り込みと共有仕様](https://docs.docker.com/ai/sandboxes/workflows/agent-skills/#import-skills-from-the-host)

## コンテナのパッケージ取得やカーネルテストが失敗するとき

Debian の Molecule イメージ作成時に APT が失敗する場合は、ホストで `sbx policy log my-sandbox` を実行します。`deb.debian.org:80` が拒否されていれば、対象の Sandbox に限って許可できます。

```sh
sbx policy allow network --sandbox my-sandbox deb.debian.org:80
```

Molecule の `default` で `ip6tnl` が `Unknown device type` を返す場合は、Sandbox 内の `/proc/config.gz` で `CONFIG_IPV6_TUNNEL` を確認します。macOS ホストで検証した Sandbox のカーネル `7.0.14` ではこの機能が無効でした。nftables のログやレート制限のテストに必要な `CONFIG_NFT_LOG` と `CONFIG_NFT_LIMIT` も無効でした。Docker コンテナは Sandbox のカーネルを共有するため、これらのテストには必要な機能を備えた Linux カーネルを使います。

## 別の開発環境に設定を移すとき

1. `workspace:` には作業開始用のディレクトリを指定します。個々のリポジトリは `additionalWorkspaces` に列挙し、`readOnly` を明示します。
2. `sbx env plan` でパスと権限を確認します。環境ファイルを別の階層に移した場合は、新しい位置を起点に相対パスを書き直します。マウント先を省略したリポジトリは、ホストと同じ絶対パスで見えます。
3. 新しい Sandbox で起動と認証を確認します。`mise --version`、`mise exec -- true`、`gh api user --silent`、`codex mcp list` は、リポジトリを編集せずに実行できます。
4. マウントや kit を変更して Sandbox を作り直す場合は、Sandbox 内だけにある設定や会話履歴を先に退避します。ホスト側への書き込みは、Sandbox を削除しても残ります。[Docker のワークスペースの仕組み](https://docs.docker.com/ai/sandboxes/architecture/#workspace-storage)
