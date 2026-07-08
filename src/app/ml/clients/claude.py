"""Anthropic (Claude) client.

We use the Messages API via httpx. This module intentionally keeps a
small surface area similar to other clients.
"""

from __future__ import annotations

import base64
from io import BytesIO
from typing import Optional
from urllib.parse import urlparse, urlunparse

import httpx
from PIL import Image


_SYSTEM_PROMPT = (
	"你是一个全球最强的 TikZ 专家。请根据用户手绘草图和文字描述，"
	"生成一段干净、可直接编译的 TikZ 代码。\n"
	"要求：\n"
	"1. 只输出 \\begin{tikzpicture} ... \\end{tikzpicture} 完整代码，"
	"不要任何解释、```latex 包裹、markdown。\n"
	"2. 必须能被 pdflatex 直接编译通过。\n"
	"3. 尽量还原草图所有元素（箭头、圆、文字、虚线等）。\n"
	"4. 代码要美观、坐标合理、加适量注释。"
)


def _normalize_messages_url(api_url: str | None) -> str:
	"""Return a concrete Anthropic Messages API endpoint URL.

	Admins may configure `api_url` as a base URL like:
	- https://api.anthropic.com
	- https://api.anthropic.com/v1

	But this client needs the concrete endpoint:
	- https://api.anthropic.com/v1/messages
	"""
	default = "https://api.anthropic.com/v1/messages"
	if not api_url:
		return default

	raw = str(api_url).strip()
	if not raw:
		return default

	parsed = urlparse(raw)
	# If the URL is missing scheme/netloc, just fall back to default
	if not parsed.scheme or not parsed.netloc:
		return default

	path = (parsed.path or "").rstrip("/")
	if path in ("", "/"):
		path = "/v1/messages"
	elif path == "/v1":
		path = "/v1/messages"
	elif not path.endswith("/v1/messages"):
		# Keep a custom path if user already points to a reverse-proxy endpoint.
		# But if it's exactly the Anthropic root or /v1, we normalized above.
		# For other paths (e.g. /anthropic), assume it's already correct.
		pass

	return urlunparse((parsed.scheme, parsed.netloc, path, parsed.params, parsed.query, parsed.fragment))

def _image_to_base64_png(image: Image.Image, max_size: int = 1024) -> str:
	"""Encode image as base64 PNG.

	Anthropic 对请求体大小/图片大小有限制；这里做一次等比缩放，避免
	用户上传大图时导致 413/400（Payload Too Large / invalid_request_error）。
	"""
	img = image.copy()
	if img.width > max_size or img.height > max_size:
		img.thumbnail((max_size, max_size), Image.LANCZOS)

	buf = BytesIO()
	# optimize=True helps reduce PNG size in many cases
	img.save(buf, format="PNG", optimize=True)
	return base64.b64encode(buf.getvalue()).decode("ascii")


def generate_claude_response(
	prompt: str,
	image: Optional[Image.Image] = None,
	model: str = "claude-3-5-sonnet-20241022",
	images: Optional[list[Image.Image]] = None,
	api_key: str | None = None,
	api_url: str | None = None,
	max_tokens: int = 4096,
	temperature: float = 0.0,
	_timeout_s: float = 60.0,
	_transport: httpx.BaseTransport | None = None,
) -> str:
	key = api_key
	if not key:
		raise RuntimeError("未配置 Claude API Key：请在个人设置中配置")

	url = _normalize_messages_url(api_url)
	headers = {
		"x-api-key": key,
		"anthropic-version": "2023-06-01",
		"content-type": "application/json",
		"accept": "application/json",
		"user-agent": "TikZify/1.0",
	}

	content: list[dict] = []
	if image is not None:
		content.append(
			{
				"type": "image",
				"source": {
					"type": "base64",
					"media_type": "image/png",
					"data": _image_to_base64_png(image),
				},
			}
		)

	if images:
		for img in images:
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

	content.append(
		{
			"type": "text",
			"text": f"用户文字描述：{prompt}",
		}
	)

	payload = {
		"model": model,
		"max_tokens": int(max_tokens),
		"temperature": float(temperature),
		"system": _SYSTEM_PROMPT,
		"messages": [{"role": "user", "content": content}],
	}

	try:
		# httpx 默认 trust_env=True，会自动读取 HTTP(S)_PROXY 等环境变量。
		# 在部分环境下这些代理会把 https://api.anthropic.com/v1/messages 代理到
		# 其他网关并返回 404；此时自动重试一次绕过代理，避免“明明连得通却 404”。
		def _do_request(trust_env: bool) -> httpx.Response:
			with httpx.Client(timeout=_timeout_s, transport=_transport, trust_env=trust_env) as client:
				return client.post(url, headers=headers, json=payload)

		resp = _do_request(trust_env=True)
		if resp.status_code == 404 and url.startswith("https://api.anthropic.com/"):
			resp = _do_request(trust_env=False)
		resp.raise_for_status()
		data = resp.json()
	except httpx.HTTPStatusError as e:
		# Make the error actionable for UI while avoiding leaking secrets.
		status = e.response.status_code
		request_id = (
			e.response.headers.get("request-id")
			or e.response.headers.get("x-request-id")
			or e.response.headers.get("x-amzn-requestid")
			or ""
		).strip()

		err_type = ""
		err_msg = ""
		resp_text = ""
		try:
			resp_text = e.response.text or ""
		except Exception:
			resp_text = ""

		# Prefer structured error if JSON
		try:
			j = e.response.json()
			if isinstance(j, dict):
				# Anthropic usually returns: {"type":"error","error":{...},"request_id":"..."}
				rid = str(j.get("request_id") or "").strip()
				if rid and not request_id:
					request_id = rid
				err = j.get("error")
				if isinstance(err, dict):
					err_type = str(err.get("type") or "").strip()
					err_msg = str(err.get("message") or "").strip()
		except Exception:
			pass

		snippet = (resp_text[:800] + ("..." if len(resp_text) > 800 else "")).strip()
		rid_part = f" request_id={request_id}" if request_id else ""
		structured = ""
		if err_type or err_msg:
			structured = f"{err_type + ': ' if err_type else ''}{err_msg}".strip()

		hint = ""
		if status == 403 and (err_msg.lower() == "request not allowed" or err_type.lower() == "forbidden"):
			hint = (
				"。可能原因：Anthropic 账号/Key 没开通 Messages API、账单未启用、模型无权限、"
				"或当前网络出口 IP/地域受限。建议：用同一 Key 先调用最基础模型（如 claude-3-haiku-20240307）"
				"验证权限，确认 Key 以 'sk-ant-' 开头且未过期；必要时更换网络出口或联系 Anthropic 支持。"
			)

		raise RuntimeError(
			f"Claude API 调用失败（HTTP {status}{rid_part}）："
			f"{structured or snippet or '无响应内容'}{hint}"
		) from e
	except httpx.RequestError as e:
		raise RuntimeError(f"Claude API 网络错误：{e}") from e

	blocks = data.get("content") or []
	texts: list[str] = []
	for blk in blocks:
		if isinstance(blk, dict) and blk.get("type") == "text" and blk.get("text"):
			texts.append(str(blk.get("text")))
	if texts:
		return "\n".join(texts).strip()

	# Fallback: keep behavior predictable for unexpected payloads
	return str(data)
