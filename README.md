# Pluck x402 starter (Base USDC) — ecommerce / TikTok Shop agent template

A small, runnable Python client for **[Pluck](https://plucklive.com)**'s pay-per-call agent APIs,
plus a stdlib-only client for the official Streamable HTTP **MCP** server. Pluck exposes 16
endpoints over **x402 v2 on Base** (`eip155:8453`, USDC `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`)
at $0.002–$0.05 per call, and the same 16 tools over MCP.

- Product: <https://plucklive.com>
- API list: <https://plucklive.com/agents>
- Pricing / one-time Pro pass: <https://plucklive.com/pricing>

| File | What it does | Deps |
|---|---|---|
| `pluck_mcp.py` | `initialize` / `tools/list` / `tools/call` against `https://plucklive.com/api/mcp` | none (stdlib) |
| `pluck_x402.py` | reads a live HTTP 402 challenge, and pays it with EIP-3009 `TransferWithAuthorization` | `requests`, `eth-account` |
| `samples/` | raw responses captured live from plucklive.com (unedited) | — |

## 1. MCP (fastest path, no wallet)

```bash
claude mcp add --transport http pluck https://plucklive.com/api/mcp
# server id: com.plucklive/pluck (Streamable HTTP, JSON-RPC 2.0 over POST)
```

Without an MCP host, the stdlib client is enough:

```bash
python pluck_mcp.py init                      # -> serverInfo pluck-mcp 1.2.0, protocol 2025-06-18
python pluck_mcp.py tools                     # -> all 16 tool names + descriptions
python pluck_mcp.py call score_tiktok_hook hook="Wait until you see what this does to your kitchen counter"
python pluck_mcp.py call verify_email email="hello@shopify.com"
python pluck_mcp.py call extract_url_markdown url="https://plucklive.com/agents"
```

## 2. Raw x402 (pay per call from your own wallet)

```bash
pip install -r requirements.txt

# read the live 402 challenge, no wallet needed — the 402 body IS the API contract
python pluck_x402.py challenge score-hook "hook=Stop buying bitter brown matcha"

# pay a $0.002 call from a wallet holding Base USDC
export PLUCK_PRIVATE_KEY=0x...
python pluck_x402.py pay url-markdown "url=https://plucklive.com"
```

`challenge` needs no key, no account: it parses `accepts[0]` (network, asset, amount, payTo,
`maxTimeoutSeconds`) and prints `amount/1e6` as USD. `pay` signs an EIP-3009 authorization for
exactly the quoted amount and retries the same URL with the `X-PAYMENT` header. No API key, no
Stripe, no signup.

## 3. Sample output captured live (2026-12-09 UTC)

`score-hook` x402 challenge, parsed by `pluck_x402.py challenge` (`samples/score-hook-402.txt`):

```
score-hook   HTTP 402  x402 v2  eip155:8453  10000 base units ($0.010)  payTo 0xF6e3166B...
url-markdown HTTP 402  x402 v2  eip155:8453   2000 base units ($0.002)  payTo 0xF6e3166B...
```

MCP `tools/call score_tiktok_hook` (`samples/score_hook.json`):

```json
{"score":1.69,"verdict":"strong",
 "probabilities":{"0":0.0984,"1":0.2956,"2":0.4250,"3":0.1811},
 "engine":"gemini-decision-1","latencyMs":199,
 "x402Endpoint":"https://plucklive.com/api/x402/score-hook"}
```

MCP `tools/call verify_email` (`samples/email_verify.json`):

```json
{"email":"hello@shopify.com","validSyntax":true,"deliverableLikely":true,
 "domain":"shopify.com","mxFound":true,"nullMx":false,
 "mxRecords":["aspmx.l.google.com","alt1.aspmx.l.google.com","alt2.aspmx.l.google.com","alt4.aspmx.l.google.com","alt3.aspmx.l.google.com"],
 "disposable":false,"freeProvider":false,"roleAccount":true,
 "emailProvider":"Google Workspace","score":90,"verdict":"deliverable_role","latencyMs":2}
```

MCP `tools/call extract_url_markdown` on `https://plucklive.com/agents`
(`samples/url_markdown_agents.json`, 4,313 chars of markdown extracted in 425 ms):

```json
{"url":"https://plucklive.com/agents",
 "title":"Pluck for AI Agents: x402 Base USDC APIs, MCP Server & A2A Card",
 "description":"Pay-per-call TikTok Shop hook scoring, viral script generation, CRO product page audits, and Shopify URL scraping over x402 v2 Base mainnet USDC and Streamable HTTP MCP.",
 "canonical":"https://plucklive.com/agents",
 "headings":["# Ec..."]}
```

`samples/tools-list.txt` holds the full 16-tool catalogue straight from `tools/list`.

## 4. Honest notes / rough edges found while building this

- **Tool names differ from the marketing copy.** `/agents` and the bounty text say
  `score_hook` / `url_markdown`; the live MCP registry says `score_tiktok_hook` /
  `extract_url_markdown`. Call `tools/list` before `tools/call` — the names are the contract.
- **`/api/v1/*` is not a JSON preview mirror (any more).** Those paths return HTTP 200 with
  `content-type: text/html` and a 2,543-byte Next.js shell, plus an `x-pluck-free-remaining`
  counter header. Parse the body, not the status code. The real JSON lives behind
  `/api/x402/*` (402 + challenge) or `/api/mcp` (JSON-RPC).
- **The MCP server is stateless.** No `Mcp-Session-Id` is returned, and `initialize` is not
  required before `tools/call`; one POST per message works. Clients that insist on a session
  handshake should still send `initialize` first (this client does).
- **Free-tier quota is per IP and invisible in the JSON.** Several calls in a row start
  returning an `isError` text payload instead of a result — re-read
  `x-pluck-free-remaining` on `/api/v1/*`, or pay the $0.002 through x402 for reliability.
- **`extract_url_markdown` fails on POST-only endpoints.** Pointing it at
  `https://plucklive.com/api/mcp` returns `Could not fetch URL (HTTP 405)` — expected, but it
  is an unhelpful error message; a `method not allowed, try a GET-able page` hint would help.
- **Prices are base units.** `accepts[0].amount / 1e6` is USD. A 402 can advertise several
  rails (Base USDC `exact`, Tempo `tempo` via `www-authenticate`); this repo implements only the
  EVM exact scheme and fails loudly on the rest instead of silently.
- **Payment window is short** (`maxTimeoutSeconds: 300`). Sign and retry immediately.

## 5. License

MIT — see `LICENSE`.

Built as an open-source example for a Pluck Taskmarket bounty.
