"""
CodeGuard AI - Test Suite for Groq AI Refactoring Service
Validates standalone LLM service, error handling, prompt construction, and rule-based fallback.
Uses unittest.mock to simulate Groq API responses without requiring an external API key.
"""

import unittest
from unittest.mock import patch, MagicMock
import os
import sys
import json
from pathlib import Path
import requests

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.refactoring.llm_service import (
    refactor_code,
    rule_based_fallback,
    call_groq_api,
    parse_and_validate_response,
    get_groq_config,
    build_system_prompt,
    build_user_prompt,
    DEFAULT_GROQ_MODEL,
    DEFAULT_GROQ_TIMEOUT,
)


class TestGroqRefactoringService(unittest.TestCase):
    """
    Focused unit tests for Groq Refactoring Service.
    """

    def setUp(self):
        self.sample_python_code = (
            "def calculate_discount(price, customer_type, is_holiday, loyalty_years):\n"
            "    discount = 0.0\n"
            "    if customer_type == 'VIP':\n"
            "        if is_holiday:\n"
            "            if loyalty_years > 5:\n"
            "                discount = 0.35\n"
            "            else:\n"
            "                discount = 0.25\n"
            "        else:\n"
            "            discount = 0.20\n"
            "    elif customer_type == 'REGULAR':\n"
            "        if is_holiday:\n"
            "            discount = 0.10\n"
            "    return price * (1 - discount)\n"
        )
        self.sample_detected_risks = [
            {
                "severity": "HIGH",
                "risk": "High Cyclomatic Complexity",
                "value": 11,
                "unit": "",
                "why": "Deeply nested conditions increase defect likelihood."
            }
        ]
        self.sample_recommended_actions = [
            {
                "priority": 1,
                "action": "Use guard clauses and early returns",
                "description": "Simplify nested conditions to reduce branching."
            }
        ]

    # ---------------------------------------------------------
    # TEST 1: Missing API Key Triggering Fallback
    # ---------------------------------------------------------
    def test_missing_api_key_triggers_fallback(self):
        """When GROQ_API_KEY is missing, service must engage local fallback."""
        with patch.dict(os.environ, {}, clear=True):
            result = refactor_code(
                code=self.sample_python_code,
                language="Python",
                detected_risks=self.sample_detected_risks,
                recommended_actions=self.sample_recommended_actions,
                api_key=""
            )

            self.assertTrue(result["success"])
            self.assertTrue(result["fallback_used"])
            self.assertEqual(result["provider_used"], "local_fallback")
            self.assertEqual(result["refactored_code"], self.sample_python_code)
            self.assertIn("GROQ_API_KEY", result["message"])

    # ---------------------------------------------------------
    # TEST 2: Empty Source Code
    # ---------------------------------------------------------
    def test_empty_source_code_rejected(self):
        """Empty or whitespace-only code must return error without calling API."""
        for empty_code in ["", "   \n\t  ", None]:
            result = refactor_code(
                code=empty_code,
                language="Python",
                api_key="gsk_test_key"
            )
            self.assertFalse(result["success"])
            self.assertEqual(result["provider_used"], "none")
            self.assertIn("cannot be empty", result["message"])

    # ---------------------------------------------------------
    # TEST 3: Unsupported Programming Language
    # ---------------------------------------------------------
    def test_unsupported_language_rejected(self):
        """Unsupported languages must return clear error message."""
        for invalid_lang in ["Ruby", "Rust", "Go", "Kotlin", "Swift"]:
            result = refactor_code(
                code=self.sample_python_code,
                language=invalid_lang,
                api_key="gsk_test_key"
            )
            self.assertFalse(result["success"])
            self.assertEqual(result["provider_used"], "none")
            self.assertIn("Unsupported programming language", result["message"])

    def test_supported_languages_accepted(self):
        """Python, Java, C, and C++ (and common aliases) must be accepted."""
        valid_inputs = ["Python", "python", "py", "Java", "java", "C", "c", "C++", "c++", "cpp"]
        for valid_lang in valid_inputs:
            # We pass empty API key so it safely falls back after language validation succeeds
            result = refactor_code(
                code=self.sample_python_code,
                language=valid_lang,
                api_key=""
            )
            self.assertTrue(result["success"])
            self.assertTrue(result["fallback_used"])

    # ---------------------------------------------------------
    # TEST 4: Groq API Timeout
    # ---------------------------------------------------------
    @patch("src.refactoring.llm_service.requests.post")
    def test_groq_api_timeout_triggers_fallback(self, mock_post):
        """Request timeout must trigger local fallback with sanitized explanation."""
        mock_post.side_effect = requests.exceptions.Timeout("Connection timed out after 60s")

        result = refactor_code(
            code=self.sample_python_code,
            language="Python",
            api_key="gsk_mock_api_key_secret",
            timeout=10.0
        )

        self.assertTrue(result["success"])
        self.assertTrue(result["fallback_used"])
        self.assertEqual(result["provider_used"], "local_fallback")
        self.assertEqual(result["refactored_code"], self.sample_python_code)
        self.assertIn("timed out", result["message"].lower())
        # Ensure API key is NEVER leaked in the message
        self.assertNotIn("gsk_mock_api_key_secret", result["message"])

    # ---------------------------------------------------------
    # TEST 5: Groq API HTTP Error (401, 429, 500)
    # ---------------------------------------------------------
    @patch("src.refactoring.llm_service.requests.post")
    def test_groq_api_http_error_triggers_fallback(self, mock_post):
        """HTTP error responses from Groq must fall back gracefully."""
        mock_response = MagicMock()
        mock_response.status_code = 401
        mock_response.json.return_value = {
            "error": {
                "message": "Invalid API Key provided.",
                "type": "invalid_request_error"
            }
        }
        mock_post.return_value = mock_response

        result = refactor_code(
            code=self.sample_python_code,
            language="Python",
            api_key="gsk_invalid_test_key"
        )

        self.assertTrue(result["success"])
        self.assertTrue(result["fallback_used"])
        self.assertEqual(result["provider_used"], "local_fallback")
        self.assertEqual(result["refactored_code"], self.sample_python_code)
        self.assertIn("401", result["message"])
        self.assertNotIn("gsk_invalid_test_key", result["message"])

    # ---------------------------------------------------------
    # TEST 6: Invalid Model Responses
    # ---------------------------------------------------------
    def test_invalid_model_response_non_json(self):
        """Non-JSON model output must raise ValueError and be caught."""
        raw_response = {
            "choices": [
                {
                    "message": {
                        "content": "I cannot refactor this code because it is already good."
                    }
                }
            ]
        }
        with self.assertRaises(ValueError):
            parse_and_validate_response(raw_response)

    def test_invalid_model_response_empty_code(self):
        """Model output with empty refactored_code must be rejected."""
        raw_response = {
            "choices": [
                {
                    "message": {
                        "content": '{"refactored_code": "   ", "summary_of_changes": ["None"]}'
                    }
                }
            ]
        }
        with self.assertRaises(ValueError):
            parse_and_validate_response(raw_response)

    @patch("src.refactoring.llm_service.requests.post")
    def test_invalid_model_response_triggers_fallback(self, mock_post):
        """When model output cannot be parsed, refactor_code must fall back."""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "choices": [
                {
                    "message": {
                        "content": "This is plain text instead of requested JSON schema."
                    }
                }
            ]
        }
        mock_post.return_value = mock_response

        result = refactor_code(
            code=self.sample_python_code,
            language="Python",
            api_key="gsk_test_key"
        )

        self.assertTrue(result["success"])
        self.assertTrue(result["fallback_used"])
        self.assertEqual(result["provider_used"], "local_fallback")
        self.assertEqual(result["refactored_code"], self.sample_python_code)
        self.assertIn("Invalid model response", result["message"])

    # ---------------------------------------------------------
    # TEST 7: Successful Mocked Groq Response
    # ---------------------------------------------------------
    @patch("src.refactoring.llm_service.requests.post")
    def test_successful_groq_refactoring(self, mock_post):
        """Successful Groq response must return parsed code and changes."""
        refactored_code_sample = (
            "def calculate_discount(price, customer_type, is_holiday, loyalty_years):\n"
            "    \"\"\"Calculate price discount using early returns.\"\"\"\n"
            "    if customer_type == 'VIP':\n"
            "        if is_holiday and loyalty_years > 5:\n"
            "            return price * 0.65\n"
            "        return price * 0.75 if is_holiday else price * 0.80\n"
            "    if customer_type == 'REGULAR' and is_holiday:\n"
            "        return price * 0.90\n"
            "    return price\n"
        )

        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "id": "chatcmpl-mock-12345",
            "choices": [
                {
                    "message": {
                        "content": (
                            "{\n"
                            f'  "refactored_code": {json.dumps(refactored_code_sample)},\n'
                            '  "summary_of_changes": [\n'
                            '    "Replaced nested if conditions with guard clauses and early returns.",\n'
                            '    "Reduced cyclomatic complexity from 11 to 4.",\n'
                            '    "Added function docstrings explaining discount calculation."\n'
                            '  ]\n'
                            "}"
                        )
                    }
                }
            ]
        }
        mock_post.return_value = mock_response

        result = refactor_code(
            code=self.sample_python_code,
            language="Python",
            detected_risks=self.sample_detected_risks,
            recommended_actions=self.sample_recommended_actions,
            api_key="gsk_test_api_key_valid",
            model="llama-3.3-70b-versatile"
        )

        self.assertTrue(result["success"])
        self.assertFalse(result["fallback_used"])
        self.assertEqual(result["provider_used"], "groq")
        self.assertEqual(result["refactored_code"], refactored_code_sample)
        self.assertEqual(len(result["summary_of_changes"]), 3)
        self.assertIn("Replaced nested if conditions", result["summary_of_changes"][0])
        self.assertIn("llama-3.3-70b-versatile", result["message"])

    # ---------------------------------------------------------
    # TEST 8: Markdown Fence Handling in Groq Output
    # ---------------------------------------------------------
    def test_markdown_fence_cleaning(self):
        """If model returns JSON inside ```json ... ```, parser must extract clean JSON."""
        markdown_wrapped = (
            "```json\n"
            "{\n"
            '  "refactored_code": "def hello():\\n    return 42\\n",\n'
            '  "summary_of_changes": ["Simplified function"]\n'
            "}\n"
            "```"
        )
        parsed = parse_and_validate_response({
            "choices": [{"message": {"content": markdown_wrapped}}]
        })
        self.assertEqual(parsed["refactored_code"], "def hello():\n    return 42\n")
        self.assertEqual(parsed["summary_of_changes"], ["Simplified function"])

    # ---------------------------------------------------------
    # TEST 9: Direct Fallback Function Behavior
    # ---------------------------------------------------------
    def test_direct_rule_based_fallback(self):
        """Rule-based fallback must preserve original code and return honest transparency."""
        result = rule_based_fallback(
            code=self.sample_python_code,
            language="Python",
            detected_risks=self.sample_detected_risks,
            recommended_actions=self.sample_recommended_actions,
            reason="Service offline."
        )

        self.assertTrue(result["success"])
        self.assertTrue(result["fallback_used"])
        self.assertEqual(result["provider_used"], "local_fallback")
        self.assertEqual(result["refactored_code"], self.sample_python_code)
        self.assertTrue(any("behavioral regressions" in item.lower() for item in result["summary_of_changes"]))

    # ---------------------------------------------------------
    # TEST 10: Configurable Model & Timeout
    # ---------------------------------------------------------
    def test_configurable_model_and_timeout(self):
        """Environment and parameter overrides for model and timeout must be respected."""
        with patch.dict(os.environ, {
            "GROQ_MODEL": "mixtral-8x7b-32768",
            "GROQ_TIMEOUT": "45.5",
            "GROQ_API_KEY": "gsk_env_key"
        }):
            config = get_groq_config()
            self.assertEqual(config["model"], "mixtral-8x7b-32768")
            self.assertEqual(config["timeout"], 45.5)
            self.assertEqual(config["api_key"], "gsk_env_key")

            # Parameter override priority
            param_config = get_groq_config(model="llama-3.1-8b-instant", timeout=15)
            self.assertEqual(param_config["model"], "llama-3.1-8b-instant")
            self.assertEqual(param_config["timeout"], 15.0)


if __name__ == "__main__":
    unittest.main()
