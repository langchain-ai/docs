# :remove-start:
import json
import os
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# `python agent-auth-verify-page.py serve` runs the page on PORT (default 8000)
# against your LANGSMITH_* variables, signing in as DEMO_USER at /sign-in.
# With no argument, the file tests the page against a stand-in confirm endpoint.
SERVE = sys.argv[1:] == ["serve"]

API_KEY = "docs-test-service-key"
WORKSPACE_ID = "00000000-0000-4000-8000-000000000001"
OWNER = "myapp:user-123"
PROVIDER_URL = "https://provider.example/authorize?state=docs-test"
WAITING_SESSION = "01938f2e-7a4c-7b1d-8e2f-3a4b5c6d7e01"
OTHER_SESSION = "01938f2e-7a4c-7b1d-8e2f-3a4b5c6d7e02"
NO_PERMISSION_SESSION = "01938f2e-7a4c-7b1d-8e2f-3a4b5c6d7e03"
NO_PERMISSION_DETAIL = (
    "confirming a connect link requires workspaces:credentials:use or "
    "agent-auth-credentials:use"
)
sessions = {
    WAITING_SESSION: "waiting",
    OTHER_SESSION: "waiting",
    NO_PERMISSION_SESSION: "no-permission",
}
confirm_requests = []


class ConfirmFixture(BaseHTTPRequestHandler):
    def do_POST(self):
        prefix = "/v1/agent-auth/oauth-authorization-sessions/"
        session_id, _, suffix = self.path.removeprefix(prefix).partition("/")
        if not self.path.startswith(prefix) or suffix != "confirmation":
            self.reply(404, {"detail": "not found"})
            return
        body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
        confirm_requests.append((session_id, dict(self.headers), body))
        if (
            self.headers.get("X-Api-Key") != API_KEY
            or self.headers.get("X-Tenant-Id") != WORKSPACE_ID
        ):
            self.reply(403, {"detail": "unexpected key or workspace"})
            return
        identity = self.headers.get("X-LangSmith-Identity")
        if identity is None:
            self.reply(400, {"detail": "the signed-in user is required"})
            return
        if session_id not in sessions:
            self.reply(404, {"detail": "OAuth authorization session not found"})
            return
        if sessions[session_id] == "no-permission":
            self.reply(403, {"detail": NO_PERMISSION_DETAIL})
            return
        if sessions[session_id] != "waiting":
            detail = "OAuth authorization session is not waiting for confirmation"
            self.reply(409, {"detail": detail})
            return
        if identity != OWNER:
            sessions[session_id] = "failed"
            self.reply(403, {"detail": "the user is not the session's owner"})
            return
        sessions[session_id] = "confirmed"
        self.reply(200, {"url": PROVIDER_URL})

    def reply(self, status, payload):
        data = json.dumps({"status": status, **payload} if status >= 400 else payload)
        self.send_response(status)
        self.send_header(
            "Content-Type",
            "application/problem+json" if status >= 400 else "application/json",
        )
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data.encode())

    def log_message(self, *args):
        pass


if not SERVE:
    fixture = ThreadingHTTPServer(("127.0.0.1", 0), ConfirmFixture)
    threading.Thread(target=fixture.serve_forever, daemon=True).start()
    os.environ.update(
        {
            "LANGSMITH_ENDPOINT": f"http://127.0.0.1:{fixture.server_port}",
            "LANGSMITH_API_KEY": API_KEY,
            "LANGSMITH_WORKSPACE_ID": WORKSPACE_ID,
        }
    )
# :remove-end:

# :snippet-start: agent-auth-verify-page-py
# :codegroup-tab: Python
import os
from urllib.parse import urlencode
from uuid import UUID

import httpx
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import HTMLResponse, RedirectResponse, Response
from starlette.routing import Route

LANGSMITH_ENDPOINT = os.environ["LANGSMITH_ENDPOINT"]
LANGSMITH_API_KEY = os.environ["LANGSMITH_API_KEY"]
LANGSMITH_WORKSPACE_ID = os.environ["LANGSMITH_WORKSPACE_ID"]


def get_signed_in_user(request: Request) -> str | None:
    # Stand-in for your app's session lookup. Never trust a raw cookie like this.
    return request.cookies.get("demo_user")


async def verify(request: Request) -> Response:
    try:
        session_id = UUID(request.query_params.get("session_id", ""))
    except ValueError:
        return HTMLResponse("This link is not valid.", status_code=400)

    user_id = get_signed_in_user(request)
    if user_id is None:
        next_url = f"{request.url.path}?{request.url.query}"
        return RedirectResponse(
            f"/sign-in?{urlencode({'next': next_url})}", status_code=303
        )

    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{LANGSMITH_ENDPOINT}/v1/agent-auth/oauth-authorization-sessions/"
            f"{session_id}/confirmation",
            headers={
                "X-Api-Key": LANGSMITH_API_KEY,
                "X-Tenant-Id": LANGSMITH_WORKSPACE_ID,
                "X-LangSmith-Identity": f"myapp:{user_id}",
            },
        )

    if response.status_code == 200:
        return RedirectResponse(response.json()["url"], status_code=303)
    if (
        response.status_code == 403
        and response.json().get("detail") == "the user is not the session's owner"
    ):
        return HTMLResponse(
            "This link belongs to someone else. Ask for your own link to connect "
            "your account.",
            status_code=403,
        )
    return HTMLResponse(
        "Something went wrong. Ask for a new link and try again.", status_code=502
    )


app = Starlette(routes=[Route("/agent-auth/verify", verify)])
# :snippet-end:

# :remove-start:
if SERVE:
    import uvicorn

    async def demo_sign_in(request: Request) -> Response:
        next_url = request.query_params.get("next", "/")
        if not next_url.startswith("/") or next_url.startswith("//"):
            next_url = "/"
        response = RedirectResponse(next_url, status_code=303)
        demo_user = os.environ.get("DEMO_USER", "user-123")
        response.set_cookie("demo_user", demo_user, httponly=True, samesite="lax")
        return response

    app.router.routes.append(Route("/sign-in", demo_sign_in))
    uvicorn.run(app, host="127.0.0.1", port=int(os.environ.get("PORT", "8000")))
    sys.exit(0)

from starlette.testclient import TestClient

anonymous = TestClient(app, follow_redirects=False)
owner = TestClient(app, follow_redirects=False, cookies={"demo_user": "user-123"})
other = TestClient(app, follow_redirects=False, cookies={"demo_user": "user-456"})
verify_url = "/agent-auth/verify?session_id={}"

result = anonymous.get(verify_url.format(WAITING_SESSION))
assert result.status_code == 303
assert result.headers["location"] == "/sign-in?" + urlencode(
    {"next": verify_url.format(WAITING_SESSION)}
)

result = owner.get(verify_url.format("not-a-uuid"))
assert result.status_code == 400
assert not confirm_requests

result = owner.get(verify_url.format(WAITING_SESSION))
assert result.status_code == 303
assert result.headers["location"] == PROVIDER_URL
session_id, headers, body = confirm_requests[-1]
assert session_id == WAITING_SESSION
assert headers["X-LangSmith-Identity"] == OWNER
assert body == b""

result = owner.get(verify_url.format(WAITING_SESSION))
assert result.status_code == 502
assert "Something went wrong" in result.text

result = other.get(verify_url.format(OTHER_SESSION))
assert result.status_code == 403
assert "belongs to someone else" in result.text
assert sessions[OTHER_SESSION] == "failed"

result = owner.get(verify_url.format(NO_PERMISSION_SESSION))
assert result.status_code == 502
assert "Something went wrong" in result.text

fixture.shutdown()
print("✓ agent-auth-verify-page: 303 redirect, both 403s, and 409 handled")
# :remove-end:
