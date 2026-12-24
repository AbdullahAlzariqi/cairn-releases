#!/usr/bin/env python3
"""Create a codebase's Cairn workspace: one project with Specs, Tasks and Memory databases.

    python3 setup.py "<project name>" [--description "..."] [--alongside]

Safe to run again: it keeps what exists and adds only what's missing. It talks to the running
Cairn app through the companion tool bundled with it, so Cairn's own access settings apply.
The databases, columns and views are described in ../assets/workspace.json.

Prints JSON with the project ID and database IDs. Exit codes: 0 done, 1 error, 2 Cairn isn't
reachable, 3 Cairn refused, 4 the project already has other databases (see --alongside).
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

SCHEMA = Path(__file__).resolve().parent.parent / "assets" / "workspace.json"
STARTER_STATUS = {"backlog", "in progress", "done"}


class Failure(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def find_companion():
    home, local = Path.home(), os.environ.get("LOCALAPPDATA", "")
    places = [
        os.environ.get("CAIRN_CLI", ""),
        "/Applications/Cairn.app/Contents/MacOS/cairn-mcp",
        str(home / "Applications/Cairn.app/Contents/MacOS/cairn-mcp"),
        str(Path(local) / "Programs/Cairn/resources/runtime/cairn-mcp.exe") if local else "",
        shutil.which("cairn-mcp") or "",
    ]
    for place in places:
        if place and Path(place).is_file():
            return place
    raise Failure(2, "Cairn's companion tool wasn't found. Install Cairn, or set CAIRN_CLI to the path of cairn-mcp.")


class Cairn:
    def __init__(self, companion):
        self.companion = companion

    def __call__(self, *args):
        done = subprocess.run([self.companion, *args, "--json"], capture_output=True, text=True, encoding="utf-8")
        if done.returncode != 0:
            code = done.returncode if done.returncode in (2, 3) else 1
            raise Failure(code, done.stderr.strip() or f"{' '.join(args[:3])} failed")
        return json.loads(done.stdout)


def same(a, b):
    return a.strip().casefold() == b.strip().casefold()


def named(items, name, key="name"):
    return next((i for i in items if same(i.get(key) or "", name)), None)


def ensure_project(cairn, name, description, log):
    project = named(cairn("projects", "list").get("projects") or [], name)
    if project:
        log.append(f"kept project {project['name']}")
        return project
    args = ["projects", "create", name]
    if description:
        args += ["--description", description]
    log.append(f"created project {name}")
    return cairn(*args)


def ensure_status(cairn, database, wanted, log):
    """Replace Cairn's starter statuses. Statuses the user has changed, or rows use, stay."""
    status = next((p for p in database["properties"] if p["type"] == "status"), None)
    if not status or database.get("rowCount"):
        return
    current = status["config"].get("options") or []
    if {o["name"].casefold() for o in current} != STARTER_STATUS:
        return
    ids = {o["name"].casefold(): o["id"] for o in current}
    options = [{**o, "id": ids.get(o["name"].casefold(), "")} for o in wanted]
    cairn("db", "prop", "update", database["id"], status["id"], "--config", json.dumps({"options": options}))
    log.append(f"set the statuses of {database['title']}")


def ensure_property(cairn, ids, prop, log):
    database_id = ids[prop["database"]]
    if named(cairn("db", "get", database_id)["properties"], prop["name"]):
        return
    args = ["db", "prop", "add", database_id, prop["name"], "--type", prop["type"]]
    config = prop.get("config")
    if prop["type"] == "relation":
        config = {"relation": {"targetDatabaseId": ids[prop["target"]], "cardinality": prop["cardinality"], "twoWay": True}}
        args += ["--back-relation-name", prop["back"], "--back-relation-cardinality", prop["backCardinality"]]
    if config:
        args += ["--config", json.dumps(config)]
    cairn(*args)
    log.append(f"added {prop['database']} › {prop['name']}")


def ensure_view(cairn, ids, view, log):
    database_id = ids[view["database"]]
    if named(cairn("db", "get", database_id).get("views") or [], view["name"]):
        return
    cairn("db", "view", "create", database_id, view["name"], "--kind", view["kind"], "--config", json.dumps(view["config"]))
    log.append(f"added the view {view['database']} › {view['name']}")


def setup(cairn, name, description, alongside):
    schema, log = json.loads(SCHEMA.read_text(encoding="utf-8")), []
    cairn("status")
    project = ensure_project(cairn, name, description, log)

    existing = cairn("db", "list", "--project", project["id"]).get("databases") or []
    wanted = [d["title"] for d in schema["databases"]]
    others = [d["title"] or "Untitled" for d in existing if not named(schema["databases"], d["title"] or "", "title")]
    if others and not all(named(existing, t, "title") for t in wanted) and not alongside:
        raise Failure(4, f"{project['name']} already has databases: {', '.join(others)}. If one of them tracks specs, "
                         "use it. To add Specs, Tasks and Memory next to them, run again with --alongside.")

    ids = {}
    for spec in schema["databases"]:
        found = named(existing, spec["title"], "title")
        if not found:
            found = cairn("db", "create", spec["title"], "--project", project["id"],
                          "--description", spec["description"], "--view", spec["view"])
            log.append(f"created {spec['title']}")
        ids[spec["title"]] = found["id"]
        ensure_status(cairn, cairn("db", "get", found["id"]), spec["status"], log)
    for prop in schema["properties"]:
        ensure_property(cairn, ids, prop, log)
    for view in schema["views"]:
        ensure_view(cairn, ids, view, log)
    return {"projectId": project["id"], "projectName": project["name"], "databases": ids, "changes": log}


def main():
    parser = argparse.ArgumentParser(description="Create a codebase's Cairn workspace.")
    parser.add_argument("name", help="Cairn project name, usually the repository's name")
    parser.add_argument("--description", default="", help="used only when the project is created")
    parser.add_argument("--alongside", action="store_true", help="add the databases even if the project has others")
    options = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    try:
        result = setup(Cairn(find_companion()), options.name, options.description, options.alongside)
    except Failure as failure:
        print(f"setup: {failure}", file=sys.stderr)
        return failure.code
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
