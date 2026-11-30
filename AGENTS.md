# Working on the Docker Sandbox example

日本語版: [AGENTS.ja.md](AGENTS.ja.md)

- Use fictional paths, repository names, internal hostnames, and account names in published settings and docs. Store API keys in the host's `sbx` secret store. When checking a branch for publication, inspect its earlier commits as well.
- Use `workspace/` as the starting directory for both agents. Keep `additionalWorkspaces` empty by default and document example mounts in comments. Set `readOnly` explicitly in each example.
- Keep host commands and provisioning files outside mounts that the Sandbox can write to. Shared instructions must work on macOS and Linux. Invoke tools such as `gh` through the host's `PATH` and put OS-specific commands in the corresponding setup section.
- After changing `sbxenv.yaml`, run `sbx env plan ./sbxenv.yaml` from the repository root. Check the default mounts and `postCreate`. If you changed the example mounts, also preview them with temporary directories. In your report, identify the host OS and distinguish plan results from runtime checks.
- Update the [README](README.md) for setup or daily use, the [configuration guide](docs/configuration.md) for SSH, custom APIs, and configuration updates, and [troubleshooting](docs/troubleshooting.md) for kit, credential, and shared skills failures.
- Keep procedures, configuration values, and links in sync across the English and Japanese editions.
