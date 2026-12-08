# :remove-start:
import json as _json
import os as _os
import sys as _sys
import threading as _threading
from http.server import (
    BaseHTTPRequestHandler as _Handler,
)
from http.server import (
    ThreadingHTTPServer as _Server,
)

_ROLES = [
    {
        "id": "r-org-user",
        "display_name": "Organization User",
        "access_scope": "organization",
    },
    {
        "id": "r-org-admin",
        "display_name": "Organization Admin",
        "access_scope": "organization",
    },
    {"id": "r-editor", "display_name": "Editor", "access_scope": "workspace"},
    {"id": "r-viewer", "display_name": "Viewer", "access_scope": "workspace"},
]
_TENANTS = [
    {"id": "w-prod", "display_name": "Prod"},
    {"id": "w-staging", "display_name": "Staging"},
]
_MEMBERS = [
    {
        "id": "i-a",
        "email": "a@example.com",
        "role_name": "Organization User",
        "workspace_memberships": [
            {
                "workspace_id": "w-prod",
                "workspace_name": "Prod",
                "role_id": "r-editor",
                "role_name": "Editor",
            }
        ],
        "scim_groups": [
            {"name": "LS:Organization User:Prod:Editor"},
            {"name": "LS:Organization Admins"},
        ],
    },
    {
        "id": "i-b",
        "email": "b@example.com",
        "role_name": "Organization User",
        "workspace_memberships": [
            {
                "workspace_id": "w-prod",
                "workspace_name": "Prod",
                "role_id": "r-editor",
                "role_name": "Editor",
            }
        ],
        "scim_groups": [{"name": "LS:Organization User:Prod:Editor"}],
    },
]
_CALLS = []


