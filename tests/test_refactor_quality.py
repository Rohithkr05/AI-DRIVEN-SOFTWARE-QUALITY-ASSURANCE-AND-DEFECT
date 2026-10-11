"""
CodeGuard AI - Test Suite for AI Refactoring Quality & Directives
Validates that refactoring instructions produce concise, maintainable,
and meaningfully improved code without code bloat, unnecessary helper functions,
excessive docstrings, or type annotation bloat.

Covers:
1. Deep nesting reduction (guard clauses, early returns).
2. Repeated conditional logic simplification (lookup tables, consolidated branches).
3. Already clean code handling (returned unchanged with transparent explanation).
4. Identical original and generated code handling across /refactor and /verify.
5. Functional equivalence on representative test inputs.
6. Structured response verification (refactored_code, summary_of_changes, problems_addressed, trade_offs).
"""

import sys
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi.testclient import TestClient
from backend.main import app
from src.refactoring.llm_service import (
    refactor_code,
    build_system_prompt,
    build_user_prompt,
    parse_and_validate_response,
    rule_based_fallback,
)
from src.verification.verification_service import reanalyze_code


class TestRefactoringQuality(unittest.TestCase):
    """
    Quality verification tests for AI refactoring service and endpoint.
    """

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    # =========================================================================
    # 1. DEEP NESTING REDUCTION TEST
    # =========================================================================
    def test_deep_nesting_reduction_and_early_returns(self):
        """
        Original code with deep nesting (4-5 levels) must be simplified
        using guard clauses or early returns, reducing cyclomatic complexity.
        """
        deeply_nested_code = (
            "def process_data(user, data, options):\n"
            "    if user is not None:\n"
            "        if user.get('active', False):\n"
            "            if data is not None:\n"
            "                if len(data) > 0:\n"
            "                    if options.get('validate', False):\n"
            "                        if len(data) > 2:\n"
            "                            return data.upper()\n"
            "                        else:\n"
            "                            return None\n"
            "                    else:\n"
            "                        return data.upper()\n"
            "    return None\n"
        )

        # Flat guard-clause refactoring candidate
        refactored_nested_code = (
            "def process_data(user, data, options):\n"
            "    if not user or not user.get('active', False) or not data:\n"
            "        return None\n"
            "    if options.get('validate', False) and len(data) <= 2:\n"
            "        return None\n"
            "    return data.upper()\n"
        )

        # 1. Verify metric improvement
        orig_analysis = reanalyze_code(deeply_nested_code, "Python", "nested.py")
        ref_analysis = reanalyze_code(refactored_nested_code, "Python", "nested.py")
        orig_metrics = orig_analysis["metrics"]
        ref_metrics = ref_analysis["metrics"]

        self.assertLess(ref_metrics["cyclomatic_complexity"], orig_metrics["cyclomatic_complexity"])
        self.assertLess(len(refactored_nested_code.splitlines()), len(deeply_nested_code.splitlines()))

        # 2. Verify functional equivalence across all combinations
        test_cases = [
            (None, "hello", {}),
            ({"active": False}, "hello", {}),
            ({"active": True}, None, {}),
            ({"active": True}, "", {}),
            ({"active": True}, "ok", {"validate": True}),
            ({"active": True}, "hello", {"validate": True}),
            ({"active": True}, "ok", {"validate": False}),
            ({"active": True}, "xyz", {}),
        ]

        env_orig = {}
        exec(deeply_nested_code, env_orig)
        orig_fn = env_orig["process_data"]

        env_ref = {}
        exec(refactored_nested_code, env_ref)
        ref_fn = env_ref["process_data"]

        for args in test_cases:
            self.assertEqual(orig_fn(*args), ref_fn(*args), f"Mismatch for input {args}")

    # =========================================================================
    # 2. REPEATED CONDITIONAL LOGIC SIMPLIFICATION
    # =========================================================================
    def test_repeated_conditional_logic_simplification(self):
        """
        Original code with repetitive customer_type branching and duplicate logic
        must be simplified without introducing unnecessary helper functions.
        """
        repetitive_code = (
            "def calculate_discount(customer_type, amount):\n"
            "    discount = 0\n"
            "    if customer_type == 'premium':\n"
            "        if amount > 1000:\n"
            "            discount = amount * 0.20\n"
            "        else:\n"
            "            discount = amount * 0.10\n"
            "    elif customer_type == 'regular':\n"
            "        if amount > 1000:\n"
            "            discount = amount * 0.10\n"
            "        else:\n"
            "            discount = amount * 0.05\n"
            "    elif customer_type == 'new':\n"
            "        if amount > 1000:\n"
            "            discount = amount * 0.05\n"
            "        else:\n"
            "            discount = 0\n"
            "    else:\n"
            "        discount = 0\n"
            "    return amount - discount\n"
        )

        concise_refactored = (
            "def calculate_discount(customer_type, amount):\n"
            "    rates = {\n"
            "        'premium': (0.20, 0.10),\n"
            "        'regular': (0.10, 0.05),\n"
            "        'new': (0.05, 0.0),\n"
            "    }\n"
            "    high_rate, low_rate = rates.get(customer_type, (0.0, 0.0))\n"
            "    rate = high_rate if amount > 1000 else low_rate\n"
            "    return amount - (amount * rate)\n"
        )

        # 1. Verify metric improvements
        orig_analysis = reanalyze_code(repetitive_code, "Python", "discount.py")
        ref_analysis = reanalyze_code(concise_refactored, "Python", "discount.py")
        orig_metrics = orig_analysis["metrics"]
        ref_metrics = ref_analysis["metrics"]

        self.assertLess(ref_metrics["cyclomatic_complexity"], orig_metrics["cyclomatic_complexity"])
        self.assertLess(ref_metrics["loc"], orig_metrics["loc"])

        # 2. Verify functional equivalence
        env_orig = {}
        exec(repetitive_code, env_orig)
        orig_fn = env_orig["calculate_discount"]

        env_ref = {}
        exec(concise_refactored, env_ref)
        ref_fn = env_ref["calculate_discount"]

        test_inputs = [
            ("premium", 1500),
            ("premium", 1000),
            ("premium", 500),
            ("regular", 2000),
            ("regular", 1000),
            ("regular", 800),
            ("new", 1200),
            ("new", 300),
            ("unknown", 500),
            ("guest", 1500),
            ("premium", 0),
        ]

        for c_type, amt in test_inputs:
            expected = orig_fn(c_type, amt)
            actual = ref_fn(c_type, amt)
            self.assertAlmostEqual(actual, expected, places=5, msg=f"Mismatch for ({c_type}, {amt})")

    # =========================================================================
    # 3. ALREADY CLEAN CODE HANDLING
    # =========================================================================
    def test_already_clean_code_instructions_and_handling(self):
        """
        When code is already concise, well-structured, and low complexity,
        the service must preserve it unchanged and transparently explain why.
        """
        clean_code = (
            "def compute_mean_and_sum(numbers):\n"
            "    if not numbers:\n"
            "        return 0, 0.0\n"
            "    total = sum(numbers)\n"
            "    return total, total / len(numbers)\n"
        )

        # Mock Groq LLM returning the code unchanged as instructed
        mock_groq_response = {
            "choices": [
                {
                    "message": {
                        "content": (
                            "{\n"
                            '  "refactored_code": "def compute_mean_and_sum(numbers):\\n    if not numbers:\\n        return 0, 0.0\\n    total = sum(numbers)\\n    return total, total / len(numbers)\\n",\n'
                            '  "summary_of_changes": ["Original code is already concise, idiomatic, and optimal; returned unchanged without artificial modifications."],\n'
                            '  "problems_addressed": ["No significant structural or complexity defects detected."],\n'
                            '  "trade_offs": ["None: original optimal implementation preserved."]\n'
                            "}"
                        )
                    }
                }
            ]
        }

        with patch("src.refactoring.llm_service.requests.post") as mock_post:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = mock_groq_response
            mock_post.return_value = mock_resp

            result = refactor_code(
                code=clean_code,
                language="Python",
                api_key="gsk_test_mock_key"
            )

            self.assertTrue(result["success"])
            self.assertFalse(result["fallback_used"])
            self.assertEqual(result["refactored_code"], clean_code)
            self.assertTrue(any("already" in s.lower() for s in result["summary_of_changes"]))
            self.assertEqual(len(result["problems_addressed"]), 1)
            self.assertEqual(len(result["trade_offs"]), 1)

    # =========================================================================
    # 4. IDENTICAL ORIGINAL AND GENERATED CODE HANDLING
    # =========================================================================
    def test_identical_original_and_generated_code_endpoint_flow(self):
        """
        If original code equals generated code (via model or fallback),
        verify that both /refactor and /verify handle it accurately without errors.
        """
        sample_code = (
            "def greet(name):\n"
            "    return f'Hello, {name}!'\n"
        )

        # 1. Test /refactor with fallback (which preserves original code)
        with patch.dict("os.environ", {}, clear=True):
            resp = self.client.post("/refactor", json={
                "code": sample_code,
                "filename": "greeter.py",
                "language": "Python",
                "detected_risks": [],
                "recommended_actions": []
            })
            self.assertEqual(resp.status_code, 200)
            data = resp.json()
            self.assertTrue(data["success"])
            self.assertTrue(data["fallback_used"])
            self.assertEqual(data["refactored_code"], sample_code)
            self.assertTrue(any("behavioral regressions" in s.lower() for s in data["summary_of_changes"]))

        # 2. Test /verify with identical original and refactored code
        verify_resp = self.client.post("/verify", json={
            "original_code": sample_code,
            "refactored_code": sample_code,
            "filename": "greeter.py",
            "language": "Python",
            "refactoring_accepted": True
        })

        self.assertEqual(verify_resp.status_code, 200)
        v_data = verify_resp.json()
        self.assertTrue(v_data["success"])
        self.assertEqual(v_data["overall_verification_status"], "PASSED")
        self.assertEqual(v_data["metric_comparison"]["complexity_difference"], 0)
        self.assertEqual(v_data["metric_comparison"]["branch_count_difference"], 0)
        self.assertEqual(len(v_data["improvements"]), 0)
        self.assertEqual(len(v_data["regressions"]), 0)

    # =========================================================================
    # 5. FUNCTIONAL EQUIVALENCE ON REPRESENTATIVE TEST INPUTS
    # =========================================================================
    def test_functional_equivalence_on_representative_inputs(self):
        """
        Verify that order processing and discount calculations maintain
        strict functional equivalence across a rich test matrix.
        """
        original_code = (
            "def calculate_discount(customer_type, amount):\n"
            "    discount = 0\n"
            "    if customer_type == 'premium':\n"
            "        if amount > 1000:\n"
            "            discount = amount * 0.20\n"
            "        else:\n"
            "            discount = amount * 0.10\n"
            "    elif customer_type == 'regular':\n"
            "        if amount > 1000:\n"
            "            discount = amount * 0.10\n"
            "        else:\n"
            "            discount = amount * 0.05\n"
            "    elif customer_type == 'new':\n"
            "        if amount > 1000:\n"
            "            discount = amount * 0.05\n"
            "        else:\n"
            "            discount = 0\n"
            "    else:\n"
            "        discount = 0\n"
            "    return amount - discount\n"
            "\n"
            "def process_orders(orders):\n"
            "    results = []\n"
            "    for order in orders:\n"
            "        if order['amount'] > 0:\n"
            "            if order['customer_type'] == 'premium':\n"
            "                results.append(calculate_discount('premium', order['amount']))\n"
            "            elif order['customer_type'] == 'regular':\n"
            "                results.append(calculate_discount('regular', order['amount']))\n"
            "            else:\n"
            "                results.append(calculate_discount('new', order['amount']))\n"
            "    return results\n"
        )

        refactored_code = (
            "def calculate_discount(customer_type, amount):\n"
            "    rates = {\n"
            "        'premium': (0.20, 0.10),\n"
            "        'regular': (0.10, 0.05),\n"
            "        'new': (0.05, 0.0),\n"
            "    }\n"
            "    high_rate, low_rate = rates.get(customer_type, (0.0, 0.0))\n"
            "    rate = high_rate if amount > 1000 else low_rate\n"
            "    return amount - (amount * rate)\n"
            "\n"
            "def process_orders(orders):\n"
            "    results = []\n"
            "    for order in orders:\n"
            "        amount = order.get('amount', 0)\n"
            "        if amount > 0:\n"
            "            ctype = order.get('customer_type', 'new')\n"
            "            target_type = ctype if ctype in ('premium', 'regular') else 'new'\n"
            "            results.append(calculate_discount(target_type, amount))\n"
            "    return results\n"
        )

        env_orig = {}
        exec(original_code, env_orig)

        env_ref = {}
        exec(refactored_code, env_ref)

        test_order_batches = [
            # Batch 1: Standard mix
            [
                {"customer_type": "premium", "amount": 1500},
                {"customer_type": "regular", "amount": 800},
                {"customer_type": "new", "amount": 1200},
            ],
            # Batch 2: Edge cases with zero and boundary amounts
            [
                {"customer_type": "premium", "amount": 1000},
                {"customer_type": "regular", "amount": 1000},
                {"customer_type": "new", "amount": 0},          # Zero amount skipped
                {"customer_type": "premium", "amount": -50},     # Negative skipped
            ],
            # Batch 3: Unknown customer types mapped to 'new'
            [
                {"customer_type": "guest", "amount": 500},
                {"customer_type": "vip_unknown", "amount": 2000},
            ],
            # Batch 4: Empty list
            [],
        ]

        for i, batch in enumerate(test_order_batches):
            orig_res = env_orig["process_orders"](batch)
            ref_res = env_ref["process_orders"](batch)
            self.assertEqual(len(orig_res), len(ref_res), f"Length mismatch in batch {i}")
            for j in range(len(orig_res)):
                self.assertAlmostEqual(orig_res[j], ref_res[j], places=5,
                                       msg=f"Value mismatch in batch {i}, order {j}")

    # =========================================================================
    # 6. SYSTEM PROMPT RULES & DIRECTIVES VERIFICATION
    # =========================================================================
    def test_prompt_directives_contain_all_required_rules(self):
        """
        Verify that system and user prompt construction explicitly contain
        all required anti-bloat and quality rules.
        """
        sys_prompt = build_system_prompt("Python")
        usr_prompt = build_user_prompt("x = 1", "Python")

        # 1. Anti-bloat rules
        self.assertIn("Avoid unnecessary helper functions", sys_prompt)
        self.assertIn("Do not split a simple function into multiple functions without a clear benefit", sys_prompt)
        self.assertIn("Avoid excessive comments and lengthy docstrings", sys_prompt)
        self.assertIn("Avoid adding type annotations everywhere unless they improve clarity", sys_prompt)
        self.assertIn("Do not sacrifice readability just to reduce LOC", sys_prompt)

        # 2. Complexity & branching rules
        self.assertIn("Reduce unnecessary nested conditions", sys_prompt)
        self.assertIn("Simplify complex conditional logic where safe", sys_prompt)
        self.assertIn("Remove duplicated code where possible", sys_prompt)
        self.assertIn("Do not claim that moving conditions into helper functions reduces total complexity", sys_prompt)

        # 3. Preservation & honesty rules
        self.assertIn("Preserve existing business logic and edge cases", sys_prompt)
        self.assertIn("If the original code is already reasonably optimized, return it unchanged and explain why", sys_prompt)
        self.assertIn("Do not invent improvements", sys_prompt)

        # 4. User prompt reinforcement
        self.assertIn("Do NOT create extra helper functions", usr_prompt)
        self.assertIn("Do NOT add lengthy docstrings", usr_prompt)

    # =========================================================================
    # 7. PARSER OUTPUT FORMAT VALIDATION (PROBLEMS & TRADE-OFFS)
    # =========================================================================
    def test_parser_extracts_problems_and_trade_offs(self):
        """
        Ensure parser extracts problems_addressed and trade_offs fields
        required by the refactoring quality specification.
        """
        raw_response = {
            "choices": [
                {
                    "message": {
                        "content": (
                            "{\n"
                            '  "refactored_code": "def test():\\n    return 1\\n",\n'
                            '  "summary_of_changes": ["Simplified implementation."],\n'
                            '  "problems_addressed": ["Unnecessary branching eliminated."],\n'
                            '  "trade_offs": ["None: clear simplification."]\n'
                            "}"
                        )
                    }
                }
            ]
        }

        parsed = parse_and_validate_response(raw_response)
        self.assertEqual(parsed["refactored_code"], "def test():\n    return 1\n")
        self.assertEqual(parsed["summary_of_changes"], ["Simplified implementation."])
        self.assertEqual(parsed["problems_addressed"], ["Unnecessary branching eliminated."])
        self.assertEqual(parsed["trade_offs"], ["None: clear simplification."])

    # =========================================================================
    # 8. API ENDPOINT RESPONSE STRUCTURE VERIFICATION
    # =========================================================================
    def test_api_endpoint_response_schema_completeness(self):
        """
        Verify /refactor API endpoint returns complete RefactorResponse schema
        including problems_addressed and trade_offs.
        """
        mock_groq_response = {
            "choices": [
                {
                    "message": {
                        "content": (
                            "{\n"
                            '  "refactored_code": "def process():\\n    return True\\n",\n'
                            '  "summary_of_changes": ["Streamlined process function."],\n'
                            '  "problems_addressed": ["Eliminated nested logic."],\n'
                            '  "trade_offs": ["None."]\n'
                            "}"
                        )
                    }
                }
            ]
        }

        with patch("src.refactoring.llm_service.requests.post") as mock_post:
            mock_resp = MagicMock()
            mock_resp.status_code = 200
            mock_resp.json.return_value = mock_groq_response
            mock_post.return_value = mock_resp

            resp = self.client.post("/refactor", json={
                "code": "def process():\n    if True:\n        return True\n",
                "filename": "process.py",
                "language": "Python"
            })

            self.assertEqual(resp.status_code, 200)
            data = resp.json()

            # Ensure all required response fields exist
            required_keys = [
                "success", "filename", "language", "refactored_code",
                "summary_of_changes", "problems_addressed", "trade_offs",
                "provider_used", "fallback_used", "message"
            ]
            for key in required_keys:
                self.assertIn(key, data, f"Missing key in RefactorResponse: {key}")

            self.assertEqual(data["problems_addressed"], ["Eliminated nested logic."])
            self.assertEqual(data["trade_offs"], ["None."])


if __name__ == "__main__":
    unittest.main()
