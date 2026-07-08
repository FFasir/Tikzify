import base64
import json
from io import BytesIO

import httpx
from PIL import Image

from app.ml.clients.claude import generate_claude_response


def test_claude_client_resizes_image_and_parses_text_blocks():
    # Create a large image that would otherwise bloat payload size
    img = Image.new("RGB", (3000, 1500), color=(255, 255, 255))

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == "https://api.anthropic.com/v1/messages"
        assert request.headers.get("x-api-key") == "test-key"
        assert request.headers.get("anthropic-version") == "2023-06-01"

        payload = json.loads(request.content.decode("utf-8"))
        assert payload["model"] == "claude-3-5-sonnet-latest"
        assert "system" in payload and "TikZ" in payload["system"]

        messages = payload["messages"]
        assert isinstance(messages, list) and messages
        user_msg = messages[0]
        assert user_msg["role"] == "user"
        content = user_msg["content"]
        assert isinstance(content, list)

        # First block should be an image
        image_block = content[0]
        assert image_block["type"] == "image"
        data_b64 = image_block["source"]["data"]
        raw = base64.b64decode(data_b64)
        resized = Image.open(BytesIO(raw))
        assert max(resized.size) <= 1024

        # Last block should be text containing prompt
        text_block = content[-1]
        assert text_block["type"] == "text"
        assert "用户文字描述" in text_block["text"]
        assert "hello" in text_block["text"]

        return httpx.Response(
            200,
            json={
                "content": [
                    {"type": "text", "text": "\\begin{tikzpicture}\\end{tikzpicture}"}
                ]
            },
        )

    transport = httpx.MockTransport(handler)
    out = generate_claude_response(
        prompt="hello",
        image=img,
        model="claude-3-5-sonnet-latest",
        api_key="test-key",
        _transport=transport,
    )
    assert "\\begin{tikzpicture}" in out


def test_claude_client_http_error_is_actionable():
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(401, text="{\"error\":{\"message\":\"invalid api key\"}}")

    transport = httpx.MockTransport(handler)

    try:
        generate_claude_response(
            prompt="hi",
            model="claude-3-5-sonnet-latest",
            api_key="bad-key",
            _transport=transport,
        )
        assert False, "expected RuntimeError"
    except RuntimeError as e:
        msg = str(e)
        assert "HTTP 401" in msg
        assert "invalid api key" in msg


def test_claude_client_api_url_base_is_normalized_to_messages_endpoint():
    seen_urls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_urls.append(str(request.url))
        return httpx.Response(
            200,
            json={"content": [{"type": "text", "text": "ok"}]},
        )

    transport = httpx.MockTransport(handler)
    out = generate_claude_response(
        prompt="hi",
        model="claude-3-5-sonnet-latest",
        api_key="test-key",
        api_url="https://api.anthropic.com",
        _transport=transport,
    )
    assert out == "ok"
    assert seen_urls and seen_urls[0] == "https://api.anthropic.com/v1/messages"


def test_claude_client_retries_without_trust_env_on_404():
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(str(request.url))
        if len(calls) == 1:
            return httpx.Response(404, text="not found")
        return httpx.Response(200, json={"content": [{"type": "text", "text": "ok"}]})

    transport = httpx.MockTransport(handler)
    out = generate_claude_response(
        prompt="hi",
        model="claude-3-5-sonnet-latest",
        api_key="test-key",
        api_url="https://api.anthropic.com/v1/messages",
        _transport=transport,
    )
    assert out == "ok"
    assert len(calls) == 2


def test_claude_client_403_forbidden_message_is_actionable():
    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(
            403,
            headers={"request-id": "req_test_123"},
            json={"type": "error", "error": {"type": "forbidden", "message": "Request not allowed"}},
        )

    transport = httpx.MockTransport(handler)

    try:
        generate_claude_response(
            prompt="hi",
            model="claude-3-5-sonnet-latest",
            api_key="test-key",
            api_url="https://api.anthropic.com/v1/messages",
            _transport=transport,
        )
        assert False, "expected RuntimeError"
    except RuntimeError as e:
        msg = str(e)
        assert "HTTP 403" in msg
        assert "request_id=req_test_123" in msg
        assert "forbidden" in msg
        assert "Request not allowed" in msg