class _Stub(_Handler):
    def _send(self, body, headers=()):
        data = _json.dumps(body).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        for k, v in headers:
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path.endswith("/orgs/current/info"):
            return self._send({"scim_group_name_separator": ":"})
        if path.endswith("/orgs/current/roles"):
            return self._send(_ROLES)
        if path.endswith("/workspaces"):
            return self._send(_TENANTS)
        if path.endswith("/orgs/current/members"):
            return self._send(_MEMBERS, [("X-Members-List-All-Workspaces", "true")])
        if path.endswith("/user-groups/ug-0/members"):
            return self._send({"items": [], "next_cursor": None})
        if path.endswith("/user-groups/ug-x/members"):
            return self._send({"items": [{"identity_id": "i-a"}], "next_cursor": None})
        if path.endswith("/user-groups"):
            if "cursor=p2" in self.path:
                return self._send(
                    {
                        "items": [
                            {"id": "ug-0", "name": "LS:Organization User:Prod:Editor"}
                        ],
                        "next_cursor": None,
                    }
                )
            return self._send(
                {"items": [{"id": "ug-x", "name": "Unrelated"}], "next_cursor": "p2"}
            )
        self.send_response(404)
        self.end_headers()

    def _record(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = _json.loads(self.rfile.read(length) or b"{}")
        _CALLS.append((self.command, self.path, body))
        self._send({"id": "ug-1", **body})

    do_POST = _record
    do_PATCH = _record

    def do_DELETE(self):
        _CALLS.append(("DELETE", self.path, None))
        self.send_response(204)
        self.end_headers()

    def log_message(self, *args):
        pass


_server = _Server(("127.0.0.1", 0), _Stub)
_threading.Thread(target=_server.serve_forever, daemon=True).start()
_os.environ["LANGSMITH_ENDPOINT"] = f"http://127.0.0.1:{_server.server_address[1]}"
_os.environ["LANGSMITH_API_KEY"] = "docs-test-key"
_os.environ["LANGSMITH_ORGANIZATION_ID"] = "00000000-0000-4000-8000-000000000000"
_real_stdout, _sys.stdout = _sys.stdout, open(_os.devnull, "w")
# :remove-end:
# :snippet-start: migrate-to-user-groups-py
#!/usr/bin/env python3
"""Create one IdP-synced user group per legacy workspace-role group.

SCIM: group names come from each member's stored SCIM groups.
SSO Groups Sync: names are rebuilt from each member's current workspace roles.
Org-role-only groups are not part of the migration. No members are added;
the next SCIM change or SSO login fills each user group.

Legacy groups whose members are identical become one user group that holds
all of their workspace roles. Its name and IdP group name are the
workspace:role pairs sorted and joined by spaces, cut to 255 characters;
create that IdP group with the listed members before it can sync. With
--one-per-group, every legacy group becomes its own user group instead.

Without --execute the script only reports. To change the first cut, edit that
report and pass it back with --plan:
the user groups in that file are created as written.

--delete-empty REPORT deletes the user groups named in that report that have
no members, and nothing else. Run it after a sync and before cutover.
"""

import argparse
import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

PAGE_SIZE = 500
TIMEOUT = 30
BASE_URL = os.environ["LANGSMITH_ENDPOINT"].rstrip("/")
HEADERS = {
    "X-API-Key": os.environ["LANGSMITH_API_KEY"],
    "X-Organization-Id": os.environ["LANGSMITH_ORGANIZATION_ID"],
    "Content-Type": "application/json",
}
USER_GROUPS = "/api/v1/platform/orgs/current/user-groups"
MAX_NAME_LENGTH = 255
BUILTIN_ORG_ROLES = {
    "organizationadmin",
    "organizationoperator",
    "organizationuser",
    "organizationviewer",
    "organizationrestricted",
}


def request(method, path, body=None, query=None):
    url = BASE_URL + path + ("?" + urlencode(query) if query else "")
    data = json.dumps(body).encode() if body is not None else None
    with urlopen(
        Request(url, data=data, headers=HEADERS, method=method), timeout=TIMEOUT
    ) as response:
        raw = response.read()
        return (json.loads(raw) if raw else None), response.headers


def get_members():
    members, offset = [], 0
    while True:
        page, headers = request(
            "GET",
            "/api/v1/platform/orgs/current/members",
            query={"active_is": "true", "limit": PAGE_SIZE, "offset": offset},
        )
        if headers.get("X-Members-List-All-Workspaces") != "true":
            raise RuntimeError(
                "Partial member list. Use an API key with organization:members:manage."
            )
        members.extend(page)
        if len(page) < PAGE_SIZE:
            return members
        offset += len(page)


def list_all(path):
    """Follow next_cursor until the user-group endpoint has no more pages."""
    results, cursor = [], None
    while True:
        query = {"page_size": 100}
        if cursor:
            query["cursor"] = cursor
        page, _ = request("GET", path, query=query)
        results.extend(page["items"])
        cursor = page.get("next_cursor")
        if not cursor:
            return results


def normalize(name):
    return "".join(name.lower().split())


def parse_scim_name(name, sep, org_roles, workspaces, ws_roles):
    """Return (workspace_id, role_id) for a workspace-bearing group name, else None."""
    parts = name.split(sep)
    for k in range(1, len(parts) - 1):
        head = normalize(sep.join(parts[:k]))
        if not any(head.endswith(role) for role in org_roles):
            continue
        workspace = sep.join(parts[k:-1])
        role = normalize(parts[-1])
        if workspace in workspaces and role in ws_roles:
            return workspaces[workspace], ws_roles[role]
    return None


def org_roles_without_own_group(members, sep, org_roles):
    """SCIM only: org roles that workspace groups grant but no org-only group does."""
    names = {g["name"] for m in members for g in m.get("scim_groups") or []}
    granted, covered = set(), set()
    for name in names:
        parts = name.split(sep)
        head = normalize(sep.join(parts[:2]))
        role = next((r for r in org_roles if head.endswith(r)), None)
        if role is None:
            continue
        (covered if len(parts) <= 2 else granted).add(role)
    return sorted(org_roles[r] for r in granted - covered)


def legacy_groups(mode, prefix, sep, members, org_roles, workspaces, ws_roles):
    """Return {legacy name: (workspace_id, role_id, member emails)} and skipped names."""
    groups, skipped = {}, []
    if mode == "scim":
        names = sorted({g["name"] for m in members for g in m.get("scim_groups") or []})
        for name in names:
            target = parse_scim_name(name, sep, org_roles, workspaces, ws_roles)
            if target:
                emails = sorted(
                    m["email"]
                    for m in members
                    if name in {g["name"] for g in m.get("scim_groups") or []}
                )
                groups[name] = (*target, emails)
            elif len(name.split(sep)) > 2:
                skipped.append(name)
    else:
        for m in members:
            org_role = normalize(m["role_name"])
            if org_role in ("organizationadmin", "organizationadmins"):
                continue
            head = (
                prefix
                if prefix is not None and org_role in BUILTIN_ORG_ROLES
                else "LS" + sep
            )
            for w in m.get("workspace_memberships", []):
                name = head + sep.join(
                    [m["role_name"], w["workspace_name"], w["role_name"]]
                )
                entry = groups.setdefault(name, (w["workspace_id"], w["role_id"], []))
                entry[2].append(m["email"])
        for entry in groups.values():
            entry[2].sort()
    return groups, skipped


def plan_user_groups(groups, consolidate, sep, workspace_names, role_names):
    """Turn legacy groups into the user groups to create, merging identical member sets."""
    clusters = {}
    for name, (workspace_id, role_id, emails) in sorted(groups.items()):
        key = tuple(emails) if consolidate else name
        clusters.setdefault(key, []).append((name, workspace_id, role_id, emails))

    planned = []
    for cluster in clusters.values():
        merged = len(cluster) > 1
        grants = sorted(
            (workspace_names[w], role_names[r], w, r) for _, w, r, _ in cluster
        )
        name = (
            " ".join(f"{w}{sep}{r}" for w, r, _, _ in grants)[:MAX_NAME_LENGTH]
            if merged
            else cluster[0][0]
        )
        planned.append(
            {
                "name": name,
                "idp_group_name": name,
                "grants": [
                    {"workspace": w, "role": r, "workspace_id": wid, "role_id": rid}
                    for w, r, wid, rid in grants
                ],
                "members_from_idp_group": cluster[0][3],
                "merged_from": [legacy for legacy, _, _, _ in cluster]
                if merged
                else [],
                "idp_group_to_create": merged,
            }
        )
    return sorted(planned, key=lambda g: g["name"])


def generate_report(planned, existing, args, mode, sep, skipped, members, org_roles):
    """Mark each planned user group's status and derive the per-member and IdP views."""
    report = {
        "mode": mode,
        "separator": sep,
        "consolidate": not args.one_per_group,
        "plan": args.plan,
        "dry_run": not args.execute,
        "user_groups": planned,
        "idp_groups_to_create": [],
        "skipped": skipped,
        "org_roles_without_own_group": org_roles_without_own_group(
            members, sep, org_roles
        )
        if mode == "scim"
        else [],
        "affected_members": {},
    }
    for entry in planned:
        if entry["name"] in existing:
            entry["status"] = "exists"
        else:
            entry["status"] = "created" if args.execute else "planned"
        if entry["idp_group_to_create"]:
            report["idp_groups_to_create"].append(
                {
                    "name": entry["idp_group_name"],
                    "members": entry["members_from_idp_group"],
                }
            )
        for email in entry["members_from_idp_group"]:
            report["affected_members"].setdefault(email, []).append(
                {
                    "user_group": entry["name"],
                    "grants": [
                        g["workspace"] + " / " + g["role"] for g in entry["grants"]
                    ],
                }
            )
    return report


def create_user_group(entry):
    """Create the user group, add its workspace roles, link its IdP group, and return its id."""
    group, _ = request(
        "POST",
        USER_GROUPS,
        {
            "name": entry["name"],
            "description": "Migrated from IdP group "
            + ", ".join(entry["merged_from"] or [entry["name"]]),
        },
    )
    for g in entry["grants"]:
        request(
            "POST",
            f"{USER_GROUPS}/{group['id']}/workspaces",
            {"workspace_id": g["workspace_id"], "role_id": g["role_id"]},
        )
    request(
        "PATCH",
        f"{USER_GROUPS}/{group['id']}",
        {"idp_group_name": entry["idp_group_name"], "idp_sync_enabled": True},
    )
    return group["id"]


def delete_empty(report_path, dry_run):
    """Delete user groups the report names that have no members; leave every other group alone."""
    with open(report_path) as f:
        names = [g["name"] for g in json.load(f)["user_groups"]]
    existing = {g["name"]: g for g in list_all(USER_GROUPS)}
    result = {"dry_run": dry_run, "deleted": [], "kept": [], "not_found": []}
    for name in names:
        group = existing.get(name)
        if group is None:
            result["not_found"].append(name)
            continue
        members = list_all(f"{USER_GROUPS}/{group['id']}/members")
        if members:
            result["kept"].append({"name": name, "members": len(members)})
            continue
        print(f"{'would delete' if dry_run else 'deleting'} {name}", file=sys.stderr)
        if not dry_run:
            request("DELETE", f"{USER_GROUPS}/{group['id']}")
        result["deleted"].append(name)
    json.dump(result, sys.stdout, indent=2)
    print()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["scim", "sso", "auto"], default="auto")
    parser.add_argument(
        "--prefix",
        help="text before the organization role in your SSO group names, including its delimiter; default LS plus the separator",
    )
    parser.add_argument(
        "--one-per-group",
        action="store_true",
        help="create one user group per legacy group instead of merging identical member lists",
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="make changes; without it the script only reports what it would do",
    )
    parser.add_argument(
        "--delete-empty",
        metavar="REPORT",
        help="delete the user groups named in this report that have no members",
    )
    parser.add_argument(
        "--plan",
        help="report from an earlier dry run; its user groups are created as written",
    )
    args = parser.parse_args()
    if args.delete_empty:
        delete_empty(args.delete_empty, not args.execute)
        return

    info, _ = request("GET", "/api/v1/orgs/current/info")
    sep = info.get("scim_group_name_separator") or ":"
    roles, _ = request("GET", "/api/v1/orgs/current/roles")
    org_roles = {
        normalize(r["display_name"]): r["display_name"]
        for r in roles
        if r["access_scope"] == "organization"
    }
    ws_roles = {
        normalize(r["display_name"]): r["id"]
        for r in roles
        if r["access_scope"] == "workspace"
    }
    role_names = {
        r["id"]: r["display_name"] for r in roles if r["access_scope"] == "workspace"
    }
    tenants, _ = request("GET", "/api/v1/workspaces")
    workspaces = {t["display_name"]: t["id"] for t in tenants}
    workspace_names = {v: k for k, v in workspaces.items()}
    members = get_members()

    mode = args.mode
    if mode == "auto":
        mode = "scim" if any(m.get("scim_groups") for m in members) else "sso"
    groups, skipped = legacy_groups(
        mode, args.prefix, sep, members, org_roles, workspaces, ws_roles
    )
    planned = plan_user_groups(
        groups, not args.one_per_group, sep, workspace_names, role_names
    )
    if args.plan:
        with open(args.plan) as f:
            planned = json.load(f)["user_groups"]
        for entry in planned:
            entry.pop("status", None)
            entry.pop("user_group_id", None)

    existing = {g["name"] for g in list_all(USER_GROUPS)}
    report = generate_report(
        planned, existing, args, mode, sep, skipped, members, org_roles
    )

    for entry in report["user_groups"]:
        summary = ", ".join(g["workspace"] + " / " + g["role"] for g in entry["grants"])
        count = len(entry["members_from_idp_group"])
        verb = "creating" if entry["status"] == "created" else entry["status"] + ":"
        print(f"{verb} {entry['name']} -> {summary} ({count} members)", file=sys.stderr)
        if entry["status"] == "created":
            entry["user_group_id"] = create_user_group(entry)

    json.dump(report, sys.stdout, indent=2)
    print()


