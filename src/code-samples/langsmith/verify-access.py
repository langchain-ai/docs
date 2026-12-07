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
    {"id": "r-editor", "display_name": "Editor", "access_scope": "workspace"},
    {
        "id": "r-member",
        "display_name": "Workspace Member Only",
        "access_scope": "workspace",
    },
]
_TENANTS = [{"id": "w-prod", "display_name": "Prod"}]
_MEMBERS = [
    {
        "id": "i-a",
        "email": "a@example.com",
        "role_name": "Organization User",
        "workspace_memberships": [
            {
                "workspace_id": "w-prod",
                "workspace_name": "Prod",
                "role_id": "r-member",
                "role_name": "Workspace Member Only",
            }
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
    },
]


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
        if path.endswith("/orgs/current/roles"):
            return self._send(_ROLES)
        if path.endswith("/workspaces") and "/user-groups/" not in path:
            return self._send(_TENANTS)
        if path.endswith("/orgs/current/members"):
            return self._send(_MEMBERS, [("X-Members-List-All-Workspaces", "true")])
        if path.endswith("/user-groups"):
            return self._send({"items": [{"id": "ug-1", "name": "platform"}]})
        if path.endswith("/user-groups/ug-1/workspaces"):
            return self._send(
                {"items": [{"workspace_id": "w-prod", "role_id": "r-editor"}]}
            )
        if path.endswith("/user-groups/ug-1/members"):
            if "cursor=m2" in self.path:
                return self._send(
                    {"items": [{"identity_id": "i-a"}], "next_cursor": None}
                )
            return self._send(
                {"items": [{"identity_id": "i-zzz"}], "next_cursor": "m2"}
            )
        self.send_response(404)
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
# :snippet-start: verify-access-py
#!/usr/bin/env python3
import argparse
import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

PAGE_SIZE = 500
TIMEOUT = 30
MEMBER_ONLY_ROLE = "Workspace Member Only"
BASE_URL = os.environ["LANGSMITH_ENDPOINT"].rstrip("/")
HEADERS = {
    "X-API-Key": os.environ["LANGSMITH_API_KEY"],
    "X-Organization-Id": os.environ["LANGSMITH_ORGANIZATION_ID"],
}
USER_GROUPS = "/api/v1/platform/orgs/current/user-groups"


def get(path, query=None):
    url = BASE_URL + path + ("?" + urlencode(query) if query else "")
    with urlopen(Request(url, headers=HEADERS), timeout=TIMEOUT) as response:
        return json.load(response), response.headers


def list_all(path):
    """Follow next_cursor until the user-group endpoint has no more pages."""
    results, cursor = [], None
    while True:
        query = {"page_size": 100}
        if cursor:
            query["cursor"] = cursor
        page, _ = get(path, query)
        results.extend(page["items"])
        cursor = page.get("next_cursor")
        if not cursor:
            return results


def get_members():
    members, offset = [], 0
    while True:
        page, headers = get(
            "/api/v1/platform/orgs/current/members",
            {"active_is": "true", "limit": PAGE_SIZE, "offset": offset},
        )
        if headers.get("X-Members-List-All-Workspaces") != "true":
            raise RuntimeError(
                "Partial member list. Use an API key with organization:members:manage."
            )
        members.extend(page)
        if len(page) < PAGE_SIZE:
            return members
        offset += len(page)


def snapshot():
    members = get_members()
    roles = {r["id"]: r["display_name"] for r in get("/api/v1/orgs/current/roles")[0]}
    workspaces = {t["id"]: t["display_name"] for t in get("/api/v1/workspaces")[0]}
    group_roles = {}
    for group in list_all(USER_GROUPS):
        grants = [
            (workspaces[g["workspace_id"]], roles[g["role_id"]])
            for g in list_all(f"{USER_GROUPS}/{group['id']}/workspaces")
        ]
        for member in list_all(f"{USER_GROUPS}/{group['id']}/members"):
            for workspace, role in grants:
                group_roles.setdefault(member["identity_id"], {}).setdefault(
                    workspace, set()
                ).add(role)

    access = {}
    for m in members:
        per_workspace = {}
        for w in m["workspace_memberships"]:
            own = set() if w["role_name"] == MEMBER_ONLY_ROLE else {w["role_name"]}
            per_workspace[w["workspace_name"]] = own
        for workspace, group_set in group_roles.get(m["id"], {}).items():
            per_workspace.setdefault(workspace, set()).update(group_set)
        access[m["email"]] = {
            "org_role": m["role_name"],
            "workspaces": {w: sorted(r) for w, r in sorted(per_workspace.items())},
        }
    return access


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--before",
        help="snapshot JSON written by an earlier run; prints a diff and exits 1 on change",
    )
    args = parser.parse_args()

    now = snapshot()
    json.dump(now, sys.stdout, indent=2)
    print()
    if not args.before:
        return
    before = json.load(open(args.before))
    changed = False
    for email in sorted(set(before) | set(now)):
        if before.get(email) != now.get(email):
            changed = True
            print(
                f"CHANGED {email}: {before.get(email)} -> {now.get(email)}",
                file=sys.stderr,
            )
    print("access unchanged" if not changed else "access changed", file=sys.stderr)
    sys.exit(1 if changed else 0)


if __name__ == "__main__":
    try:
        main()
    except (HTTPError, URLError, ValueError, RuntimeError, KeyError) as error:
        print(f"Error: {error}", file=sys.stderr)
        sys.exit(1)
# :snippet-end:
# :remove-start:
_sys.stdout = _real_stdout
_access = snapshot()
_server.shutdown()
assert _access["a@example.com"]["workspaces"] == {"Prod": ["Editor"]}, _access
assert _access["b@example.com"]["workspaces"] == {"Prod": ["Editor"]}, _access
print(
    "✓ verify-access validated: a member-only row whose user group membership is on page 2 reads as Editor"
)
# :remove-end:
