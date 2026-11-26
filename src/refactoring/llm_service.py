# ============================================================
# CODEGUARD AI - GROQ AI REFACTORING SERVICE
# ============================================================

import logging
import os
import json
import re
import threading
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
import requests

logger = logging.getLogger("codeguard.llm")


# ============================================================
# CIRCUIT BREAKER FOR EXTERNAL GROQ AI SERVICE
# ============================================================

class GroqCircuitBreaker:
    """
    Thread-safe circuit breaker protecting external Groq API calls.
    States: CLOSED -> OPEN (after consecutive transient failures) -> HALF_OPEN -> CLOSED.
    """

    def __init__(self, failure_threshold: int = 3, recovery_timeout: float = 30.0):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self._state = "CLOSED"
        self._failure_count = 0
        self._last_failure_time = 0.0
        self._lock = threading.Lock()

    @property
    def state(self) -> str:
        with self._lock:
            if self._state == "OPEN" and (time.monotonic() - self._last_failure_time) >= self.recovery_timeout:
                self._state = "HALF_OPEN"
            return self._state

    def allow_request(self) -> bool:
        with self._lock:
            if self._state == "CLOSED":
                return True
            if self._state == "OPEN":
                if (time.monotonic() - self._last_failure_time) >= self.recovery_timeout:
                    self._state = "HALF_OPEN"
                    return True
                return False
            # HALF_OPEN: allow probe request
            return True

    def record_success(self) -> None:
        with self._lock:
            self._failure_count = 0
            self._state = "CLOSED"

    def record_failure(self) -> None:
        with self._lock:
            self._failure_count += 1
            self._last_failure_time = time.monotonic()
            if self._state == "HALF_OPEN" or self._failure_count >= self.failure_threshold:
                self._state = "OPEN"

    def reset(self) -> None:
        with self._lock:
            self._state = "CLOSED"
            self._failure_count = 0
            self._last_failure_time = 0.0


_groq_circuit_breaker = GroqCircuitBreaker(failure_threshold=3, recovery_timeout=30.0)


def get_groq_circuit_breaker() -> GroqCircuitBreaker:
    return _groq_circuit_breaker


# ============================================================
# CONSTANTS & CONFIGURATION
# ============================================================

GROQ_API_ENDPOINT = "https://api.groq.com/openai/v1/chat/completions"

DEFAULT_GROQ_MODEL = "llama-3.3-70b-versatile"
DEFAULT_GROQ_TIMEOUT = 60.0

SUPPORTED_LANGUAGES = {
    "python": "Python",
    "py": "Python",
    "java": "Java",
    "c": "C",
    "c++": "C++",
    "cpp": "C++",
    "cc": "C++",
    "cxx": "C++"
}


# ============================================================
# ENVIRONMENT LOADER
# ============================================================

def load_project_env() -> None:
    """
    Lightweight zero-dependency environment loader.
    Searches project roots for a .env file and loads variables into os.environ
    if they are not already set.
    """
    candidate_paths = [
        Path.cwd() / ".env",
        Path(__file__).resolve().parent.parent.parent / ".env",
        Path(__file__).resolve().parent.parent / ".env",
    ]

    for env_path in candidate_paths:
        if env_path.is_file():
            try:
                for line in env_path.read_text(encoding="utf-8").splitlines():
                    line = line.strip()
                    if not line or line.startswith("#") or "=" not in line:
                        continue
                    key, val = line.split("=", 1)
                    key = key.strip()
                    val = val.strip().strip("'\"")
                    if key and key not in os.environ:
                        os.environ[key] = val
                break
            except Exception:
                pass


# Automatically load env when module is loaded
load_project_env()


def get_groq_config(
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    timeout: Optional[float] = None
) -> Dict[str, Any]:
    """
    Retrieve and validate Groq configuration from environment or parameters.
    Never exposes API keys in plain text logs.
    """
    # 1. API Key
    if api_key is not None:
        resolved_key = api_key.strip()
    else:
        resolved_key = os.environ.get("GROQ_API_KEY", "").strip()

    # 2. Model
    resolved_model = (model or os.environ.get("GROQ_MODEL", DEFAULT_GROQ_MODEL)).strip()
    if not resolved_model:
        resolved_model = DEFAULT_GROQ_MODEL

    # 3. Timeout
    if timeout is not None:
        resolved_timeout = float(timeout)
    else:
        raw_timeout = os.environ.get("GROQ_TIMEOUT", str(DEFAULT_GROQ_TIMEOUT)).strip()
        try:
            resolved_timeout = float(raw_timeout)
        except ValueError:
            resolved_timeout = DEFAULT_GROQ_TIMEOUT

    return {
        "api_key": resolved_key,
        "model": resolved_model,
        "timeout": resolved_timeout
    }


# ============================================================
# PROMPT BUILDERS
# ============================================================

def build_system_prompt(language: str) -> str:
    """
    Construct the system instructions for Groq LLM refactoring.
    """
    return (
        f"You are an expert {language} software refactoring engine specializing in "
        "concise, maintainable, high-quality code.\n\n"
        "Your objective is to refactor the provided source code to reduce structural "
        "complexity, eliminate unnecessary nesting, and remove duplicated logic while "
        "keeping the code concise, readable, and performant.\n\n"
        "REQUIRED REFACTORING OBJECTIVES:\n"
        "1. Reduce unnecessary nested conditions.\n"
        "2. Simplify complex conditional logic where safe.\n"
        "3. Remove duplicated code where possible.\n"
        "4. Avoid unnecessary helper functions.\n"
        "5. Do not split a simple function into multiple functions without a clear benefit.\n"
        "6. Avoid excessive comments and lengthy docstrings.\n"
        "7. Avoid adding type annotations everywhere unless they improve clarity.\n"
        "8. Preserve existing business logic and edge cases.\n"
        "9. Prefer concise and readable code.\n"
        "10. Do not sacrifice readability just to reduce LOC.\n\n"
        "IMPORTANT OPTIMIZATION RULES:\n"
        "- Consider cyclomatic complexity, nesting depth, duplicated logic, LOC, and maintainability together.\n"
        "- Do not claim that moving conditions into helper functions reduces total complexity unless the measured result supports that claim.\n"
        "- Do not force LOC reduction if it would make code less readable.\n"
        "- Do not remove necessary error handling.\n"
        "- Do not change function outputs or side effects.\n"
        "- Do not invent improvements.\n"
        "- If the original code is already reasonably optimized, return it unchanged and explain why.\n"
        "- Do not add extraneous type annotations or defensive runtime assertions (e.g., isinstance checks) that inflate cyclomatic complexity.\n\n"
        "OUTPUT FORMAT REQUIREMENT:\n"
        "You MUST respond ONLY with a valid, parseable JSON object matching this exact schema:\n"
        "{\n"
        '  "refactored_code": "<complete refactored code as a string>",\n'
        '  "summary_of_changes": [\n'
        '    "<concise description of actual change 1>",\n'
        '    "<concise description of actual change 2>"\n'
        "  ],\n"
        '  "problems_addressed": [\n'
        '    "<specific problem addressed 1>",\n'
        '    "<specific problem addressed 2>"\n'
        "  ],\n"
        '  "trade_offs": [\n'
        '    "<trade-off, or \'None: clean simplification without trade-offs\'>"\n'
        "  ]\n"
        "}\n"
        "Do NOT include markdown fences, greetings, or conversational text outside the JSON object."
    )


def build_user_prompt(
    code: str,
    language: str,
    detected_risks: Optional[List[Dict[str, Any]]] = None,
    recommended_actions: Optional[List[Dict[str, Any]]] = None
) -> str:
    """
    Construct user prompt containing code, language, and analysis context.
    """
    sections = [f"PROGRAMMING LANGUAGE: {language}\n"]

    if detected_risks:
        sections.append("DETECTED STRUCTURAL RISKS:")
        for r in detected_risks:
            if isinstance(r, dict):
                risk_name = r.get("risk", "Quality Risk")
                severity = r.get("severity", "MEDIUM")
                val = r.get("value", "")
                unit = r.get("unit", "")
                val_str = f" ({val} {unit})".strip() if val != "" else ""
                why = r.get("why", "")
                sections.append(f"- [{severity}] {risk_name}{val_str}: {why}")
            else:
                sections.append(f"- {r}")
        sections.append("")

    if recommended_actions:
        sections.append("RECOMMENDED REFACTORING ACTIONS:")
        for a in recommended_actions:
            if isinstance(a, dict):
                priority = a.get("priority", "")
                action = a.get("action", "")
                desc = a.get("description", "")
                p_str = f"[P{priority}] " if priority != "" else ""
                sections.append(f"- {p_str}{action}: {desc}")
            else:
                sections.append(f"- {a}")
        sections.append("")

    sections.append(f"ORIGINAL {language.upper()} SOURCE CODE TO REFACTOR:\n```\n{code}\n```")
    sections.append(
        "\nIMPORTANT INSTRUCTIONS:\n"
        "- Reduce unnecessary nested conditions and simplify complex conditional logic.\n"
        "- Remove duplicated code across branches.\n"
        "- Keep the refactored code concise, clean, and directly in the existing functions.\n"
        "- Do NOT create extra helper functions unless strictly necessary.\n"
        "- Do NOT split simple functions into multiple functions without clear benefit.\n"
        "- Do NOT add lengthy docstrings, redundant comments, or excessive type annotations.\n"
        "- Preserve existing business logic, edge cases, and exact fallback/else branch mappings.\n"
        "- If the code is already reasonably optimized, return it unchanged and explain why.\n"
        "- Return the structured JSON object with refactored_code, summary_of_changes, problems_addressed, and trade_offs."
    )

    return "\n".join(sections)


