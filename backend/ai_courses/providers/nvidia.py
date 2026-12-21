"""NVIDIA Integrate API (Nemotron) provider for course-sized prompt calls.

Uses the OpenAI-compatible chat completions endpoint:

    POST https://integrate.api.nvidia.com/v1/chat/completions

The `systemone` decision endpoint (`nvidia/nemotron-3.5-decision-8b`) is a
different product — yes/no tool-safety judgments — and cannot emit a course
plan. Create-with-AI therefore talks to chat/completions with a generative
Nemotron model (default: Super VL).
"""

import json
import re

import requests

from .base import (
    AIProvider,
    ProviderError,
    ProviderQuotaError,
    ProviderResult,
    ProviderTransportError,
)

NVIDIA_CHAT_URL = "https://integrate.api.nvidia.com/v1/chat/completions"

# Full courses are large JSON; the NIM default is far too small.
DEFAULT_MAX_TOKENS = 16384

_GEMINI_TYPE_MAP = {
    "OBJECT": "object",
    "ARRAY": "array",
    "STRING": "string",
    "INTEGER": "integer",
    "BOOLEAN": "boolean",
    "NUMBER": "number",
}


def _message_text(message):
    """Prefer `content`; some Nemotron builds put the answer in reasoning_content."""
    if not isinstance(message, dict):
        return ""
    content = message.get("content")
    if isinstance(content, list):
        parts = []
        for part in content:
            if isinstance(part, str):
                parts.append(part)
            elif isinstance(part, dict):
                parts.append(str(part.get("text") or ""))
        content = "".join(parts)
    if isinstance(content, str) and content.strip():
        return content.strip()
    reasoning = message.get("reasoning_content")
    if isinstance(reasoning, str) and reasoning.strip():
        return reasoning.strip()
    return ""


def _balanced_json_object(text):
    """Return the first brace-balanced JSON object, ignoring braces inside strings."""
    start = text.find("{")
    if start < 0:
        return ""
    depth = 0
    in_string = False
    escape = False
    for index in range(start, len(text)):
        char = text[index]
        if in_string:
            if escape:
                escape = False
            elif char == "\\":
                escape = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[start : index + 1]
    return ""


