# Pluck x402 starter (Base USDC) — ecommerce / TikTok Shop agent template

A small, runnable Python client for **[Pluck](https://plucklive.com)**'s pay-per-call agent APIs, plus
the MCP install line for the official server. Pluck exposes 16 endpoints over **x402 v2 on Base**
(`eip155:8453`, USDC `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913`) at $0.002–$0.05 per call:
URL-to-Markdown, DNS/MX email verify, domain intel, GitHub repo, Reddit thread, Shopify product
extract, SEO/GEO audit, TikTok Shop hook scorer.

- Product: <https://plucklive.com>
- API list: <https://plucklive.com/agents>
- Docs for agents: <https://plucklive.com/agents>

## 1. MCP (fastest path)

```bash
claude mcp add --transport http pluck https://plucklive.com/api/mcp
```

Server id: `com.plucklive/pluck` (Streamable HTTP). Then ask your agent for a tool by name, e.g.
`score_hook` or `url_markdown`.

## 2. Raw x402 (this repo)

```bash
pip install -r requirements.txt

# 1. Show the live 402 challenge and the parsed payment requirements
python pluck_x402.py challenge score-hook hook="Stop buying bitter brown matcha"

# 2. Inspect and pay a $0.002 call from your own Base wallet
export PLUCK_PRIVATE_KEY=0x...            # wallet holding Base USDC
python pluck_x402.py pay url-markdown url=https://plucklive.com

# 3. Paid call, one shot (score a TikTok Shop hook, $0.01)
python pluck_x402.py pay score-hook hook="POV: your sunscreen is why your makeup slides off"
```

`challenge` needs no wallet, no key, no account: it only reads the 402 body. `pay` signs an
EIP-3009 `TransferWithAuthorization` for the exact amount the server asked for and retries the same
URL with the `X-PAYMENT` header — no API key, no account, no Stripe.

## Sample output (captured live, 2026-12-09)

`samples/score-hook-402.json` and `samples/url-markdown-402.json` are raw responses from
`plucklive.com` on 2026-12-09, unedited. What the parser extracts from them:

```
score-hook    HTTP 402  x402 v2  eip155:8453  10000 base units ($0.010)  payTo 0xF6e3166B...
url-markdown  HTTP 402  x402 v2  eip155:8453   2000 base units ($0.002)  payTo 0xF6e3166B...
```

The 402 body also carries a `bazaar` extension describing the input/output shape, e.g. for
`score-hook`: `{"score": 3, "verdict": "viral", "engine": "gemini-decision-1", "latencyMs": 185}`.

## Honest notes / rough edges

- Prices are quoted per call in base units inside `accepts[0].amount`; `amount / 1e6` is USD.
- `www-authenticate` advertises a Tempo (`method="tempo"`) rail as well as the Base USDC rail; this
  client only implements the EVM/Family-A exact scheme, so a 402 with only `tempo` offers will fail
  loudly instead of silently.
- The payment window is short (`maxTimeoutSeconds: 300`). Sign and retry immediately.
- `/api/v1/*` "preview mirrors" were advertised in the bounty text but return 404 as of 2026-12-09,
  so this repo talks to `/api/x402/*` directly and treats the 402 as data.

## License

MIT — see `LICENSE`.

Built as an open-source example for a Pluck Taskmarket bounty.