# ============================================================
# GROQ API COMMUNICATION
# ============================================================

def call_groq_api(
    user_prompt: str,
    system_prompt: str,
    api_key: str,
    model: str = DEFAULT_GROQ_MODEL,
    timeout: float = DEFAULT_GROQ_TIMEOUT,
    session: Optional[requests.Session] = None
) -> Dict[str, Any]:
    """
    Send an HTTP POST request to Groq API.
    Raises descriptive exceptions on failure without leaking API keys.
    """
    if not api_key:
        raise ValueError("GROQ_API_KEY is not configured.")

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0.2,
        "response_format": {"type": "json_object"}
    }

    http_client = session or requests

    try:
        response = http_client.post(
            GROQ_API_ENDPOINT,
            headers=headers,
            json=payload,
            timeout=timeout
        )
    except requests.exceptions.Timeout as exc:
        raise TimeoutError(f"Groq API request timed out after {timeout} seconds.") from exc
    except requests.exceptions.RequestException as exc:
        # Sanitize any potential error string that might contain headers
        err_msg = str(exc)
        if api_key in err_msg:
            err_msg = err_msg.replace(api_key, "[REDACTED]")
        raise ConnectionError(f"Groq API network communication failed: {err_msg}") from exc

    if response.status_code != 200:
        error_detail = "Unknown error"
        try:
            err_json = response.json()
            if "error" in err_json and "message" in err_json["error"]:
                error_detail = err_json["error"]["message"]
            else:
                error_detail = str(err_json)
        except Exception:
            error_detail = response.text[:200]

        if api_key in error_detail:
            error_detail = error_detail.replace(api_key, "[REDACTED]")

        raise RuntimeError(f"Groq API error ({response.status_code}): {error_detail}")

    try:
        return response.json()
    except Exception as exc:
        raise ValueError("Failed to parse Groq API response as JSON.") from exc


# ============================================================
# RESPONSE PARSER & VALIDATOR
# ============================================================

def parse_and_validate_response(response_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Extract and validate refactored_code and summary_of_changes from Groq response.
    """
    try:
        choices = response_data.get("choices")
        if not choices or not isinstance(choices, list) or len(choices) == 0:
            raise ValueError("Groq response missing 'choices' array.")

        message = choices[0].get("message", {})
        raw_content = message.get("content", "")
        if not raw_content or not isinstance(raw_content, str):
            raise ValueError("Groq response message content is empty.")

    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError(f"Malformed Groq response structure: {exc}") from exc

    # Clean markdown code blocks if the model wrapped the JSON
    cleaned_content = raw_content.strip()
    if cleaned_content.startswith("```"):
        # Strip ```json or ``` at beginning
        cleaned_content = re.sub(r"^```(?:json)?\s*", "", cleaned_content, flags=re.IGNORECASE)
        # Strip ``` at end
        cleaned_content = re.sub(r"\s*```$", "", cleaned_content)
        cleaned_content = cleaned_content.strip()

    try:
        parsed_json = json.loads(cleaned_content)
    except json.JSONDecodeError as exc:
        raise ValueError(f"Model output is not valid JSON: {exc}. Content snippet: {cleaned_content[:150]}") from exc

    if not isinstance(parsed_json, dict):
        raise ValueError("Model output JSON is not a dictionary object.")

    refactored_code = parsed_json.get("refactored_code")
    if not refactored_code or not isinstance(refactored_code, str) or not refactored_code.strip():
        raise ValueError("Model response contained empty or invalid 'refactored_code'.")

    summary_raw = parsed_json.get("summary_of_changes", [])
    if isinstance(summary_raw, list):
        summary_of_changes = [str(item) for item in summary_raw if str(item).strip()]
    elif isinstance(summary_raw, str) and summary_raw.strip():
        summary_of_changes = [summary_raw.strip()]
    else:
        summary_of_changes = ["Automated code quality refactoring applied."]

    problems_raw = parsed_json.get("problems_addressed", [])
    if isinstance(problems_raw, list):
        problems_addressed = [str(item) for item in problems_raw if str(item).strip()]
    elif isinstance(problems_raw, str) and problems_raw.strip():
        problems_addressed = [problems_raw.strip()]
    else:
        problems_addressed = []

    trade_offs_raw = parsed_json.get("trade_offs", [])
    if isinstance(trade_offs_raw, list):
        trade_offs = [str(item) for item in trade_offs_raw if str(item).strip()]
    elif isinstance(trade_offs_raw, str) and trade_offs_raw.strip():
        trade_offs = [trade_offs_raw.strip()]
    else:
        trade_offs = []

    return {
        "refactored_code": refactored_code,
        "summary_of_changes": summary_of_changes,
        "problems_addressed": problems_addressed,
        "trade_offs": trade_offs
    }


# ============================================================
# RULE-BASED FALLBACK MECHANISM
# ============================================================

def rule_based_fallback(
    code: str,
    language: str,
    detected_risks: Optional[List[Dict[str, Any]]] = None,
    recommended_actions: Optional[List[Dict[str, Any]]] = None,
    reason: str = "Fallback mechanism engaged."
) -> Dict[str, Any]:
    """
    Separated rule-based fallback mechanism.
    If no safe automated transformation can be guaranteed, returns the original
    code unchanged with transparent explanations.
    Does not pretend to be generative AI.
    """
    summary_of_changes = [
        f"Local fallback engaged: {reason}",
        "Original source code preserved without automated changes to guarantee zero behavioral regressions."
    ]

    if detected_risks:
        summary_of_changes.append(
            f"Identified {len(detected_risks)} structural risks requiring attention."
        )

    if recommended_actions:
        summary_of_changes.append(
            f"Recommended actions: {', '.join(a.get('action', '') if isinstance(a, dict) else str(a) for a in recommended_actions[:3])}"
        )

    return {
        "success": True,
        "refactored_code": code,
        "summary_of_changes": summary_of_changes,
        "problems_addressed": [f"Targeted {len(detected_risks)} detected structural risk factors."] if detected_risks else [],
        "trade_offs": ["Original code preserved unchanged during fallback."],
        "provider_used": "local_fallback",
        "fallback_used": True,
        "message": f"Refactoring fallback engaged: {reason}"
    }


# ============================================================
# MAIN REFACTORING FUNCTION INTERFACE
# ============================================================

def refactor_code(
    code: str,
    language: str,
    detected_risks: Optional[List[Dict[str, Any]]] = None,
    recommended_actions: Optional[List[Dict[str, Any]]] = None,
    api_key: Optional[str] = None,
    model: Optional[str] = None,
    timeout: Optional[float] = None
) -> Dict[str, Any]:
    """
    Main entry point for AI source code refactoring.

    Args:
        code: The original source code string.
        language: Programming language (Python, Java, C, C++).
        detected_risks: Optional list of detected risks from risk engine.
        recommended_actions: Optional list of recommendations from risk engine.
        api_key: Optional Groq API key override.
        model: Optional model name override.
        timeout: Optional request timeout in seconds.

    Returns:
        Structured dictionary matching project conventions:
        {
            "success": bool,
            "refactored_code": str,
            "summary_of_changes": List[str],
            "provider_used": "groq" | "local_fallback",
            "fallback_used": bool,
            "message": str
        }
    """
    # 1. Validate source code
    if code is None or not isinstance(code, str) or not code.strip():
        return {
            "success": False,
            "refactored_code": code or "",
            "summary_of_changes": [],
            "provider_used": "none",
            "fallback_used": False,
            "message": "Source code cannot be empty."
        }

    # 2. Validate programming language
    normalized_lang_key = (language or "").strip().lower()
    if normalized_lang_key not in SUPPORTED_LANGUAGES:
        valid_langs = "Python, Java, C, C++"
        return {
            "success": False,
            "refactored_code": code,
            "summary_of_changes": [],
            "provider_used": "none",
            "fallback_used": False,
            "message": f"Unsupported programming language '{language}'. Supported: {valid_langs}."
        }

    canonical_language = SUPPORTED_LANGUAGES[normalized_lang_key]

    # 3. Resolve Groq configuration
    config = get_groq_config(api_key=api_key, model=model, timeout=timeout)
    active_key = config["api_key"]
    active_model = config["model"]
    active_timeout = config["timeout"]

    # 4. Check API Key presence; if missing, trigger fallback immediately
    if not active_key:
        return rule_based_fallback(
            code=code,
            language=canonical_language,
            detected_risks=detected_risks,
            recommended_actions=recommended_actions,
            reason="GROQ_API_KEY environment variable is not configured."
        )

    # 5. Circuit breaker check (fail fast if Groq service is repeatedly failing)
    if not _groq_circuit_breaker.allow_request():
        logger.warning("Groq circuit breaker is OPEN; engaging immediate local fallback.")
        return rule_based_fallback(
            code=code,
            language=canonical_language,
            detected_risks=detected_risks,
            recommended_actions=recommended_actions,
            reason="External AI refactoring service is temporarily unavailable (circuit breaker open)."
        )

    # 6. Build prompts
    system_prompt = build_system_prompt(canonical_language)
    user_prompt = build_user_prompt(
        code=code,
        language=canonical_language,
        detected_risks=detected_risks,
        recommended_actions=recommended_actions
    )

    # 7. Call Groq API with circuit breaker, sanitized error handling, and fallback
    try:
        raw_response = call_groq_api(
            user_prompt=user_prompt,
            system_prompt=system_prompt,
            api_key=active_key,
            model=active_model,
            timeout=active_timeout
        )

        parsed = parse_and_validate_response(raw_response)
        _groq_circuit_breaker.record_success()

        return {
            "success": True,
            "refactored_code": parsed["refactored_code"],
            "summary_of_changes": parsed["summary_of_changes"],
            "problems_addressed": parsed.get("problems_addressed", []),
            "trade_offs": parsed.get("trade_offs", []),
            "provider_used": "groq",
            "fallback_used": False,
            "message": f"Code successfully refactored using Groq ({active_model})."
        }

    except TimeoutError as exc:
        _groq_circuit_breaker.record_failure()
        logger.warning(f"Groq API request timed out: {exc}")
        return rule_based_fallback(
            code=code,
            language=canonical_language,
            detected_risks=detected_risks,
            recommended_actions=recommended_actions,
            reason="Groq API request timed out."
        )
    except ConnectionError as exc:
        _groq_circuit_breaker.record_failure()
        logger.warning(f"Groq API connection error: {exc}")
        return rule_based_fallback(
            code=code,
            language=canonical_language,
            detected_risks=detected_risks,
            recommended_actions=recommended_actions,
            reason="Groq API service is unreachable."
        )
    except RuntimeError as exc:
        _groq_circuit_breaker.record_failure()
        logger.warning(f"Groq API rejected request: {exc}")
        status_match = re.search(r"\((\d{3})\)", str(exc))
        status_note = f" (HTTP {status_match.group(1)})" if status_match else ""
        return rule_based_fallback(
            code=code,
            language=canonical_language,
            detected_risks=detected_risks,
            recommended_actions=recommended_actions,
            reason=f"Groq API service returned an error{status_note}."
        )
    except ValueError as exc:
        logger.warning(f"Invalid Groq model response: {exc}")
        return rule_based_fallback(
            code=code,
            language=canonical_language,
            detected_risks=detected_risks,
            recommended_actions=recommended_actions,
            reason="Invalid model response received from external AI service."
        )
    except Exception as exc:
        _groq_circuit_breaker.record_failure()
        logger.warning(f"Unexpected error during Groq refactoring ({type(exc).__name__}): {exc}")
        return rule_based_fallback(
            code=code,
            language=canonical_language,
            detected_risks=detected_risks,
            recommended_actions=recommended_actions,
            reason="Unexpected error during AI refactoring; local fallback engaged."
        )
