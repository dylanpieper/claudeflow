# claudeflow

My prudent Claude Code setup for personal projects and work.

```mermaid
flowchart TD
  request["👤 request"] --> branch["🤖 branch"] --> change["🤖 change"] --> commit["👤 commit"]
  commit --> review["🤖 review"]
  review -- pass --> pr["👤 PR"] --> merge["👤 merge"]
  review -- fail --> approve["👤 approve fix"] --> change
```

## How it works

- **Rules**: each session starts with the rules in [CLAUDE.md](CLAUDE.md).
  - Approval gates, shell habits, git conventions, and technical writing style.
  - R, Python, web, and data preferences.
  - How to write `AGENTS.md`: high-level rules and context that link to the docs, current at each merge.
- **Skills:** research writing style, visualization, and secrets when a task needs them.
- **Recall**: `/recall` searches past sessions in the agentsview archive, because auto-memory is off.
  It runs only when I type it.
- **Approvals**: 
  - I approve each commit, pull request, and merge.
    A reviewer's approval on GitHub counts as approval for that merge.
  - Claude cannot commit to the default branch.
    For early prototypes and solo repos, Claude gives me the commit command to run myself.
- **CLIs**: I approve each call to a sensitive CLI, such as `az`, `sf`, or `curl`.
- **Destructive commands**: dcg blocks destructive commands.
- **Reviews**: 
  - roborev reviews each commit in the background.
  - Claude fixes the findings when I approve.
  - Before Claude opens or updates a PR, it checks that `AGENTS.md`, the README, and the docs match the branch.
  - Claude watches each PR that it opens for review.
    After the merge, it cleans up the branch and its `.superpowers/<branch>/` folder with no approval prompt.
    When a repo turns on Copilot code review, Claude handles Copilot's comments like roborev findings,
    replies on each thread, and resolves the threads that Copilot started.
  - When GitHub shows an approval of the PR's head commit and no change request, Claude merges the PR with no prompt.
- **Browser tests** run in the headless Chromium of Playwright, so no browser window opens and the Dock stays clean.
- **Secrets** stay out of the logs.
  - In local development, Claude runs each command that needs a secret through dotenvx, which redacts the output.
  - The dotenvx private key stays in the macOS Keychain, not in `.env.keys`. Deployed apps use Azure Key Vault.
  - At the end of each session, a hook redacts the keys that trufflehog finds in the transcripts.
- **Logs** older than 7 days are deleted.
  agentsview keeps a permanent archive of each session before the files go.
- **Status line** includes:
  - Model, working directory, context, and plan use.
  - Salesforce org and Azure subscription after Claude uses them.
  - Caveman mode, in plain text after the connections.

## Install

Requirements:

- macOS 15 or later, for the `trash` command.
- Claude Code v2.1.285 or later.
- `jq`, `python3`, `git`, Homebrew, and `uv`.
- Node and `npm`, for the pinned Playwright in `browser/` (Playwright 1.66.0).

Download the files to `~/.claude`:

```
base=https://raw.githubusercontent.com/dylanpieper/claudeflow/main
for f in CLAUDE.md statusline.sh hooks/{git-commit,gh-pr,git-merge}-guard.sh hooks/{md-list-check,pr-watch-hook,pr-watch,pr-cleanup}.sh \
  hooks/{transcript-redact,cli-guard}.py hooks/gh-pr-approved.jq rules/{r,python,web,data,roborev,pr-watch}.md skills/viz/scripts/style-preview.{py,html} \
  skills/{research-writing,viz,dotenvx,recall}/SKILL.md \
  skills/viz/references/{r,grammar-style,python,web}.md dcg/config.toml dcg/packs/macos.yaml browser/package{,-lock}.json; do
  curl -fsSL --create-dirs "$base/$f" -o ~/.claude/$f
done
chmod +x ~/.claude/hooks/*.sh
```

Install the pinned Playwright and its headless Chromium shell.
The shell goes to the shared cache in `~/Library/Caches/ms-playwright`.

```
cd ~/.claude/browser
npm ci
npx playwright install --only-shell chromium
```

Merge this into `~/.claude/settings.json`. The hooks and the status line need `jq`.
The `pluginConfigs` entry makes Claude read `AGENTS.md` with `CLAUDE.md` (Claude Code v2.1.285 or later).
The `allow` entry lets Claude run the PR cleanup script with no prompt. Change `<you>` to your user name.

