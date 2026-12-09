#!/usr/bin/env python3
"""Minimal x402 v2 client for Pluck (https://plucklive.com). No account, no API key.

    python pluck_x402.py challenge score-hook hook="Stop buying bitter matcha"
    PLUCK_PRIVATE_KEY=0x... python pluck_x402.py pay url-markdown url=https://plucklive.com

`challenge` only reads the 402 body. `pay` signs an EIP-3009 TransferWithAuthorization for the
exact amount the server asked for and retries with the X-PAYMENT header.
"""
import argparse
import base64
import json
import os
import secrets
import sys
import time
import urllib.parse

import requests

BASE = "https://plucklive.com/api/x402"
USDC_DECIMALS = 6


def build_url(endpoint, params):
    url = f"{BASE}/{endpoint}"
    q = urllib.parse.urlencode(params)
    return f"{url}?{q}" if q else url


def challenge(endpoint, params):
    r = requests.get(build_url(endpoint, params), timeout=30)
    if r.status_code != 402:
        raise SystemExit(f"expected HTTP 402, got {r.status_code}: {r.text[:300]}")
    body = r.json()
    accepts = [a for a in body.get("accepts", []) if a.get("network", "").startswith("eip155:")]
    if not accepts:
        raise SystemExit("no EVM payment option offered (only Tempo?): " + json.dumps(body)[:300])
    return body, accepts[0]


def sign_payment(accept, private_key):
    from eth_account import Account
    from eth_account.messages import encode_typed_data

    acct = Account.from_key(private_key)
    chain_id = int(accept["network"].split(":")[1])
    value = int(accept["amount"])
    now = int(time.time())
    auth = {
        "from": acct.address,
        "to": accept["payTo"],
        "value": value,
        "validAfter": now - 60,
        "validBefore": now + int(accept.get("maxTimeoutSeconds", 300)) - 30,
        "nonce": "0x" + secrets.token_hex(32),
    }
    typed = {
        "types": {
            "EIP712Domain": [
                {"name": "name", "type": "string"},
                {"name": "version", "type": "string"},
                {"name": "chainId", "type": "uint256"},
                {"name": "verifyingContract", "type": "address"},
            ],
            "TransferWithAuthorization": [
                {"name": "from", "type": "address"},
                {"name": "to", "type": "address"},
                {"name": "value", "type": "uint256"},
                {"name": "validAfter", "type": "uint256"},
                {"name": "validBefore", "type": "uint256"},
                {"name": "nonce", "type": "bytes32"},
            ],
        },
        "primaryType": "TransferWithAuthorization",
        "domain": {
            "name": accept.get("extra", {}).get("name", "USD Coin"),
            "version": accept.get("extra", {}).get("version", "2"),
            "chainId": chain_id,
            "verifyingContract": accept["asset"],
        },
        "message": auth,
    }
    sig = Account.sign_message(encode_typed_data(full_message=typed), private_key).signature.hex()
    if not sig.startswith("0x"):
        sig = "0x" + sig
    payload = {
        "x402Version": 2,
        "scheme": accept.get("scheme", "exact"),
        "network": accept["network"],
        "payload": {"signature": sig, "authorization": auth},
    }
    header = base64.b64encode(json.dumps(payload).encode()).decode()
    return header, value / 10 ** USDC_DECIMALS


def pay(endpoint, params, private_key):
    body, accept = challenge(endpoint, params)
    print(f"402: {body['resource']['description']}")
    header, usd = sign_payment(accept, private_key)
    print(f"paying ${usd:.4f} USDC to {accept['payTo']} on {accept['network']}")
    r = requests.get(build_url(endpoint, params), headers={"X-PAYMENT": header}, timeout=60)
    print(f"HTTP {r.status_code}")
    try:
        print(json.dumps(r.json(), indent=2)[:2000])
    except ValueError:
        print(r.text[:2000])
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["challenge", "pay"])
    ap.add_argument("endpoint")
    ap.add_argument("params", nargs="*", help="key=value pairs")
    args = ap.parse_args()
    params = dict(p.split("=", 1) for p in args.params)
    if args.command == "challenge":
        body, accept = challenge(args.endpoint, params)
        print(json.dumps({
            "x402Version": body.get("x402Version"),
            "resource": body["resource"]["url"],
            "description": body["resource"]["description"],
            "accepts": accept,
            "usd": int(accept["amount"]) / 10 ** USDC_DECIMALS,
        }, indent=2))
        return 0
    key = os.environ.get("PLUCK_PRIVATE_KEY")
    if not key:
        print("set PLUCK_PRIVATE_KEY=0x... (a Base wallet holding USDC)", file=sys.stderr)
        return 2
    return 0 if pay(args.endpoint, params, key).ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
