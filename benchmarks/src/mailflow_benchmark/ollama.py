from __future__ import annotations

import time
from typing import Any
import httpx


class OllamaError(RuntimeError):
    def __init__(self, message: str, retry_count: int = 0):
        super().__init__(message)
        self.retry_count = retry_count


class OllamaClient:
    def __init__(self, endpoint: str, timeout_seconds: float, retries: int):
        self.http = httpx.Client(base_url=endpoint.rstrip("/"), timeout=httpx.Timeout(timeout_seconds))
        self.retries = retries

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.http.close()

    def _post(self, path: str, payload: dict) -> dict:
        for attempt in range(self.retries + 1):
            try:
                response = self.http.post(path, json=payload)
                response.raise_for_status()
                result = response.json()
                result["_retry_count"] = attempt
                return result
            except (httpx.TransportError, httpx.HTTPStatusError, ValueError) as exc:
                retryable = not isinstance(exc, httpx.HTTPStatusError) or exc.response.status_code in (429, 502, 503, 504)
                if attempt == self.retries or not retryable:
                    raise OllamaError(f"{path}: {type(exc).__name__}: {exc}", attempt) from exc
                time.sleep(min(2 ** attempt, 2))
        raise AssertionError("unreachable")

    def models(self) -> dict[str, str | None]:
        try:
            response = self.http.get("/api/tags")
            response.raise_for_status()
            return {m["name"]: m.get("digest") for m in response.json().get("models", [])}
        except (httpx.HTTPError, ValueError, KeyError) as exc:
            raise OllamaError(f"/api/tags: {exc}") from exc

    def resident_models(self) -> set[str] | None:
        try:
            response = self.http.get("/api/ps")
            response.raise_for_status()
            return {m["name"] for m in response.json().get("models", [])}
        except (httpx.HTTPError, ValueError, KeyError):
            return None

    def generate(self, model: str, prompt: str, schema: dict, settings) -> dict[str, Any]:
        payload = {
            "model": model, "prompt": prompt, "format": schema, "stream": False,
            "keep_alive": settings.keep_alive,
            "options": {"temperature": settings.temperature, "num_ctx": settings.context_size,
                        "num_predict": settings.output_tokens, "seed": settings.seed},
        }
        started = time.perf_counter()
        result = self._post("/api/generate", payload)
        result["client_latency_seconds"] = time.perf_counter() - started
        return result

    def chat(self, model: str, system: str, user: str, schema: dict, settings) -> dict[str, Any]:
        payload = {
            "model": model, "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "format": schema, "stream": False, "keep_alive": settings.keep_alive,
            "options": {"temperature": settings.temperature, "num_ctx": settings.context_size,
                        "num_predict": settings.output_tokens, "seed": settings.seed},
        }
        started = time.perf_counter()
        result = self._post("/api/chat", payload)
        result["client_latency_seconds"] = time.perf_counter() - started
        result["response"] = result.get("message", {}).get("content", "")
        return result
