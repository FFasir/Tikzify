"""Quick Anthropic (Claude) connectivity / permission check.

This project stores online model API keys per-user in DB (user_provider_keys).
So this script supports two modes:

1) Env var mode (recommended for quick checks)
     - Reads API key from env ANTHROPIC_API_KEY

2) DB mode (matches how the app runs)
     - Looks up the current user's stored key from DB and decrypts it
         using the same SECRET_KEY-based Fernet logic.

It then sends a tiny Messages API request (no images) and prints:
- status code
- request_id (if present)
- error type/message

Usage (PowerShell):
    # Option A: env var
    $env:ANTHROPIC_API_KEY = "sk-ant-..."
    conda run -n TikZ-llava-1.5-7b --no-capture-output python src/scripts/check_anthropic_key.py

    # Option B: DB (use the same user that configured key in UI)
    conda run -n TikZ-llava-1.5-7b --no-capture-output python src/scripts/check_anthropic_key.py --username yourname

Optional env vars:
    ANTHROPIC_API_URL = https://api.anthropic.com/v1/messages
    ANTHROPIC_MODEL   = claude-3-haiku-20240307
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from typing import Any

import httpx


def _mask_key(key: str) -> str:
    key = (key or "").strip()
    if not key:
        return "(empty)"
    if len(key) <= 10:
        return key[0] + "***"
    return key[:6] + "..." + key[-4:]


def _load_key_from_env() -> str:
    return (os.environ.get("ANTHROPIC_API_KEY") or "").strip()


async def _load_key_from_db(username: str | None, email: str | None, user_id: int | None) -> str:
    # Match other scripts: ensure `src` is on sys.path
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    from sqlalchemy import select

    from app.database import AsyncSessionLocal
    from app.models.user import User
    from app.models.user_provider_key import UserProviderKey
    from app.utils.secret_crypto import decrypt_secret

    if user_id is None and not username and not email:
        raise ValueError("Please provide --user-id or --username or --email for DB mode")

    async with AsyncSessionLocal() as session:
        if user_id is not None:
            u_stmt = select(User).where(User.id == int(user_id))
        elif username:
            u_stmt = select(User).where(User.username == str(username))
        else:
            u_stmt = select(User).where(User.email == str(email))

        u_res = await session.execute(u_stmt)
        user = u_res.scalars().first()
        if not user:
            raise RuntimeError("User not found in DB")

        k_stmt = select(UserProviderKey.api_key_encrypted).where(
            UserProviderKey.user_id == int(user.id),
            UserProviderKey.provider == "anthropic",
        )
        k_res = await session.execute(k_stmt)
        stored = k_res.scalar()

    api_key = decrypt_secret(stored) if stored else ""
    return (api_key or "").strip()


def _parse_body(r: httpx.Response) -> Any:
    ct = (r.headers.get("content-type") or "").lower()
    body_text = r.text or ""
    if "application/json" in ct:
        try:
            return r.json()
        except Exception:
            return body_text
    return body_text


def _print_error(body: Any, request_id: str) -> None:
    if isinstance(body, dict) and isinstance(body.get("error"), dict):
        err = body.get("error")
        print("error.type:", err.get("type"))
        print("error.message:", err.get("message"))
        rid = body.get("request_id")
        if rid and not request_id:
            print("request_id:", rid)
    else:
        print("body:", body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)[:1000])


async def main_async() -> int:
    parser = argparse.ArgumentParser(description="Check Anthropic Messages API connectivity")
    parser.add_argument("--username", default=None)
    parser.add_argument("--email", default=None)
    parser.add_argument("--user-id", type=int, default=None)
    args = parser.parse_args()

    url = (os.environ.get("ANTHROPIC_API_URL") or "https://api.anthropic.com/v1/messages").strip()
    model = (os.environ.get("ANTHROPIC_MODEL") or "claude-3-haiku-20240307").strip()

    api_key = _load_key_from_env()
    source = "env"
    if not api_key:
        # DB mode fallback
        try:
            api_key = await _load_key_from_db(args.username, args.email, args.user_id)
            source = "db"
        except Exception as e:
            print("Missing ANTHROPIC_API_KEY env var, and DB mode failed:", repr(e))
            print("Tip: run with one of --username/--email/--user-id, or set ANTHROPIC_API_KEY.")
            return 2

    print("key_source:", source)
    print("key_masked:", _mask_key(api_key))
    print("key_prefix_ok:", api_key.startswith("sk-ant-"))

    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
        "accept": "application/json",
    }
    payload = {
        "model": model,
        "max_tokens": 16,
        "messages": [{"role": "user", "content": "hi"}],
    }

    try:
        with httpx.Client(timeout=20.0, trust_env=True) as client:
            r = client.post(url, headers=headers, json=payload)

        request_id = (r.headers.get("request-id") or r.headers.get("x-request-id") or "").strip()
        print("url:", url)
        print("model:", model)
        print("status:", r.status_code)
        if request_id:
            print("request_id:", request_id)

        body = _parse_body(r)
        if r.status_code >= 400:
            _print_error(body, request_id)
            return 1

        if isinstance(body, dict):
            print("ok")
            content = body.get("content")
            if isinstance(content, list) and content:
                first = content[0]
                if isinstance(first, dict) and first.get("type") == "text":
                    print("preview:", (first.get("text") or "")[:200])
            return 0

        print("ok, non-json body")
        return 0

    except httpx.RequestError as e:
        print("network error:", repr(e))
        return 3


def main() -> int:
    return asyncio.run(main_async())


if __name__ == "__main__":
    raise SystemExit(main())
