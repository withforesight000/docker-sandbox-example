# Docker Sandbox troubleshooting

日本語版: [troubleshooting.ja.md](troubleshooting.ja.md)

See the [README](../README.md) for setup and the [configuration guide](configuration.md) for SSH, custom APIs, and updates.

## The plan succeeds, but the Sandbox fails to start

Use `sbx env plan` to check paths, permissions, kits, and the commands that run at creation. Verify Docker sign-in, VM startup, and MCP connectivity by opening the Sandbox. On macOS, `sbx ls` returned sign-in service error `-50` when run in a restricted environment. It succeeded from a shell with access to the macOS Keychain. [Docker's sign-in instructions](https://docs.docker.com/ai/sandboxes/install/#sign-in) · [Docker's environment file reference](https://docs.docker.com/ai/sandboxes/configuration/environment-files/)

List the Shell workload first under `kits:` when using `agent: shell` with both agent mixins. On macOS with `sbx v0.54.1`, reopening an existing Sandbox without the workload entry returned a `resolve kits` error. [Docker's v3 kit settings](https://docs.docker.com/ai/sandboxes/configuration/environment-files/#add-v3-kits)

## Codex cannot write config.toml or register MCP

If the startup log shows `touch: cannot touch '/home/agent/.codex/config.toml': Permission denied`, compare the Sandbox user's UID with the file's owner. `sbx cp` preserves the host file's owner and mode, so a UID mismatch can prevent `agent` from writing the file. [sbx cp reference](https://docs.docker.com/reference/cli/sbx/cp/)

```sh
sbx exec -u agent my-sandbox sh -c \
  'id -u; stat -c "%u:%g %a %n" "$HOME/.codex/config.toml"; test -w "$HOME/.codex/config.toml"'
sbx exec my-sandbox cat /var/log/sbx-kit-startup.log
sbx exec my-sandbox codex mcp list
```

Apply the configuration as `agent`. If an older file copied by `sbx cp` has a different owner, restore ownership to `agent`, then stop and reopen the Sandbox. Check for `mcp-gateway` in `codex mcp list`. To verify the connection, send `initialize` and `tools/list` from an MCP client. [MCP transport specification](https://modelcontextprotocol.io/specification/2025-03-26/basic/transports)

## mise is installed, but tool downloads fail

`mise --version` checks for the executable. `mise install` needs network access to the project's tool distribution hosts. Adding the official mise kit to an existing Sandbox prompted for access to the GitHub API and release hosts. Run `sbx kit add` interactively to review such prompts. For other download failures, use `sbx policy log` to identify blocked hosts and check your organization's permitted destinations. [Docker's mise kit](https://hub.docker.com/r/sbx/mise) · [Kit permissions](https://docs.docker.com/ai/sandboxes/customize/use-kits/#runtime-access-and-instructions)

If `mise install` fails during creation, check network access and [rerun provisioning](configuration.md#apply-configuration-changes-to-an-existing-sandbox). `postCreate` runs when Docker creates the Sandbox. [Docker's lifecycle reference](https://docs.docker.com/ai/sandboxes/configuration/environment-files/#lifecycle)

## Authentication works on the host, but fails in the Sandbox

| Symptom | What to check |
|---|---|
| `gh` is installed and the GitHub API returns `401` | Run `gh auth status --hostname github.com` on the host and `gh api user --silent` inside the Sandbox. The command in `secrets.github.command` runs on the host. Check that `gh` is on the `PATH` available to `sbx`. |
| A custom API returns `401` | Check that the placeholder under `env:` matches `--placeholder` and that the API hostname matches `--host`. For Claude Code, check whether the gateway expects `ANTHROPIC_AUTH_TOKEN` for Bearer authentication or `ANTHROPIC_API_KEY` for `x-api-key`. |
| The custom API works in the CLI and fails in ChatGPT Desktop | Check the environment in the `sbx env run` or `sbx run -e` session and in the SSH session that launches Codex. The SSH session has its own environment. The configuration guide uses `test -n` to check whether a variable is set without printing its value. |

For a work environment, choose the GitHub account, token permissions, and proxy destinations before configuring authentication. `bindings` approvals apply across the host. In this example, the values and commands under `secrets:` are scoped by Sandbox name. [Docker credentials and bindings](https://docs.docker.com/ai/sandboxes/configuration/credentials/) · [Environment file variables](https://docs.docker.com/ai/sandboxes/configuration/environment-files/#parameterize-an-environment) · [SSH environment variables](https://docs.docker.com/ai/sandboxes/integrations/#environment-variables)

### The .sbx hostname is absent from the SSH list

`sbx setup ssh` uses OpenSSH `Match` rules, so ChatGPT Desktop may omit the Sandbox name from its suggestions. Check for `proxycommand` in `ssh -G my-sandbox.sbx`, then enter the full hostname in the app. The connection uses a Unix-domain socket on the host, so you can leave TCP port 22 unpublished. [How Docker's SSH connections work](https://docs.docker.com/ai/sandboxes/integrations/#how-ssh-connections-work)

## Skills added on the host do not appear

Run `sbx skills import` to update the shared store from host directories such as `~/.agents/skills`. Check the store with `sbx skills ls`, then reopen the Sandbox and the agent. This example uses `skills: readonly`. Sandboxes on the same host can share the store, so check which skills you import when you use the host for both work and personal projects. [Docker's shared skills reference](https://docs.docker.com/ai/sandboxes/workflows/agent-skills/#import-skills-from-the-host)

## Package downloads or kernel tests fail in containers

If APT fails while building a Debian Molecule image, run `sbx policy log my-sandbox` on the host. If the log shows a block for `deb.debian.org:80`, you can allow it for this Sandbox.

```sh
sbx policy allow network --sandbox my-sandbox deb.debian.org:80
```

If `ip6tnl` returns `Unknown device type` in Molecule's `default` scenario, check `CONFIG_IPV6_TUNNEL` in `/proc/config.gz` inside the Sandbox. In testing on a macOS host, Sandbox kernel `7.0.14` had this option disabled. It also had `CONFIG_NFT_LOG` and `CONFIG_NFT_LIMIT` disabled. Docker containers share the Sandbox kernel. Run tests that need these features on a Linux kernel that provides them.

## Move the configuration to another host

1. Set `workspace:` to the starting directory. List repositories under `additionalWorkspaces` and set `readOnly` explicitly.
2. Run `sbx env plan` to check paths and permissions. If you moved the environment file, update relative paths from its new location. A repository with no explicit mount target appears at the same absolute path as on the host.
3. Start the new Sandbox and check its tools and credentials with `mise --version`, `mise exec -- true`, `gh api user --silent`, and `codex mcp list`.
4. Before recreating a Sandbox for mount or kit changes, save any configuration and conversation history that lives inside it. Edits to files on the host persist after you remove the Sandbox. [Docker's workspace storage](https://docs.docker.com/ai/sandboxes/architecture/#workspace-storage)