```
{
  "permissions": {
    "allow": [
      "Bash(/Users/<you>/.claude/hooks/pr-cleanup.sh:*)"
    ]
  },
  "statusLine": { "type": "command", "command": "bash ~/.claude/statusline.sh" },
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "Bash",
        "hooks": [
          {
            "type": "command",
            "if": "Bash(git *)",
            "command": "$HOME/.claude/hooks/git-commit-guard.sh",
            "timeout": 10
          },
          { "type": "command", "command": "$HOME/.claude/hooks/gh-pr-guard.sh", "timeout": 10 },
          { "type": "command", "command": "$HOME/.claude/hooks/git-merge-guard.sh", "timeout": 10 },
          { "type": "command", "command": "python3 $HOME/.claude/hooks/cli-guard.py", "timeout": 10 }
        ]
      },
      {
        "matcher": "Bash|PowerShell|Monitor",
        "hooks": [{ "type": "command", "command": "$HOME/.local/bin/dcg" }]
      }
    ],
    "PostToolUse": [
      {
        "matcher": "Write|Edit",
        "hooks": [{ "type": "command", "command": "$HOME/.claude/hooks/md-list-check.sh", "timeout": 10 }]
      },
      {
        "matcher": "Bash",
        "hooks": [{ "type": "command", "command": "$HOME/.claude/hooks/pr-watch-hook.sh", "timeout": 15 }]
      }
    ],
    "SessionEnd": [
      { "hooks": [{ "type": "command", "command": "python3 $HOME/.claude/hooks/transcript-redact.py", "timeout": 5 }] }
    ]
  },
  "pluginConfigs": {
    "cc-plugin-agents-md@builtin": {
      "options": { "instructionFiles": "claude-md-and-agents-md" }
    }
  },
  "enableArtifact": false,
  "autoMemoryEnabled": false
}
```

`enableArtifact` turns off the Artifact tool. `autoMemoryEnabled` turns off auto-memory.
After you turn off auto-memory, move the old memory folders to the Trash once.
The first command lists the folders. The second command moves them to the Trash.

```
find ~/.claude/projects -mindepth 2 -maxdepth 2 -type d -name memory
find ~/.claude/projects -mindepth 2 -maxdepth 2 -type d -name memory -exec trash {} +
```

The `trash` command is part of macOS 15 or later.

Block direct pushes to the default branch in each repository.
On the free plan, GitHub does not enforce this on private repositories.

```
gh api repos/{owner}/{repo}/rulesets --method POST --input - <<'EOF'
{
  "name": "protect-main",
  "target": "branch",
  "enforcement": "active",
  "conditions": { "ref_name": { "include": ["~DEFAULT_BRANCH"], "exclude": [] } },
  "rules": [
    { "type": "deletion" },
    { "type": "non_fast_forward" },
    {
      "type": "pull_request",
      "parameters": {
        "required_approving_review_count": 0,
        "dismiss_stale_reviews_on_push": false,
        "require_code_owner_review": false,
        "require_last_push_approval": false,
        "required_review_thread_resolution": false
      }
    }
  ]
}
EOF
```

