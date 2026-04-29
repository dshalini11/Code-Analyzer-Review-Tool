import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Dict, List, Optional, Tuple


class GeminiClientError(Exception):
    def __init__(self, message: str, status_code: Optional[int] = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class GeminiAnalyzer:
    BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
    DEFAULT_MODEL = "gemini-3-flash-preview"

    def __init__(self) -> None:
        self._model_cache: List[Dict] = []
        self._model_cache_at = 0.0
        self._cache_ttl_seconds = 300

    def _request(
        self, method: str, path: str, api_key: str, body: Optional[Dict] = None
    ) -> Dict:
        if not api_key:
            raise GeminiClientError("Missing gemini_api_key in request.")

        query = urllib.parse.urlencode({"key": api_key})
        url = f"{self.BASE_URL}{path}?{query}"
        data = None if body is None else json.dumps(body).encode("utf-8")

        req = urllib.request.Request(
            url=url,
            data=data,
            method=method,
            headers={"Content-Type": "application/json"},
        )

        try:
            with urllib.request.urlopen(req, timeout=60) as response:
                content = response.read().decode("utf-8")
                return json.loads(content) if content else {}
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="ignore")
            raise GeminiClientError(
                f"Gemini API HTTP {exc.code}: {detail or exc.reason}",
                status_code=exc.code,
            ) from exc
        except urllib.error.URLError as exc:
            raise GeminiClientError(f"Gemini API connection error: {exc}") from exc
        except json.JSONDecodeError as exc:
            raise GeminiClientError("Invalid JSON response from Gemini API.") from exc

    def list_models(self, api_key: str, force_refresh: bool = False) -> List[Dict]:
        is_cached = (
            self._model_cache
            and (time.time() - self._model_cache_at) < self._cache_ttl_seconds
        )
        if is_cached and not force_refresh:
            return self._model_cache

        response = self._request("GET", "/models", api_key=api_key)
        models = response.get("models", [])
        self._model_cache = models
        self._model_cache_at = time.time()
        return models

    @staticmethod
    def _extract_version_tuple(model_name: str) -> Tuple[int, ...]:
        # Example names: models/gemini-2.5-pro, models/gemini-2.5-flash-preview-05-20
        short_name = model_name.split("/")[-1]
        version_match = re.search(r"gemini-(\d+(?:\.\d+)*)-", short_name)
        if not version_match:
            return (0,)

        version_raw = version_match.group(1).split(".")
        return tuple(int(part) for part in version_raw)

    @classmethod
    def _is_candidate_model(cls, model: Dict) -> bool:
        name = model.get("name", "")
        short_name = name.split("/")[-1].lower()
        methods = model.get("supportedGenerationMethods", [])

        if "generateContent" not in methods:
            return False
        if "gemini" not in short_name:
            return False
        if "-pro" not in short_name and "-flash" not in short_name:
            return False

        excluded_tokens = ("vision", "image", "embedding", "aqa", "tts", "live")
        if any(token in short_name for token in excluded_tokens):
            return False

        return True

    @classmethod
    def _model_rank(cls, model: Dict) -> Tuple[Tuple[int, ...], int, int]:
        # Higher is better:
        # 1) highest version
        # 2) pro over flash
        # 3) stable over preview/exp
        name = model.get("name", "")
        short_name = name.split("/")[-1].lower()
        version = cls._extract_version_tuple(name)
        pro_rank = 1 if "-pro" in short_name else 0
        stability_rank = 0 if ("preview" in short_name or "exp" in short_name) else 1
        return (version, pro_rank, stability_rank)

    def choose_latest_model(self, api_key: str, model_override: str = "") -> str:
        _ = api_key
        if model_override:
            return model_override
        return self.DEFAULT_MODEL

    def get_ranked_models(self, api_key: str, model_override: str = "") -> List[str]:
        if model_override:
            return [model_override]

        models = self.list_models(api_key=api_key)
        candidates = [m for m in models if self._is_candidate_model(m)]
        if not candidates:
            return [self.DEFAULT_MODEL]

        ranked = sorted(candidates, key=self._model_rank, reverse=True)
        ranked_names = [m["name"].split("/")[-1] for m in ranked]
        if self.DEFAULT_MODEL in ranked_names:
            ranked_names.remove(self.DEFAULT_MODEL)
        return [self.DEFAULT_MODEL] + ranked_names

    @staticmethod
    def _extract_retry_delay_seconds(error_message: str) -> int:
        # Handles "Please retry in 49.9s" and RetryInfo values like "49s".
        match = re.search(r"retry in\s+(\d+(?:\.\d+)?)s", error_message, re.IGNORECASE)
        if match:
            return max(1, int(float(match.group(1))))
        match = re.search(r"\"retryDelay\"\s*:\s*\"(\d+)s\"", error_message)
        if match:
            return max(1, int(match.group(1)))
        return 2

    @staticmethod
    def _is_quota_or_rate_limit_error(error_message: str) -> bool:
        lower = error_message.lower()
        return (
            "http 429" in lower
            or "resource_exhausted" in lower
            or "quota exceeded" in lower
            or "rate limit" in lower
        )

    @staticmethod
    def _analysis_schema() -> Dict:
        return {
            "type": "object",
            "required": [
                "logic_summary",
                "issues",
                "robustness_improvements",
                "time_complexity",
                "optimization_opportunities",
                "tests_to_add",
                "assumptions",
                "confidence",
            ],
            "properties": {
                "logic_summary": {"type": "string"},
                "issues": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "required": [
                            "title",
                            "severity",
                            "category",
                            "why_it_matters",
                            "suggested_fix",
                        ],
                        "properties": {
                            "title": {"type": "string"},
                            "severity": {"type": "string"},
                            "category": {"type": "string"},
                            "why_it_matters": {"type": "string"},
                            "suggested_fix": {"type": "string"},
                        },
                    },
                },
                "robustness_improvements": {
                    "type": "array",
                    "items": {"type": "string"},
                },
                "time_complexity": {
                    "type": "object",
                    "required": ["overall", "per_function", "notes"],
                    "properties": {
                        "overall": {"type": "string"},
                        "per_function": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "required": ["function_name", "complexity", "reasoning"],
                                "properties": {
                                    "function_name": {"type": "string"},
                                    "complexity": {"type": "string"},
                                    "reasoning": {"type": "string"},
                                },
                            },
                        },
                        "notes": {"type": "string"},
                    },
                },
                "optimization_opportunities": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "required": ["idea", "expected_impact", "tradeoffs"],
                        "properties": {
                            "idea": {"type": "string"},
                            "expected_impact": {"type": "string"},
                            "tradeoffs": {"type": "string"},
                        },
                    },
                },
                "tests_to_add": {"type": "array", "items": {"type": "string"}},
                "assumptions": {"type": "array", "items": {"type": "string"}},
                "confidence": {"type": "string"},
            },
        }

    def analyze_code(
        self,
        api_key: str,
        code: str,
        language: str = "",
        filename: str = "",
        model_override: str = "",
    ) -> Dict:
        system_instruction = (
            "You are an expert code reviewer. Analyze the provided source code and return "
            "strict JSON that follows the schema. Avoid hallucinations. If uncertain, list assumptions. "
            "Focus on correctness, robustness, performance, maintainability, and security."
        )

        user_prompt = (
            "Analyze this code.\n"
            f"Language hint: {language or 'unknown'}\n"
            f"Filename hint: {filename or 'unknown'}\n\n"
            "Return:\n"
            "1) Logic summary\n"
            "2) Flaws/issues ranked by severity\n"
            "3) Robustness improvements\n"
            "4) Time complexity (overall + function-level with reasoning)\n"
            "5) Optimization opportunities with tradeoffs\n"
            "6) Missing tests\n\n"
            "Code:\n"
            "```text\n"
            f"{code}\n"
            "```"
        )

        payload = {
            "system_instruction": {"parts": [{"text": system_instruction}]},
            "contents": [{"parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": 0.2,
                "responseMimeType": "application/json",
                "responseSchema": self._analysis_schema(),
            },
        }

        ranked_models = self.get_ranked_models(
            api_key=api_key, model_override=model_override
        )
        attempts: List[str] = []
        response: Optional[Dict] = None
        selected_model = ""

        for model in ranked_models:
            try:
                response = self._request(
                    "POST",
                    f"/models/{model}:generateContent",
                    api_key=api_key,
                    body=payload,
                )
                selected_model = model
                break
            except GeminiClientError as exc:
                error_text = str(exc)
                attempts.append(f"{model}: {error_text}")

                if not self._is_quota_or_rate_limit_error(error_text):
                    continue

                delay_seconds = self._extract_retry_delay_seconds(error_text)
                time.sleep(delay_seconds)
                try:
                    response = self._request(
                        "POST",
                        f"/models/{model}:generateContent",
                        api_key=api_key,
                        body=payload,
                    )
                    selected_model = model
                    break
                except GeminiClientError as second_exc:
                    attempts.append(f"{model} (retry): {second_exc}")
                    continue

        if response is None:
            attempts_joined = "\n".join(attempts) if attempts else "No attempts made."
            raise GeminiClientError(
                "All candidate Gemini models failed. "
                "Check billing/quota in ai.dev rate-limit dashboard or set "
                "model_override to a model with available quota.\n"
                f"Attempts:\n{attempts_joined}"
            )

        candidates = response.get("candidates", [])
        if not candidates:
            raise GeminiClientError("Gemini returned no candidates.")

        parts = candidates[0].get("content", {}).get("parts", [])
        raw_text = ""
        for part in parts:
            text = part.get("text")
            if text:
                raw_text += text

        if not raw_text:
            raise GeminiClientError("Gemini returned empty content.")

        try:
            parsed = json.loads(raw_text)
        except json.JSONDecodeError:
            # Fallback: try extracting first JSON object in case of extra wrapping.
            start = raw_text.find("{")
            end = raw_text.rfind("}")
            if start == -1 or end == -1 or end <= start:
                raise GeminiClientError("Gemini response was not valid JSON.")
            parsed = json.loads(raw_text[start : end + 1])

        parsed["_meta"] = {
            "model": selected_model,
            "prompt_tokens": response.get("usageMetadata", {}).get("promptTokenCount"),
            "response_tokens": response.get("usageMetadata", {}).get(
                "candidatesTokenCount"
            ),
            "attempted_models": ranked_models,
        }
        return parsed
