# ChatGPT Desktop・カスタム API・設定の更新

English: [configuration.md](configuration.md)

初回の起動手順は [README](../README.ja.md) にあります。起動や認証でエラーが出た場合は [トラブルシューティング](troubleshooting.ja.md) を参照してください。

## ChatGPT Desktop から接続する

1. Sandbox がまだなければ、[README の初回セットアップ](../README.ja.md)を済ませ、ホストでこのリポジトリのルートに移動し、`sbx env create ./sbxenv.yaml` を実行します。
2. `sbx setup ssh` を実行して、ホストの SSH 設定を準備します。
3. `ssh my-sandbox.sbx 'command -v codex'` を実行し、Sandbox 内の Codex が見つかることを確認します。
4. ChatGPT Desktop の **設定 → 接続** で SSH 接続を手動追加し、ホスト名に `my-sandbox.sbx` を指定します。
5. 作業用ディレクトリのパスは、ホストで `ssh my-sandbox.sbx pwd` を実行して確認します。ChatGPT Desktop のフォルダ選択でそのパスを指定します。追加マウントを使う場合は、対象のリポジトリが Sandbox 内で見えるパスを指定します。[Docker の ChatGPT Desktop 接続手順](https://docs.docker.com/ai/sandboxes/integrations/chatgpt/)

## Sandbox 内から Git に SSH で接続する

[Git SSH kit](../kits/git-ssh/spec.yaml) は、GitHub への SSH 認証にホストの SSH agent を使います。ホストで `ssh-add -l` を実行し、GitHub 用の鍵が表示されることを確認します。SSH agent が動いていない場合は、Sandbox を作成するターミナルで `eval "$(ssh-agent -s)"` を実行し、`ssh-add` に GitHub 用の秘密鍵ファイルを指定します。[Docker の SSH agent 設定](https://docs.docker.com/ai/sandboxes/configuration/settings/#sshagentsocketpath)

Sandbox 内から `git ls-remote git@github.com:OWNER/REPOSITORY.git HEAD` を実行すると、読み取りを確認できます。`OWNER/REPOSITORY` はアクセス権のあるリポジトリに置き換えます。SSH を使わずに Sandbox を作る場合は、`sbxenv.yaml` の `kits:` から `./kits/git-ssh` の行を外します。

ホスト鍵の確認は SSH クライアントに任せます。Git の操作中に確認を求められた場合は、GitHub が公開しているフィンガープリントを参照できます。[GitHub の SSH ホスト鍵フィンガープリント](https://docs.github.com/ja/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints)

## カスタム API に接続する

同じ Sandbox で Codex と Claude Code をそれぞれのカスタム API に接続できます。Codex には OpenAI Responses API、Claude Code には Anthropic Messages API と互換性のある接続先が必要です。以下では、別々の HTTPS ホストに Bearer 認証で接続します。ホスト名とモデル ID は利用するサービスの値に置き換えてください。

### クライアントを設定する

Codex では [provision/config.toml](../provision/config.toml) の記入例を有効にし、`base_url` と `model` を利用するサービスに合わせます。`env_key` は Bearer トークンを取得する環境変数で、例では `CUSTOM_API_KEY` を指定しています。この TOML は、このチェックアウトから Sandbox を作るたびに適用されます。標準の Codex プロバイダーで使う Sandbox も作る場合は、記入例をコメントのままにした別のチェックアウトを使います。[Codex の設定リファレンス](https://learn.chatgpt.com/docs/config-file/config-reference)

Claude Code では `ANTHROPIC_BASE_URL` にゲートウェイのベース URL を、`ANTHROPIC_MODEL` にモデル ID を指定します。メッセージを送る際は、Claude Code がベース URL に `/v1/messages` を付けます。例では `Authorization: Bearer` ヘッダーに対応する `ANTHROPIC_AUTH_TOKEN` を使います。ゲートウェイが `x-api-key` ヘッダーを求める場合は、下記の `--env` と `env:` の両方で `ANTHROPIC_API_KEY` に置き換えます。[Claude Code のゲートウェイ接続](https://code.claude.com/docs/en/llm-gateway-connect) · [Claude Code の環境変数](https://code.claude.com/docs/en/env-vars)

### 認証情報を登録する

ホストで次のコマンドを実行し、プロンプトが出たら認証情報を入力します。`--host` は、プロキシがリクエストヘッダーの代替値を実値に差し替えるホストを指定します。実値はホストのシークレットストアに保管します。[Docker のカスタムシークレット仕様](https://docs.docker.com/ai/sandboxes/configuration/credentials/#custom-secrets)

```sh
sbx secret set-custom --sandbox my-sandbox-custom \
  --host codex-api.example.com --env CUSTOM_API_KEY \
  --placeholder 'secrets.CUSTOM_API_KEY'
sbx secret set-custom --sandbox my-sandbox-custom \
  --host claude-api.example.com --env ANTHROPIC_AUTH_TOKEN \
  --placeholder 'secrets.CLAUDE_GATEWAY_TOKEN'
```

`sbxenv.yaml` と同じ場所に `sbxenv.custom.yaml` を作ります。このファイルは Git の追跡対象から除外しています。一方だけをカスタム API に接続する場合は、そのクライアントの設定とシークレットだけを追加します。

```yaml
schemaVersion: "1"
name: my-sandbox-custom
env:
  CUSTOM_API_KEY: "secrets.CUSTOM_API_KEY"
  ANTHROPIC_BASE_URL: "https://claude-api.example.com"
  ANTHROPIC_AUTH_TOKEN: "secrets.CLAUDE_GATEWAY_TOKEN"
  ANTHROPIC_MODEL: "your-claude-model-id"
```

### カスタム API 用の Sandbox を起動する

リポジトリのルートから、以下の順序で二つの設定ファイルを渡します。後ろのファイルで環境変数を追加し、Sandbox 名を指定します。ネットワークポリシーで通信が拒否された場合は、作成後にこの Sandbox に限って許可ルールを追加します。ホスト名とポートは実際のサービスに合わせます。[Docker の環境ファイル仕様](https://docs.docker.com/ai/sandboxes/configuration/environment-files/) · [Docker のネットワークルール](https://docs.docker.com/ai/governance/local/network-rules/)

```sh
sbx env plan ./sbxenv.yaml ./sbxenv.custom.yaml
sbx env create ./sbxenv.yaml ./sbxenv.custom.yaml
sbx policy allow network --sandbox my-sandbox-custom codex-api.example.com:443
sbx policy allow network --sandbox my-sandbox-custom claude-api.example.com:443
```

両方を使うときは、別々のターミナルで起動します。それぞれに短いプロンプトを送り、モデルへの接続を確認してください。

```sh
sbx env exec -it ./sbxenv.yaml ./sbxenv.custom.yaml -- codex
sbx env exec -it ./sbxenv.yaml ./sbxenv.custom.yaml -- claude
```

ChatGPT Desktop の Codex からは SSH ホスト `my-sandbox-custom.sbx` に接続します。ホストで `ssh my-sandbox-custom.sbx 'test -n "${CUSTOM_API_KEY:-}"'` を実行すると、値を表示せずに SSH 接続で代替値を参照できるか確認できます。

## 設定の変更を既存の Sandbox に反映する

- **Codex の TOML や共通ツールの一覧を編集した場合** は、このリポジトリのルートで作成時と同じ処理を実行し、Codex を開き直します。`provision/config.toml` に書いた項目を既存の設定に反映します。項目をコメントに戻す操作は、適用済みの値を削除しません。

  ```sh
  sh provision/apply.sh my-sandbox
  ```

- **マウント、kit、環境ファイルで宣言した認証情報を変更した場合** は、`sbx env plan` で確認し、新しい Sandbox に適用します。既存環境と並行して使う場合は、`sbx env create --name new-sandbox ./sbxenv.yaml` で作成します。認証情報を Sandbox 名に限定して登録した場合は、新しい名前で登録してください。[Docker の環境更新仕様](https://docs.docker.com/ai/sandboxes/configuration/environment-files/#update-an-environment)
