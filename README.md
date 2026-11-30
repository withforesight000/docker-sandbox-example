# Docker Sandbox example for Codex and Claude Code on macOS and Linux

日本語版: [README.ja.md](README.ja.md)

Run Codex and Claude Code in one local Sandbox and share Git repositories from the host as needed. The default workspace mount is this repository's `workspace/` directory.

## 1. Install Docker Sandboxes on the host

### macOS

Use an Apple silicon Mac with macOS 14 Sonoma or later. Install `sbx` and GitHub CLI with Homebrew. [Docker's macOS instructions](https://docs.docker.com/ai/sandboxes/install/#install-on-macos)

```sh
brew trust docker/tap
brew install docker/tap/sbx gh
```

### Linux (Ubuntu)

Docker supports Ubuntu 24.04 or later on AMD64 and ARM64. Local Sandboxes require KVM. Check that KVM is available and that your user belongs to the `kvm` group. Sign out and back in if you added your user to the group. [Docker's Linux requirements](https://docs.docker.com/ai/sandboxes/install/#linux)

Add Docker's APT repository and install `sbx` and the host tools. [Docker's Ubuntu instructions](https://docs.docker.com/ai/sandboxes/install/#install-on-ubuntu)

```sh
curl -fsSL https://get.docker.com | sudo REPO_ONLY=1 sh
sudo apt install docker-sbx gh git openssh-client
```

The Docker Engine used by the agents runs inside the Sandbox. [Docker's installation requirements](https://docs.docker.com/ai/sandboxes/install/) · [Docker Engine isolation](https://docs.docker.com/ai/sandboxes/security/isolation/#docker-engine-isolation)

## 2. Set up authentication and skills

1. Run `sbx version` on the host, then sign in to Docker with `sbx login`. [Docker's sign-in instructions](https://docs.docker.com/ai/sandboxes/install/#sign-in)
2. To use Codex with your ChatGPT account, run `sbx secret set openai --oauth` on the host. To use an OpenAI API key, run `sbx secret set openai`. [Codex mixin authentication](https://hub.docker.com/r/sbx/codex-mixin)
3. To use Claude Code with a Claude subscription, start the Sandbox, open `claude`, and run `/login`. To use an Anthropic API key, run `sbx secret set anthropic` on the host. Check the service and domains if the kit asks for approval to use a credential. [Claude Code mixin authentication](https://hub.docker.com/r/sbx/claude-mixin)
4. Run `gh auth status --hostname github.com` on the host. If you need to sign in, run `gh auth login --hostname github.com --web`. When you create the Sandbox, `sbx` finds `gh` on the host's `PATH` and uses it to retrieve the credential. [Docker's dynamic secret sources](https://docs.docker.com/ai/sandboxes/configuration/credentials/#use-a-dynamic-secret-source)
5. Run `ssh-add -l` on the host to check that the SSH agent has your GitHub key. See the [SSH setup guide](docs/configuration.md#use-git-over-ssh-from-the-sandbox) for details.

If you already use agent skills on the host, import them into the shared store before starting the Sandbox. Both agents use the store in read-only mode. Restart the Sandbox after importing new skills. [Docker's skill import instructions](https://docs.docker.com/ai/sandboxes/workflows/agent-skills/#import-skills-from-the-host)

```sh
sbx skills import --dry-run
sbx skills import
sbx skills ls
```

## 3. Choose which directories to share

Work from the root of your clone of this repository. The comments under `additionalWorkspaces` in [sbxenv.yaml](sbxenv.yaml) show a writable mount for `../repoA` and a read-only mount for `../repoB`. The default `additionalWorkspaces: []` adds no mounts.

To share a repository, remove `[]` after `additionalWorkspaces:`, uncomment the entries you need, and edit their paths. Relative paths are resolved from the directory containing `sbxenv.yaml`. If you omit the mount target, use the same absolute path inside the Sandbox as on the host. Edits to writable mounts appear on the host. [Docker's additional workspace settings](https://docs.docker.com/ai/sandboxes/configuration/environment-files/#additionalworkspaces)

## 4. Start the Sandbox

Run these commands from the repository root. In the plan, review the mount paths and permissions, the credential command, and `postCreate`. The credential command and `postCreate` run on the host. [Docker's environment file reference](https://docs.docker.com/ai/sandboxes/configuration/environment-files/)

```sh
sbx env plan ./sbxenv.yaml
sbx env run ./sbxenv.yaml
```

The shell opens in `workspace/` in `my-sandbox`. Run `codex` or `claude`. On first creation, mise installs `ast-grep`, `fd`, `jq`, `rg`, and `yq`, and the setup script applies the Codex configuration. Edit [provision/mise-tools.toml](provision/mise-tools.toml) to change the tool list.

### Run Codex and Claude Code side by side

Open two terminals on the host and change to the repository root in both. Run one command per terminal.

```sh
sbx env exec -it ./sbxenv.yaml -- codex
sbx env exec -it ./sbxenv.yaml -- claude
```

When the agents need to edit the same repository at the same time, give them separate Git worktrees. Use `-w` to set the working directory inside the Sandbox, for example `sbx env exec -it -w "/path/to/repoA" ./sbxenv.yaml -- codex`. [sbx env exec reference](https://docs.docker.com/reference/cli/sbx/env/exec/)

### Check Docker and GitHub access

Run these commands in the Sandbox shell.

```sh
docker version
docker compose version
gh api user --silent
```

If a mounted repository has a Compose file, change to that directory inside the Sandbox to run commands such as `docker compose build`. The Docker daemon and the containers you create run in the same Sandbox. [Docker Engine isolation](https://docs.docker.com/ai/sandboxes/security/isolation/#docker-engine-isolation)

### Stop and reopen the Sandbox

| Action | Host command |
|---|---|
| List Sandboxes and their status | `sbx ls` |
| Stop this Sandbox | `sbx stop my-sandbox` |
| Reopen the shell | `sbx env run ./sbxenv.yaml` |

## Configuration and troubleshooting

- [Connect from ChatGPT Desktop over SSH](docs/configuration.md#connect-from-chatgpt-desktop)
- [Use Git over SSH from the Sandbox](docs/configuration.md#use-git-over-ssh-from-the-sandbox)
- [Connect Codex and Claude Code to custom APIs](docs/configuration.md#connect-to-a-custom-api)
- [Apply configuration changes to an existing Sandbox](docs/configuration.md#apply-configuration-changes-to-an-existing-sandbox)
- [Troubleshoot startup, permissions, and authentication](docs/troubleshooting.md)