Install [destructive_command_guard](https://github.com/Dicklesworthstone/destructive_command_guard) (`dcg`) v0.15.3.
It guards destructive shell commands.

- `--no-configure` stops the installer from changing `settings.json`, other agents, and shell rc files.
  Add the `dcg` entry in the JSON above yourself.
- `--verify` runs a self-test after the install.

```
curl -fsSL https://raw.githubusercontent.com/Dicklesworthstone/destructive_command_guard/v0.15.3/install.sh \
  | bash -s -- --version v0.15.3 --no-configure --verify
```

The binary goes to `~/.local/bin/dcg`. Make sure that this folder is on your `PATH`.

By default, dcg blocks each match and turns on only the core, git, and disk packs.
Copy [dcg/config.toml](dcg/config.toml) from this repo to `~/.config/dcg/config.toml`.

```
mkdir -p ~/.config/dcg && cp -i ~/.claude/dcg/config.toml ~/.config/dcg/config.toml
```

- `default_mode = "deny"` blocks each match in all packs.
- `"core.git" = "ask"` asks for approval on git rules, such as `git branch -D` and `git checkout --`.
  The branch, commit, amend, rebase, and push workflow does not match a rule.
- The `deny` rules always block `git reset --hard`, `git read-tree --reset -u`, `git clean -f`, `git stash clear`, and each form of force push.
- `enabled` turns on the packs for backup tools, CI/CD, cloud, containers, databases, platforms, remote copy, storage, and system tools.
- `custom_paths` loads the [macOS pack](dcg/packs/) in this repo, because dcg has no macOS pack.

Run `dcg explain --format json '<command>'` and read `outcome` to see what a command does.

dcg reads the command text only. It does not open a script that a command runs, such as `bash run.sh` or `python3 run.py`.

dcg rewrites its own hook entry in `settings.json` each time it runs (`self_heal_hook`).
It moves the entry to the top of `PreToolUse` and changes `$HOME` to an absolute path.

Tools and plugins:

```
brew install gh kenn-io/tap/roborev
uv tool install data-dict-yaml
uv tool install air-formatter
roborev agent-hook install
roborev skills install

claude plugin marketplace add anthropics/claude-plugins-official
claude plugin install superpowers@claude-plugins-official
claude plugin marketplace add JuliusBrussee/caveman
claude plugin install caveman@caveman
```

The rules in `rules/` give the language and data habits.
Install a domain plugin only in the project that needs it, at local scope.
For example, for a Shiny app:

```
claude plugin marketplace add posit-dev/skills
claude plugin install shiny@posit-dev-skills --scope local
```

Run `roborev init` in each repository that you want to review.

Claude keeps superpowers specs and plans in `.superpowers/<branch>/` in each project.
Add the folder to the global git ignore file, so that no repository commits it.

```
mkdir -p ~/.config/git && echo '.superpowers/' >> ~/.config/git/ignore
```

## Secrets and logs

Session transcripts in `~/.claude/projects/` keep secrets as plain text.
The dotenvx skill reads the private key from the macOS Keychain and runs each command with `dotenvx run --strict --redact`.
Deployed apps read secrets from Azure Key Vault through Key Vault references, with no dotenvx.
Do not use `dotenvx run -- claude`: the model and the transcript get the plain values.

[claude-log-cleaner](https://github.com/andrewm4894/claude-log-cleaner) v2.8.0 deletes files older than 7 days at each session end.
It deletes from `debug/`, `file-history/` (rewind history), `plans/`, `projects/` (transcripts), `shell-snapshots/`, and `todos/`.
The files do not go to the Trash.
Set the retention before you install (default 24 hours).
If the config file exists, change only `retention_hours`.

```
curl -sfS "https://dotenvx.sh?version=2.38.0" | sh
brew install trufflehog
[ -f ~/.claude/log-cleaner-config.json ] || echo '{"retention_hours": 168, "clean_on_session_end": true, "dry_run": false}' > ~/.claude/log-cleaner-config.json
claude plugin marketplace add andrewm4894/claude-log-cleaner
claude plugin install log-cleaner@log-cleaner-marketplace
```

At each session end, `transcript-redact.py` replaces the secrets that trufflehog finds in the transcripts with `[REDACTED:<detector>]`.
It scans the transcript of the session and the transcripts of the same project changed in the last day (tested with TruffleHog v3.99.2).

## Session archive

[agentsview](https://github.com/kenn-io/agentsview) syncs the session files into `~/.agentsview/sessions.db`.
A synced session stays in the database after the log cleaner deletes its file.
A session that is not synced before the cleaner runs is lost,
so the server must run at all times and with sync on (tested with agentsview v0.42.0).

`agentsview daemon start` does not survive a reboot or a logout.
A user LaunchAgent runs `agentsview serve` in the foreground, as in the upstream `support/launchd/` example.
`KeepAlive` with `SuccessfulExit` false restarts the server after a crash, but not after a clean stop.
Do not add `--no-sync`, because then the server archives nothing.

Install the CLI with `curl -fsSL https://agentsview.io/install.sh | bash`.
Then stop a server that is already running, and write and load the LaunchAgent.
launchd does not create the folder for the log files, so make `~/.agentsview` first.
The heredoc puts in the absolute paths of this Mac.

```
agentsview daemon stop
mkdir -p ~/.agentsview
cat > ~/Library/LaunchAgents/io.agentsview.serve.plist <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>io.agentsview.serve</string>
  <key>ProgramArguments</key>
  <array>
    <string>$(command -v agentsview)</string>
    <string>serve</string>
    <string>--no-browser</string>
  </array>
  <key>RunAtLoad</key><true/>
  <key>KeepAlive</key><dict><key>SuccessfulExit</key><false/></dict>
  <key>ThrottleInterval</key><integer>10</integer>
  <key>WorkingDirectory</key><string>$HOME</string>
  <key>StandardOutPath</key><string>$HOME/.agentsview/serve.launchd.out.log</string>
  <key>StandardErrorPath</key><string>$HOME/.agentsview/serve.launchd.err.log</string>
</dict>
</plist>
EOF
plutil -lint ~/Library/LaunchAgents/io.agentsview.serve.plist
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/io.agentsview.serve.plist
```

Check that the server runs with sync on and that the archive grows.
`launchctl print` must show `state = running`, and the daemon file must show `"no_sync": "false"`.
`agentsview serve status` gives the URL. The session count in `/api/v1/stats` must be above 0,
and the message count goes up while a session is active.

```
launchctl print gui/$(id -u)/io.agentsview.serve | grep 'state ='
grep no_sync ~/.agentsview/daemon.*.json
agentsview serve status
curl -s http://127.0.0.1:8080/api/v1/stats
```

To search the archive from Claude Code, type `/recall` and what you want to find,
for example `/recall why we chose callr for the export`.
The [recall skill](skills/recall/SKILL.md) uses the read commands of the `agentsview` CLI,
so it needs no MCP server or plugin (tested with agentsview v0.42.0 and v0.52.0).
Search results mask secrets, but full messages do not,
so a secret that `transcript-redact.py` did not remove can show in a recalled message.

To remove the LaunchAgent, unload it and move the plist to the Trash.

```
launchctl bootout gui/$(id -u)/io.agentsview.serve
trash ~/Library/LaunchAgents/io.agentsview.serve.plist
```
