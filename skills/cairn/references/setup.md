# Set up Cairn

Contents: [Connect the tools](#connect-the-tools) · [Access](#access) · [Create the workspace](#create-the-workspace) · [Point the repo at it](#point-the-repo-at-it) · [Specs already in files](#specs-already-in-files)

## Connect the tools

The user does the first step in the app. You can't do it for them.

1. In Cairn, open **Settings › Connected AI Tools** and turn on **Enable local AI access**. If Cairn isn't installed, it's at https://github.com/AbdullahAlzariqi/cairn-releases/releases/latest.
2. Register Cairn's bundled bridge with the client. **Setup guides** on the same screen has the exact text to copy for each client. The bridge is here:
   - macOS: `/Applications/Cairn.app/Contents/MacOS/cairn-mcp`
   - Windows: `%LOCALAPPDATA%\Programs\Cairn\resources\runtime\cairn-mcp.exe`

   | Client | How |
   |---|---|
   | Claude Code | `claude mcp add --transport stdio cairn -- "/Applications/Cairn.app/Contents/MacOS/cairn-mcp"` |
   | Codex | In `~/.codex/config.toml`: a `[mcp_servers.cairn]` section with `command = "<bridge path>"` and `args = []` |
   | Others | A stdio MCP server named `cairn` with the bridge path as its command and no arguments |

   This changes the user's client configuration, so ask before you do it.
3. Restart the client's session so it loads the tools.

To check the connection from a terminal, run the bridge with `status`. It says whether Cairn is running and access is on.

No key is needed: the bridge reads a local token from the computer. Cairn itself sends nothing out, but whatever you read from it becomes part of your conversation, like any file you open.

**Without the tools.** The same program works as a command line: `search`, `get`, `db query`, `context`, `edit` and `capture`. Run it with `--help` for the options. It can recall and edit, but it can't create rows or pages, so writing specs needs the connected tools.

## Access

`get_schema_guide` returns `writeEnabled`. The user controls access in **Settings › Connected AI Tools**:

| What you see | What the user can change |
|---|---|
| `writeEnabled` is false, or the write tools are missing | **Access mode** to **Read & write**. Read-only is the default |
| The project isn't in `list_projects` | **Permitted scope**: tick the project, or allow all active projects |
| `create_project` is refused | Creating projects needs **All active projects**. The user can also create the project in Cairn and tick it |
| "A project with that name already exists", but you can't see it | It's archived or not permitted. Ask the user; don't make another under a new name |
| Cairn isn't running when you connect | Open it, or turn on **Allow bridge to start Cairn in background** |

Tell the user which setting and why, then let them decide.

## Create the workspace

Ask first. It adds one project and three databases to the user's library, and tools can't delete them.

```bash
python3 <this skill's folder>/scripts/setup.py "<repository name>" --description "<one line about the codebase>"
```

It keeps what exists, adds what's missing and prints the IDs, so it's safe to run again. Exit code 4 means the project already has other databases. Read them with `get_database`: if one tracks specs, use it instead. Add `--alongside` only if they're unrelated.

If you can't run Python, or a sandbox blocks the local connection, make the same calls yourself from [../assets/workspace.json](../assets/workspace.json):

1. `create_project`, then `create_database` for each entry in `databases`.
2. `update_database_property` on each `Status`, with `config.options` set to that entry's `status` list. A new database comes with Backlog, In progress and Done. Reuse the `id` of any option whose name you keep.
3. `add_database_property` for each entry in `properties`, in order. For a relation, `config` is `{"relation": {"targetDatabaseId": "<id>", "cardinality": "...", "twoWay": true}}`, with `back_relation_name` and `back_relation_cardinality` beside it. That creates the column on the other side too, so don't add it yourself.
4. `create_database_view` for each entry in `views`.

## Point the repo at it

Without this, the next session won't know to look in Cairn. Offer to add it to `AGENTS.md`, or to `CLAUDE.md` if that's what the repo uses. It's the user's file, so show the text and wait for a yes:

```markdown
## Specs and memory

This repo's specs, plans, tasks and memory live in Cairn, in the project "<project name>". Use the `cairn` skill for all of them.

- Before any task, recall earlier decisions from Cairn.
- When the user says "remember this", or you learn something worth keeping, save it in Cairn. This replaces your built-in memory for this repo: don't write memory files.
- Don't add spec files to this repo.
```

Use the project's name, not its IDs. IDs differ on every computer.

**Claude Code needs one more step.** It has a memory of its own, and a plain "remember that" goes there whatever the note says. Offer to turn it off for this repo by adding this to `.claude/settings.local.json`, or to `.claude/settings.json` if everyone who works on the repo wants it:

```json
{"autoMemoryEnabled": false}
```

Keep the other settings in the file. Tell the user what it changes: from the next session, Claude Code no longer uses the notes it has saved for this repo, though the files stay. If they'd rather keep it on, they can say "remember that in Cairn".

## Specs already in files

If the repo keeps specs in files, such as `docs/specs`, `.specify` or `openspec`, follow the repo's own rules and ask the user which should be the home. Text kept in two places drifts apart.

- **Files stay the home.** The Specs row holds the status, tasks and memories, and its page holds only the path to the file.
- **Cairn becomes the home.** Copy each spec into a row and each plan into a page, check them against the files, and let the user remove the files.
