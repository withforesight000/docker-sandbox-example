# ChatGPT Desktop, custom APIs, and configuration updates

日本語版: [configuration.ja.md](configuration.ja.md)

See the [README](../README.md) for the first launch. For startup or authentication errors, see [Troubleshooting](troubleshooting.md).

## Connect from ChatGPT Desktop

1. If the Sandbox does not exist yet, finish the [host setup](../README.md), then run `sbx env create ./sbxenv.yaml` from the repository root on the host.
2. Run `sbx setup ssh` to prepare the host's SSH configuration.
3. Run `ssh my-sandbox.sbx 'command -v codex'` to check that Codex is available in the Sandbox.
4. In ChatGPT Desktop, open **Settings → Connections** and add an SSH connection to `my-sandbox.sbx`.
5. Run `ssh my-sandbox.sbx pwd` on the host to get the workspace path. Select that path in ChatGPT Desktop. To work in an additional mount, select the path where the repository appears inside the Sandbox. [Docker's ChatGPT Desktop instructions](https://docs.docker.com/ai/sandboxes/integrations/chatgpt/)

## Use Git over SSH from the Sandbox

The [Git SSH kit](../kits/git-ssh/spec.yaml) uses the host's SSH agent for GitHub authentication. On the host, run `ssh-add -l` and check that your GitHub key is listed. If the SSH agent is not running, run `eval "$(ssh-agent -s)"` in the terminal where you will create the Sandbox, then pass the path to your GitHub private key to `ssh-add`. [Docker's SSH agent settings](https://docs.docker.com/ai/sandboxes/configuration/settings/#sshagentsocketpath)

From inside the Sandbox, run `git ls-remote git@github.com:OWNER/REPOSITORY.git HEAD` to check read access. Replace `OWNER/REPOSITORY` with a repository you can access. If you do not need Git over SSH, remove `./kits/git-ssh` from `kits:` in `sbxenv.yaml` before creating the Sandbox.

The SSH client handles host key prompts. If one appears during a Git operation, GitHub publishes the fingerprints you can use to check it. [GitHub's SSH host key fingerprints](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/githubs-ssh-key-fingerprints)

## Connect to a custom API

Both agents can use custom APIs in the same Sandbox. Codex needs an OpenAI Responses API endpoint. Claude Code needs an Anthropic Messages API endpoint. The examples use separate HTTPS hosts and bearer credentials. Replace the hostnames and model IDs with the values from your providers.

### Configure the clients

For Codex, uncomment the example in [provision/config.toml](../provision/config.toml). Set `base_url` and `model` for your provider. Codex reads its bearer credential from the variable named by `env_key`, which is `CUSTOM_API_KEY` in the example. The provisioning script applies this TOML to every new Sandbox created from this checkout. To also create Sandboxes with the standard Codex provider, keep a separate checkout with the example commented out. [Codex configuration reference](https://learn.chatgpt.com/docs/config-file/config-reference)

For Claude Code, set `ANTHROPIC_BASE_URL` to the gateway's base URL and `ANTHROPIC_MODEL` to the model ID. Claude Code appends `/v1/messages` to the base URL when sending a message. The example uses `ANTHROPIC_AUTH_TOKEN` for an `Authorization: Bearer` header. If your gateway expects an `x-api-key` header, use `ANTHROPIC_API_KEY` in place of `ANTHROPIC_AUTH_TOKEN` in both `--env` and `env:` below. [Connect Claude Code to a gateway](https://code.claude.com/docs/en/llm-gateway-connect) · [Claude Code environment variables](https://code.claude.com/docs/en/env-vars)

### Register the credentials

Run these commands on the host and enter each credential when prompted. `--host` limits replacement of the placeholder in request headers to that hostname. The real credential stays in the host's secret store. [Docker's custom secret reference](https://docs.docker.com/ai/sandboxes/configuration/credentials/#custom-secrets)

```sh
sbx secret set-custom --sandbox my-sandbox-custom \
  --host codex-api.example.com --env CUSTOM_API_KEY \
  --placeholder 'secrets.CUSTOM_API_KEY'
sbx secret set-custom --sandbox my-sandbox-custom \
  --host claude-api.example.com --env ANTHROPIC_AUTH_TOKEN \
  --placeholder 'secrets.CLAUDE_GATEWAY_TOKEN'
```

Create `sbxenv.custom.yaml` next to `sbxenv.yaml`. Git ignores this local file. If only one agent uses a custom API, add just its configuration and credential.

```yaml
schemaVersion: "1"
name: my-sandbox-custom
env:
  CUSTOM_API_KEY: "secrets.CUSTOM_API_KEY"
  ANTHROPIC_BASE_URL: "https://claude-api.example.com"
  ANTHROPIC_AUTH_TOKEN: "secrets.CLAUDE_GATEWAY_TOKEN"
  ANTHROPIC_MODEL: "your-claude-model-id"
```

### Start the custom API Sandbox

From the repository root, pass both files in this order. The second file adds the environment variables and sets the Sandbox name. If network policy blocks an endpoint, add an allow rule scoped to this Sandbox after creation. Use your endpoint's hostname and port. [Docker's environment file reference](https://docs.docker.com/ai/sandboxes/configuration/environment-files/) · [Docker's local network rules](https://docs.docker.com/ai/governance/local/network-rules/)

```sh
sbx env plan ./sbxenv.yaml ./sbxenv.custom.yaml
sbx env create ./sbxenv.yaml ./sbxenv.custom.yaml
sbx policy allow network --sandbox my-sandbox-custom codex-api.example.com:443
sbx policy allow network --sandbox my-sandbox-custom claude-api.example.com:443
```

Open a separate terminal for each agent you want to use. Send a short prompt to check its model connection.

```sh
sbx env exec -it ./sbxenv.yaml ./sbxenv.custom.yaml -- codex
sbx env exec -it ./sbxenv.yaml ./sbxenv.custom.yaml -- claude
```

For Codex in ChatGPT Desktop, use the SSH host `my-sandbox-custom.sbx`. From the host, `ssh my-sandbox-custom.sbx 'test -n "${CUSTOM_API_KEY:-}"'` checks whether the placeholder is available over SSH without printing it.

## Apply configuration changes to an existing Sandbox

- After editing Codex's TOML file or the shared tool list, rerun the setup from the repository root, then reopen Codex. Values in `provision/config.toml` are applied to the existing configuration. Commenting out an entry leaves the value that was already applied.

  ```sh
  sh provision/apply.sh my-sandbox
  ```

- For changes to mounts, kits, or credentials declared in the environment file, review `sbx env plan` and apply the changes to a new Sandbox. Use `sbx env create --name new-sandbox ./sbxenv.yaml` to keep the current Sandbox available. Register any Sandbox-scoped credentials under the new name. [Docker's environment update rules](https://docs.docker.com/ai/sandboxes/configuration/environment-files/#update-an-environment)
