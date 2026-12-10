---
name: dotenvx
description: Rules for secrets - dotenvx with the private key in the macOS Keychain for local development, and Azure Key Vault for deployed apps. Use when a project has a .env or .env.keys file, needs an API key or other secret, or when you add, read, or change environment variables or app settings.
---

# Secrets

These rules apply to dotenvx v2.38.0 on macOS.
The goal is to keep secret values out of files, command output, and the transcript.

## Where secrets live

| Environment | Store | The app reads |
|---|---|---|
| Local development | Encrypted `.env` in the repo, private key in the macOS Keychain | Environment variables from `dotenvx run` |
| Deployed dev or prod | Azure Key Vault, no dotenvx | App settings that are Key Vault references |

- Keep a backup copy of each private key in a password manager such as LastPass.
- Do not keep `.env.keys` on disk.
  A file next to the code can be read, printed, or committed by mistake.

## Keychain names

- `.env.keys` has one private key for each env file.
  - `.env` uses `DOTENV_PRIVATE_KEY`.
  - `.env.<env>` uses `DOTENV_PRIVATE_KEY_<ENV>`, for example `DOTENV_PRIVATE_KEY_PRODUCTION` for `.env.production`.
- Store each key as its own Keychain item with the service name `dotenvx/<repo>/<VARIABLE>`.
  - `<repo>` is the folder name of the main checkout, which is the same in each git worktree:
    `basename "$(dirname "$(git rev-parse --path-format=absolute --git-common-dir)")"`.
  - `<VARIABLE>` is the key name from `.env.keys`.
- Use the same name in the add and the find commands.

## Move the keys out of .env.keys

When a project has `.env.keys`, tell the user to do these steps in their own terminal, not with `!`.
A `!` command and its output go into the transcript.
Give the user the exact service names, but do not read `.env.keys` yourself.
To list the key names without their values, run `grep -o '^DOTENV_PRIVATE_KEY[A-Z_]*' .env.keys`.

1. Copy each `DOTENV_PRIVATE_KEY*` value from `.env.keys` into the password manager.
2. Add each value to the Keychain as its own item.
   With `-w` last, `security` prompts for the value, so the value is not in the shell history.
   `-U` replaces an item that already exists, for example when the user rotates a key:
   `security add-generic-password -U -a "$USER" -s dotenvx/<repo>/<VARIABLE> -w`
3. Move `.env.keys` to the Trash only after each key is in the password manager and the Keychain.

Make sure that `.gitignore` has `.env.keys`.

## Use secrets in local development

Run each command that needs a secret with this form only.
For `.env`:

```
DOTENV_PRIVATE_KEY="$(security find-generic-password -a "$USER" -s dotenvx/<repo>/DOTENV_PRIVATE_KEY -w)" dotenvx run --strict --redact -- env -u DOTENV_PRIVATE_KEY <command>
```

For `.env.<env>`, add `-f .env.<env>` and use its key name in all three places:

```
DOTENV_PRIVATE_KEY_<ENV>="$(security find-generic-password -a "$USER" -s dotenvx/<repo>/DOTENV_PRIVATE_KEY_<ENV> -w)" dotenvx run -f .env.<env> --strict --redact -- env -u DOTENV_PRIVATE_KEY_<ENV> <command>
```

- dotenvx gets the private key, and `env -u` removes it before `<command>` starts.
  Without `env -u`, `<command>` gets the key, and `--redact` does not hide it.
- `--strict` stops the command when dotenvx cannot decrypt a value.
  Without it, the command gets the `encrypted:...` text and no error.
- `--redact` replaces each injected value with `[REDACTED]` in stdout and stderr.
  The command still gets the real values.
- `--redact` finds only exact values.
  An encoded, split, or partial value can still go into the output.
- Do not run `security find-generic-password -w` by itself. It prints the key.
- Do not ask the user to start Claude with `dotenvx run -- claude`.
  Then each secret is in the environment of each Bash call, and any command can print it.

## Read a secret

- Do not run `dotenvx decrypt` or `dotenvx get`. Do not read, print, or store a decrypted value.
  - `decrypt` writes the plain values back into the `.env` file, which can then be committed.
  - `get` prints the plain value.
- When the user needs to see a value, tell them to run `dotenvx get <KEY>` in their own terminal,
  with the same key prefix and `-f` option as the matching `run` form above.
- Do not ask the user to paste or type a value into the chat. Ask only whether it is correct.

## Add or change secrets

- Do not put a secret value in a command, a file, or a message.
- Ask the user to add the value to `.env` in an editor, then run `dotenvx encrypt -f .env`.
  `encrypt` needs only the public key in `.env`, so it works without the private key.
- Before each commit, run `dotenvx encrypt -f <file>` again on each env file.
  When all values are encrypted, it prints `no change`.
- Commit the encrypted `.env` file. Do not commit `.env.keys`.

## New project

1. Ask the user to put the secrets in `.env` in an editor.
2. Run `dotenvx encrypt -f .env`. dotenvx writes the private key to `.env.keys`.
3. Ask the user to move the key out of `.env.keys`, as above.

## Deployed apps (Azure)

Do not use dotenvx in a deployed app.

- Put each secret in Azure Key Vault, one vault for each environment.
- Give the app a managed identity with the `Key Vault Secrets User` role on its vault.
- Set each app setting to a Key Vault reference:
  `@Microsoft.KeyVault(SecretUri=https://<vault>.vault.azure.net/secrets/<name>/)`.
  The app reads a plain environment variable, so the code is the same as in local development.
- Use the same setting names in `.env` and in the app settings.
- Do not put secret values in `local.settings.json`, Bicep, Terraform, or pipeline files.
  Reference the vault or use the CI secret store.
