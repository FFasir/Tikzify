"""Interactive Anthropic (Claude) check with optional image.

Goal: quickly tell whether failures come from model name (e.g. not_found_error)
vs key/permission (401/403) vs networking.

- Prompts you for:
  - API key (hidden input)
  - model name (string)
  - image path (optional; press Enter to skip)
- Sends a minimal Messages API request to /v1/messages.

Run (PowerShell):
  conda run -n TikZ-llava-1.5-7b --no-capture-output python src/scripts/check_anthropic_with_image.py

Tip:
- Start with a known dated model id, e.g. "claude-3-haiku-20240307".
- If "*-latest" returns 404 not_found_error, it's a model-name availability issue.
"""

from __future__ import annotations

import base64
import json
import os
from getpass import getpass
from io import BytesIO

import httpx
from PIL import Image


def _image_to_base64_png(image: Image.Image, max_size: int = 1024) -> str:
    img = image.copy()
    if img.width > max_size or img.height > max_size:
        img.thumbnail((max_size, max_size), Image.LANCZOS)
    buf = BytesIO()
    img.save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def main() -> int:
    print("Anthropic Messages API quick check (with optional image)")
    print("- Press Enter to accept defaults / skip image")
    print()

    api_key = (os.environ.get("ANTHROPIC_API_KEY") or "").strip()
    if not api_key:
        api_key = (getpass("API key (sk-ant-..., hidden): ") or "").strip()

    if not api_key:
        print("ERROR: empty API key")
        return 2

    default_model = os.environ.get("ANTHROPIC_MODEL") or "claude-3-haiku-20240307"
    model = (input(f"Model [{default_model}]: ") or default_model).strip()

    default_url = os.environ.get("ANTHROPIC_API_URL") or "https://api.anthropic.com/v1/messages"
    url = (input(f"API URL [{default_url}]: ") or default_url).strip()

    image_path = (input("Image path (optional, Enter to skip): ") or "").strip()

    content = []
    if image_path:
        try:
            img = Image.open(image_path)
            content.append(
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": _image_to_base64_png(img),
                    },
                }
            )
        except Exception as e:
            print("ERROR: failed to open/encode image:", repr(e))
            return 3

    content.append({"type": "text", "text": "hi"})

    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
        "accept": "application/json",
    }

    payload = {
        "model": model,
        "max_tokens": 32,
        "messages": [{"role": "user", "content": content}],
    }

    try:
        with httpx.Client(timeout=30.0, trust_env=True) as client:
            r = client.post(url, headers=headers, json=payload)

        request_id = (r.headers.get("request-id") or r.headers.get("x-request-id") or "").strip()
        print()
        print("status:", r.status_code)
        if request_id:
            print("request_id:", request_id)

        ct = (r.headers.get("content-type") or "").lower()
        if "application/json" in ct:
            try:
                body = r.json()
            except Exception:
                body = r.text
        else:
            body = r.text

        if r.status_code >= 400:
            if isinstance(body, dict) and isinstance(body.get("error"), dict):
                err = body["error"]
                print("error.type:", err.get("type"))
                print("error.message:", err.get("message"))
                if body.get("request_id") and not request_id:
                    print("request_id:", body.get("request_id"))
            else:
                print("body:", body if isinstance(body, str) else json.dumps(body, ensure_ascii=False)[:1000])

            print()
            print("Interpretation:")
            print("- 404 + not_found_error -> model name likely invalid/unavailable")
            print("- 401 auth_error       -> API key invalid")
            print("- 403 forbidden        -> account/region/model permission issue")
            return 1

        # success
        if isinstance(body, dict):
            blocks = body.get("content") or []
            text = ""
            for blk in blocks:
                if isinstance(blk, dict) and blk.get("type") == "text":
                    text = (blk.get("text") or "").strip()
                    break
            print("ok")
            if text:
                print("preview:", text[:200])
        else:
            print("ok (non-json response)")

        return 0

    except httpx.RequestError as e:
        print("network error:", repr(e))
        return 4


if __name__ == "__main__":
    raise SystemExit(main())