def _extract_json_object(text):
    """Strip optional markdown fences / prose so validators see raw JSON."""
    text = (text or "").strip()
    if not text:
        return text
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)\s*```", text, re.IGNORECASE)
    if fence:
        text = fence.group(1).strip()
    balanced = _balanced_json_object(text)
    if balanced:
        return balanced
    if text.startswith("{"):
        return text
    start = text.find("{")
    end = text.rfind("}")
    if start >= 0 and end > start:
        return text[start : end + 1]
    return text


def gemini_schema_to_json_schema(node):
    """Gemini responseSchema uses OBJECT/STRING; NVIDIA json_schema wants JSON Schema."""
    if not isinstance(node, dict):
        return node
    converted = {}
    for key, value in node.items():
        if key == "type" and isinstance(value, str):
            converted[key] = _GEMINI_TYPE_MAP.get(value, value.lower())
        elif key == "properties" and isinstance(value, dict):
            converted[key] = {
                name: gemini_schema_to_json_schema(child) for name, child in value.items()
            }
        elif key == "items":
            converted[key] = gemini_schema_to_json_schema(value)
        else:
            converted[key] = value
    if converted.get("type") == "object" and "modules" in (converted.get("properties") or {}):
        modules = converted["properties"]["modules"]
        if isinstance(modules, dict) and modules.get("type") == "array":
            modules.setdefault("minItems", 1)
    return converted


def plan_has_modules(raw_text):
    """True when the model returned a JSON object with at least one module."""
    try:
        data = json.loads(raw_text)
    except (TypeError, ValueError):
        return False
    modules = data.get("modules") if isinstance(data, dict) else None
    return isinstance(modules, list) and bool(modules)


class NvidiaProvider(AIProvider):
    """Nemotron via NVIDIA Integrate chat completions."""

    def __init__(self, api_key, model, max_tokens=DEFAULT_MAX_TOKENS):
        if not api_key:
            raise ProviderError(
                "NVIDIA_API_KEY is not configured. Set it in the environment before "
                "using Nemotron course generation — there is no offline/placeholder mode."
            )
        self.api_key = api_key
        self.model = model
        self.max_tokens = max_tokens

    def model_responds(self, timeout=20):
        """Cheap reachability check so a dead model is skipped before a long course call."""
        body = {
            "model": self.model,
            "messages": [{"role": "user", "content": "Reply with the single word ok."}],
            "temperature": 0,
            "max_tokens": 8,
            "chat_template_kwargs": {"enable_thinking": False},
        }
        try:
            self._post(body, timeout)
            return True
        except ProviderTransportError:
            return False

    def generate_course(self, prompt, response_schema, timeout, files=None):
        if files:
            # Multimodal path (student/guardian ID + face checks). Super VL accepts
            # OpenAI-style image_url parts; keep max_tokens modest — these answers
            # are tiny JSON, not a full course.
            system = (
                "You verify identity evidence. Respond with a single JSON object only — "
                "no markdown fences, no commentary. Match the field names and types in "
                f"this schema exactly:\n{json.dumps(response_schema)}"
            )
            user_content = [{"type": "text", "text": prompt}]
            for file in files:
                mime = (file.get("mime_type") or "application/octet-stream").split(";")[0].strip()
                if not mime.startswith("image/"):
                    # Face scans may arrive as short videos; NVIDIA chat image parts
                    # only accept images. Ask the caller to send a still frame.
                    raise ProviderError(
                        "Identity verification needs image uploads (JPEG/PNG/WebP). "
                        "Video face scans are not supported on the Nemotron path — "
                        "capture a still photo of the face instead."
                    )
                b64 = file.get("data_base64") or ""
                user_content.append(
                    {
                        "type": "image_url",
                        "image_url": {"url": f"data:{mime};base64,{b64}"},
                    }
                )
            body = {
                "model": self.model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user_content},
                ],
                "temperature": 0.1,
                "max_tokens": min(self.max_tokens, 1024),
                "response_format": {"type": "json_object"},
                "chat_template_kwargs": {"enable_thinking": False},
            }
            return self._call(body, timeout)

        system = (
            "You are generating a Cool Nerdz LMS course plan. "
            "Respond with a single JSON object only — no markdown fences, no commentary. "
            "Top-level keys MUST be exactly: summary (string), objectives (array of strings), "
            "learning_outcomes (array of strings), modules (array). "
            "Each module has title, description, and items (array). "
            "Each item has kind (lesson|quiz|assignment) plus the fields the user message requires "
            "(lesson: title, body, estimated_minutes; quiz: title, questions; "
            "assignment: title, instructions, estimated_minutes). "
            "Do not invent alternate keys such as course_title, chapters, or lessons. "
            "The modules array must contain the modules the user asked for."
        )
        json_schema = gemini_schema_to_json_schema(response_schema or {})
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.2,
            "max_tokens": self.max_tokens,
            # json_object only guarantees valid JSON. NVIDIA documents that the
            # model may omit requested fields, which is how a course reply can
            # arrive as {"summary": "..."} with no modules.
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "course_plan",
                    "strict": False,
                    "schema": json_schema,
                },
            },
            # Super VL / Nemotron reasoning is on by default and can spend the
            # token budget before the course JSON is written.
            "chat_template_kwargs": {"enable_thinking": False},
        }
        try:
            return self._call(body, timeout)
        except ProviderError as exc:
            detail = str(exc).lower()
            if "rejected the request" in detail and (
                "json_schema" in detail or "response_format" in detail or "schema" in detail
            ):
                body["response_format"] = {"type": "json_object"}
                return self._call(body, timeout)
            raise

    def generate_text(self, prompt, system_instruction, timeout, temperature=0.7):
        body = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_instruction or "Be helpful and concise."},
                {"role": "user", "content": prompt},
            ],
            "temperature": temperature,
            "max_tokens": min(self.max_tokens, 4096),
        }
        return self._call(body, timeout)

    def _headers(self):
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def _post(self, body, timeout):
        try:
            response = requests.post(
                NVIDIA_CHAT_URL,
                headers=self._headers(),
                json=body,
                timeout=timeout,
            )
        except requests.RequestException as exc:
            raise ProviderTransportError(f"NVIDIA request failed: {exc}") from exc

        if response.status_code >= 500:
            raise ProviderTransportError(
                f"NVIDIA returned a server error ({response.status_code})."
            )
        if response.status_code == 429:
            raise ProviderQuotaError(
                f"NVIDIA rate-limited the request ({response.status_code}).",
                model=self.model,
            )
        if response.status_code >= 400:
            detail = (response.text or "").strip()[:300] or "no details given"
            # Some Nemotron builds reject chat_template_kwargs. Retry once without it.
            if (
                response.status_code == 400
                and "chat_template_kwargs" in body
                and "chat_template_kwargs" in detail
            ):
                retry_body = dict(body)
                retry_body.pop("chat_template_kwargs", None)
                return self._post(retry_body, timeout)
            raise ProviderError(
                f"NVIDIA rejected the request ({response.status_code}): {detail}"
            )
        return response

    def _call(self, body, timeout):
        response = self._post(body, timeout)

        try:
            data = response.json()
        except ValueError as exc:
            raise ProviderError(f"NVIDIA returned a non-JSON response: {exc}") from exc

        try:
            message = data["choices"][0]["message"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError(
                f"NVIDIA response did not contain the expected choice shape: {data}"
            ) from exc

        text = _extract_json_object(_message_text(message))
        response_type = (body.get("response_format") or {}).get("type")
        if not text:
            raise ProviderError(
                "NVIDIA returned an empty message (no content or reasoning_content)."
            )

        # Cheap sanity check so a prose refusal fails here, not deep in validators.
        if response_type in ("json_object", "json_schema"):
            try:
                json.loads(text)
            except ValueError as exc:
                raise ProviderError(
                    f"NVIDIA JSON mode returned non-JSON text: {exc}"
                ) from exc

        usage = data.get("usage") or {}
        return ProviderResult(
            text=text,
            input_tokens=usage.get("prompt_tokens"),
            output_tokens=usage.get("completion_tokens"),
        )
