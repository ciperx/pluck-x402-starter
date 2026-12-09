#!/usr/bin/env python3
"""
Pluck MCP client - stdlib only (no pip installs).

Talks to Pluck's official Streamable HTTP MCP server:
    https://plucklive.com/api/mcp      (server id: com.plucklive/pluck)

Commands
--------
  python pluck_mcp.py init                    # handshake, prints serverInfo + capabilities
  python pluck_mcp.py tools                   # list all 16 tool names + one-line descriptions
  python pluck_mcp.py call score_tiktok_hook hook="Wait until you see this"
  python pluck_mcp.py call verify_email email="hello@shopify.com"

Notes
-----
* The transport is plain JSON-RPC 2.0 over HTTP POST. The server currently answers
  application/json (not SSE) and does NOT return an Mcp-Session-Id header, so every
  call here is stateless and independent - one POST per JSON-RPC message.
* Free tier: the MCP server lets a handful of calls through per IP per window
  (witness the `x-pluck-free-remaining` header). When it is exhausted the call
  returns an x402 payment challenge instead of a result; this script prints the
  parsed challenge rather than pretending the call succeeded.
"""
import json
import sys
import time
import urllib.error
import urllib.request

MCP_URL = "https://plucklive.com/api/mcp"
ACCEPT = "application/json, text/event-stream"
UA = "pluck-mcp-starter/1.1 (+https://github.com/ciperx/pluck-x402-starter)"


def _post(payload, headers=None, timeout=45):
    body = json.dumps(payload).encode()
    req = urllib.request.Request(
        MCP_URL,
        data=body,
        method="POST",
        headers={
            "content-type": "application/json",
            "accept": ACCEPT,
            "user-agent": UA,
            **(headers or {}),
        },
    )
    started = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8", "replace")
            status = r.status
            hdrs = {k.lower(): v for k, v in r.getheaders()}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        status = e.code
        hdrs = {k.lower(): v for k, v in e.headers.items()}
    return status, hdrs, raw, round((time.time() - started) * 1000)


def rpc(method, params=None, ident=1):
    status, hdrs, raw, ms = _post(
        {"jsonrpc": "2.0", "id": ident, "method": method, "params": params or {}}
    )
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        data = {"_unparsed": raw[:2000]}
    return {
        "rpc": method,
        "httpStatus": status,
        "latencyMs": ms,
        "freeRemaining": hdrs.get("x-pluck-free-remaining"),
        "sessionId": hdrs.get("mcp-session-id"),
        "payload": data,
    }


def init():
    return rpc("initialize", {
        "protocolVersion": "2025-06-18",
        "capabilities": {},
        "clientInfo": {"name": "pluck-mcp-starter", "version": "1.1"},
    })


def tools():
    return rpc("tools/list", {})


def call(name, arguments):
    return rpc("tools/call", {"name": name, "arguments": arguments})


def _parse_kv(pairs):
    out = {}
    for p in pairs:
        if "=" not in p:
            raise SystemExit(f"argument must be key=value, got {p!r}")
        k, v = p.split("=", 1)
        out[k] = v
    return out


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "init"
    if cmd == "init":
        print(json.dumps(init(), indent=2))
    elif cmd == "tools":
        res = tools()
        ts = res["payload"].get("result", {}).get("tools", [])
        print(f"# {len(ts)} tools, http {res['httpStatus']}, {res['latencyMs']} ms")
        for t in ts:
            print(f"- {t['name']}: {(t.get('description') or '').strip()}")
    elif cmd == "call":
        if len(argv) < 3:
            raise SystemExit("usage: pluck_mcp.py call <tool_name> key=value ...")
        res = call(argv[2], _parse_kv(argv[3:]))
        print(json.dumps(res, indent=2))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
