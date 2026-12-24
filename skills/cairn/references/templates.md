# Templates

Contents: [Spec](#spec) · [Plan](#plan) · [Task](#task) · [Memory](#memory)

Keep each one short enough that the user will read it. Drop a section that has nothing to say. If the project's existing specs follow another shape, follow theirs.

Cairn shows the title above the page, so don't repeat it as a heading. Keep headings unique within a page, because `edit_page` finds sections by heading. Link to anything else in Cairn with `[Title](cairn://memory/<id>)`.

## Spec

What and why, never how. `create_database_row` in Specs, with `Number` and `Status` set.

```markdown
## Problem

What hurts today, and for whom. Two or three lines.

## User stories

- As a <who>, I want <what>, so that <why>.

## Acceptance criteria

- [ ] AC1: Given <state>, when <action>, then <result anyone can see>.
- [ ] AC2: …

## Edge cases

- …

## Constraints

- Limits that are already fixed: platforms, speed, privacy, compatibility.

## Out of scope

- …

## Open questions

- …
```

Number the criteria so that tasks and edits can point at one. A good criterion can fail. "Export is fast" can't; "10,000 bookmarks export in under 2 seconds" can.

To quote the evidence behind a spec, use Cairn's citation form, which links back to the source:

```markdown
> The exact words from the memory.
> — [Its title](cairn://memory/<id>)
```

## Plan

How. `create_page` titled `012 Plan · Short name`, in the same project, then attach it to the row's `Plan`.

```markdown
## Approach

The design in a few lines, and why this one over the alternatives.

## Changes

- `path/to/file`: what changes

## Data and contracts

Schema, API, settings or file format changes, and what happens to existing data.

## Risks

- …

## How each criterion is checked

- AC1: <test or check>

## Deviations

None yet.
```

Every acceptance criterion needs a line under *How each criterion is checked*. If the build needs a file that isn't under *Changes*, add it there first and say so.

## Task

One row in Tasks, about one commit.

| Column | Value |
|---|---|
| Title | What will be true afterwards: `Export writes one row per bookmark` |
| Spec | `["<spec row id>"]` |
| Order | 1, 2, 3 … |
| Status | To do |
| Files | `cli.py, tests/test_export.py` |
| Verify | `pytest tests/test_export.py` |

To finish a task, send one `edit_page` call:

```json
{
  "memory_id": "<task row id>",
  "expected_version": 1,
  "properties": {"Status": "Done", "Done": true},
  "edits": [{"op": "append", "new_text": "Verified: `pytest tests/test_export.py`, 4 passed."}]
}
```

Tick a criterion on the spec the same way:

```json
{"op": "replace", "old_text": "- [ ] AC1:", "new_text": "- [x] AC1:"}
```

## Memory

One row in Memory per fact. The title states the fact, so that it's useful in a list of search results.

- Good: `Exports use UTF-8 with a BOM so Excel opens them correctly`
- Weak: `Encoding decision`

Set `Type`, `Status` to Current, and `Spec` when it came from one.

| Type | For |
|---|---|
| Decision | A choice and its reason |
| Convention | How things are done in this codebase |
| Gotcha | Something that behaves unexpectedly |
| Preference | How the user likes to work |
| Reference | Where something lives outside the repo |

```markdown
**Why:** the reason, and what was rejected.

**Apply:** what to do because of it.
```

Write dates in full, such as 24 December 2026. "Last week" means nothing in a month.

When a memory stops being true, set the old row to Superseded and append `Replaced by [new title](cairn://memory/<id>).`