if __name__ == "__main__":
    try:
        main()
    except (HTTPError, URLError, ValueError, RuntimeError, KeyError) as error:
        detail = (
            error.read().decode(errors="replace")[:500]
            if isinstance(error, HTTPError)
            else ""
        )
        print(f"Error: {error} {detail}", file=sys.stderr)
        sys.exit(1)
# :snippet-end:
# :remove-start:
assert _CALLS == [], _CALLS
_report = {
    "user_groups": [
        {"name": "LS:Organization User:Prod:Editor"},
        {"name": "Unrelated"},
        {"name": "Missing"},
    ]
}
_report_path = _os.path.join(
    _os.path.dirname(_os.path.abspath(__file__)), ".delete-empty-report.json"
)
with open(_report_path, "w") as _f:
    _json.dump(_report, _f)
_sys.argv = [_sys.argv[0], "--delete-empty", _report_path]
main()
assert _CALLS == [], _CALLS
_sys.argv = [_sys.argv[0], "--delete-empty", _report_path, "--execute"]
main()
_os.remove(_report_path)
_sys.stdout = _real_stdout
_server.shutdown()
assert [c[1].rsplit("/", 1)[1] for c in _CALLS if c[0] == "DELETE"] == ["ug-0"], _CALLS
print(
    "✓ migrate-to-user-groups validated: one user group for the workspace group, none for the org-only group"
)
# :remove-end:
