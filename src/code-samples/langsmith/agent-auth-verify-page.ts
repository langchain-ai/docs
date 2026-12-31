// :remove-start:
import assert from "node:assert/strict";
import { once } from "node:events";
import {
  createServer,
  type IncomingMessage,
  type ServerResponse,
} from "node:http";

// `npx tsx langsmith/agent-auth-verify-page.ts serve` runs the page on PORT
// (default 8000) against your LANGSMITH_* variables, signing in as DEMO_USER at
// /sign-in. With no argument, the file tests the page against a stand-in
// confirm endpoint.
const SERVE = process.argv[2] === "serve";

const API_KEY = "docs-test-service-key";
const WORKSPACE_ID = "00000000-0000-4000-8000-000000000001";
const OWNER = "myapp:user-123";
const PROVIDER_URL = "https://provider.example/authorize?state=docs-test";
const WAITING_SESSION = "01938f2e-7a4c-7b1d-8e2f-3a4b5c6d7e01";
const OTHER_SESSION = "01938f2e-7a4c-7b1d-8e2f-3a4b5c6d7e02";
const NO_PERMISSION_SESSION = "01938f2e-7a4c-7b1d-8e2f-3a4b5c6d7e03";
const NO_PERMISSION_DETAIL =
  "confirming a connect link requires workspaces:credentials:use or agent-auth-credentials:use";
const sessions = new Map([
  [WAITING_SESSION, "waiting"],
  [OTHER_SESSION, "waiting"],
  [NO_PERMISSION_SESSION, "no-permission"],
]);
const confirmRequests: {
  sessionId: string;
  headers: IncomingMessage["headers"];
  body: string;
}[] = [];

function reply(res: ServerResponse, status: number, payload: object) {
  const isError = status >= 400;
  res.writeHead(status, {
    "Content-Type": isError ? "application/problem+json" : "application/json",
    "Cache-Control": "no-store",
  });
  res.end(JSON.stringify(isError ? { status, ...payload } : payload));
}

async function confirmFixture(req: IncomingMessage, res: ServerResponse) {
  const match =
    /^\/v1\/agent-auth\/oauth-authorization-sessions\/([^/]+)\/confirmation$/.exec(
      req.url ?? "",
    );
  if (req.method !== "POST" || !match) return reply(res, 404, { detail: "not found" });
  let body = "";
  for await (const chunk of req) body += chunk;
  const sessionId = match[1];
  confirmRequests.push({ sessionId, headers: req.headers, body });
  if (req.headers["x-api-key"] !== API_KEY || req.headers["x-tenant-id"] !== WORKSPACE_ID) {
    return reply(res, 403, { detail: "unexpected key or workspace" });
  }
  const identity = req.headers["x-langsmith-identity"];
  if (identity === undefined) {
    return reply(res, 400, { detail: "the signed-in user is required" });
  }
  const state = sessions.get(sessionId);
  if (state === undefined) {
    return reply(res, 404, { detail: "OAuth authorization session not found" });
  }
  if (state === "no-permission") {
    return reply(res, 403, { detail: NO_PERMISSION_DETAIL });
  }
  if (state !== "waiting") {
    return reply(res, 409, {
      detail: "OAuth authorization session is not waiting for confirmation",
    });
  }
  if (identity !== OWNER) {
    sessions.set(sessionId, "failed");
    return reply(res, 403, { detail: "the user is not the session's owner" });
  }
  sessions.set(sessionId, "confirmed");
  return reply(res, 200, { url: PROVIDER_URL });
}

const fixture = createServer(confirmFixture);
if (!SERVE) {
  fixture.listen(0, "127.0.0.1");
  await once(fixture, "listening");
  const address = fixture.address();
  assert.ok(address && typeof address !== "string");
  process.env.LANGSMITH_ENDPOINT = `http://127.0.0.1:${address.port}`;
  process.env.LANGSMITH_API_KEY = API_KEY;
  process.env.LANGSMITH_WORKSPACE_ID = WORKSPACE_ID;
}
// :remove-end:

// :snippet-start: agent-auth-verify-page-js
// :codegroup-tab: TypeScript
import { Hono, type Context } from "hono";
import { getCookie } from "hono/cookie";

const LANGSMITH_ENDPOINT = process.env.LANGSMITH_ENDPOINT!;
const LANGSMITH_API_KEY = process.env.LANGSMITH_API_KEY!;
const LANGSMITH_WORKSPACE_ID = process.env.LANGSMITH_WORKSPACE_ID!;
const UUID_PATTERN =
  /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

function getSignedInUser(c: Context): string | undefined {
  // Stand-in for your app's session lookup. Never trust a raw cookie like this.
  return getCookie(c, "demo_user");
}

const app = new Hono();

app.get("/agent-auth/verify", async (c) => {
  const sessionId = c.req.query("session_id") ?? "";
  if (!UUID_PATTERN.test(sessionId)) {
    return c.html("This link is not valid.", 400);
  }

  const userId = getSignedInUser(c);
  if (userId === undefined) {
    const { pathname, search } = new URL(c.req.url);
    const next = new URLSearchParams({ next: pathname + search });
    return c.redirect(`/sign-in?${next}`, 303);
  }

  const response = await fetch(
    `${LANGSMITH_ENDPOINT}/v1/agent-auth/oauth-authorization-sessions/` +
      `${sessionId}/confirmation`,
    {
      method: "POST",
      headers: {
        "X-Api-Key": LANGSMITH_API_KEY,
        "X-Tenant-Id": LANGSMITH_WORKSPACE_ID,
        "X-LangSmith-Identity": `myapp:${userId}`,
      },
    },
  );

  if (response.status === 200) {
    const { url } = (await response.json()) as { url: string };
    return c.redirect(url, 303);
  }
  if (response.status === 403) {
    const { detail } = (await response.json()) as { detail?: string };
    if (detail === "the user is not the session's owner") {
      return c.html(
        "This link belongs to someone else. Ask for your own link to connect your account.",
        403,
      );
    }
  }
  return c.html("Something went wrong. Ask for a new link and try again.", 502);
});
// :snippet-end:

// :remove-start:
if (SERVE) {
  const { serve } = await import("@hono/node-server");
  const { setCookie } = await import("hono/cookie");
  app.get("/sign-in", (c) => {
    let next = c.req.query("next") ?? "/";
    if (!next.startsWith("/") || next.startsWith("//")) next = "/";
    setCookie(c, "demo_user", process.env.DEMO_USER ?? "user-123", {
      httpOnly: true,
      sameSite: "Lax",
    });
    return c.redirect(next, 303);
  });
  serve({ fetch: app.fetch, hostname: "127.0.0.1", port: Number(process.env.PORT ?? 8000) });
} else {
  try {
    const verifyUrl = (id: string) => `/agent-auth/verify?session_id=${id}`;
    const as = (user: string) => ({ headers: { Cookie: `demo_user=${user}` } });

    let result = await app.request(verifyUrl(WAITING_SESSION));
    assert.equal(result.status, 303);
    assert.equal(
      result.headers.get("location"),
      `/sign-in?${new URLSearchParams({ next: verifyUrl(WAITING_SESSION) })}`,
    );

    result = await app.request(verifyUrl("not-a-uuid"), as("user-123"));
    assert.equal(result.status, 400);
    assert.equal(confirmRequests.length, 0);

    result = await app.request(verifyUrl(WAITING_SESSION), as("user-123"));
    assert.equal(result.status, 303);
    assert.equal(result.headers.get("location"), PROVIDER_URL);
    const sent = confirmRequests.at(-1)!;
    assert.equal(sent.sessionId, WAITING_SESSION);
    assert.equal(sent.headers["x-langsmith-identity"], OWNER);
    assert.equal(sent.body, "");

    result = await app.request(verifyUrl(WAITING_SESSION), as("user-123"));
    assert.equal(result.status, 502);
    assert.match(await result.text(), /Something went wrong/);

    result = await app.request(verifyUrl(OTHER_SESSION), as("user-456"));
    assert.equal(result.status, 403);
    assert.match(await result.text(), /belongs to someone else/);
    assert.equal(sessions.get(OTHER_SESSION), "failed");

    result = await app.request(verifyUrl(NO_PERMISSION_SESSION), as("user-123"));
    assert.equal(result.status, 502);
    assert.match(await result.text(), /Something went wrong/);

    console.log("✓ agent-auth-verify-page: 303 redirect, both 403s, and 409 handled");
  } finally {
    const closed = once(fixture, "close");
    fixture.close();
    fixture.closeAllConnections();
    await closed;
  }
}
// :remove-end:
