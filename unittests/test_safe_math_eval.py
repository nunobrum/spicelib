#!/usr/bin/env python
# -*- coding: utf-8 -*-
# -------------------------------------------------------------------------------
#
#  ███████╗██████╗ ██╗ ██████╗███████╗██╗     ██╗██████╗
#  ██╔════╝██╔══██╗██║██╔════╝██╔════╝██║     ██║██╔══██╗
#  ███████╗██████╔╝██║██║     █████╗  ██║     ██║██████╔╝
#  ╚════██║██╔═══╝ ██║██║     ██╔══╝  ██║     ██║██╔══██╗
#  ███████║██║     ██║╚██████╗███████╗███████╗██║██████╔╝
#  ╚══════╝╚═╝     ╚═╝ ╚═════╝╚══════╝╚══════╝╚═╝╚═════╝
#
# Name:        test_safe_math_eval.py
# Purpose:
"""Unit tests for safe_math_eval.py (original implementation)."""
#
# Author:      Nuno Brm
#
# License:     refer to the LICENSE file
# -------------------------------------------------------------------------------
import os  # platform independent paths
# ------------------------------------------------------------------------------
# Python Libs
import sys  # python path handling
import unittest  # performs test
import math
sys.path.append(
    os.path.abspath(os.path.dirname(os.path.abspath(__file__)) + "/../"))  # add project root to lib search path


from spicelib.utils.safe_math_eval import (
    MAX_AST_NODES,
    MAX_EXPONENT,
    MAX_EXPRESSION_LENGTH,
    SafeEvalError,
    safe_eval,
)


class TestSafeMathEval(unittest.TestCase):
    def test_arithmetic(self):
        cases = {
            "2 + 3": 5,
            "10 - 4": 6,
            "3 * 7": 21,
            "10 / 4": 2.5,
            "10 // 3": 3,
            "10 % 3": 1,
            "2 ** 8": 256,
            "2 + 3 * 4": 14,
            "(2 + 3) * 4": 20,
            "-5 + 2": -3,
            "+5": 5,
            "2 ** -3": 0.125,
        }
        for expression, expected in cases.items():
            with self.subTest(expression=expression):
                self.assertEqual(safe_eval(expression), expected)

    def test_math_functions(self):
        cases = [
            ("sin(pi / 2)", 1.0),
            ("cos(0)", 1.0),
            ("tan(pi / 4)", 1.0),
            ("exp(1)", math.e),
            ("log(e)", 1.0),
            ("log10(1000)", 3.0),
            ("log2(8)", 3.0),
            ("sqrt(16)", 4.0),
            ("abs(-12)", 12),
            ("round(3.14159, 2)", 3.14),
            ("min(3, 7, 2)", 2),
            ("max(3, 7, 2)", 7),
            ("floor(3.9)", 3),
            ("ceil(3.1)", 4),
            ("sqrt(abs(-16))", 4.0),
            ("hypot(3, 4)", 5.0),
            ("degrees(pi)", 180.0),
        ]
        for expression, expected in cases:
            with self.subTest(expression=expression):
                self.assertAlmostEqual(safe_eval(expression), expected)

    def test_constants(self):
        for name, expected in (("pi", math.pi), ("e", math.e), ("tau", math.tau)):
            with self.subTest(name=name):
                self.assertAlmostEqual(safe_eval(name), expected)

    def test_variables(self):
        self.assertEqual(safe_eval("x * 2", {"x": 5}), 10)
        self.assertEqual(safe_eval("a*x + b", {"a": 2, "x": 3, "b": 4}), 10)
        self.assertAlmostEqual(safe_eval("sin(x)", {"x": math.pi / 2}), 1.0)
        self.assertEqual(safe_eval("pi", {"pi": 3}), 3)
        self.assertTrue(safe_eval("enabled", {"enabled": True}))

    def test_comparisons(self):
        cases = {
            "3 == 3": True,
            "3 != 4": True,
            "3 < 5": True,
            "3 <= 3": True,
            "5 > 3": True,
            "5 >= 5": True,
            "1 < 3 < 5": True,
            "5 < 3": False,
            "1 < 3 > 5": False,
        }
        for expression, expected in cases.items():
            with self.subTest(expression=expression):
                self.assertIs(safe_eval(expression), expected)

    def test_boolean_expressions(self):
        self.assertIs(safe_eval("3 < 5 and 10 > 2"), True)
        self.assertIs(safe_eval("3 > 5 or 10 > 2"), True)
        self.assertIs(safe_eval("not (3 > 5)"), True)
        self.assertIs(safe_eval("False and 1 / 0"), False)
        self.assertIs(safe_eval("True or 1 / 0"), True)
        self.assertIs(
            safe_eval("enabled and x > 0", {"enabled": True, "x": 5}),
            True,
        )

    def test_conditional_expressions(self):
        self.assertEqual(safe_eval("10 if x > 0 else 20", {"x": 1}), 10)
        self.assertEqual(safe_eval("10 if x > 0 else 20", {"x": -1}), 20)
        self.assertEqual(safe_eval("5 if True else 1 / 0"), 5)

    def test_invalid_inputs(self):
        expressions = [
            "2 + * 3",
            "unknown + 1",
            "unknown_function(2)",
            "round(3.14, ndigits=1)",
            "'hello'",
            "1 + 2j",
            "True + 1",
            "abs(True)",
            "1 << 2",
        ]
        for expression in expressions:
            with self.subTest(expression=expression):
                with self.assertRaises(SafeEvalError):
                    safe_eval(expression)

    def test_invalid_parameters(self):
        for params in ({"invalid-name": 2}, {"x": "hello"}, {"x": []}):
            with self.subTest(params=params):
                with self.assertRaises(SafeEvalError):
                    safe_eval("x + 1", params)

        with self.assertRaises(TypeError):
            safe_eval(123)
        with self.assertRaises(TypeError):
            safe_eval("1 + 2", [1, 2])

    def test_math_errors(self):
        for expression in ("1 / 0", "1 % 0", "exp(1000)"):
            with self.subTest(expression=expression):
                with self.assertRaises(SafeEvalError):
                    safe_eval(expression)

        # The original module propagates math domain errors as ValueError.
        for expression in ("sqrt(-1)", "log(-1)"):
            with self.subTest(expression=expression):
                with self.assertRaises(ValueError):
                    safe_eval(expression)

    def test_disallowed_python_constructs(self):
        expressions = [
            "__import__('os')",
            "open('file.txt')",
            "(1).__class__",
            "(lambda x: x + 1)(2)",
            "[x for x in range(10)]",
            "[1, 2, 3][0]",
            "x = 5",
            "(1, 2)",
            "{'a': 1}",
            "f'{1 + 2}'",
        ]
        for expression in expressions:
            with self.subTest(expression=expression):
                with self.assertRaises(SafeEvalError):
                    safe_eval(expression)

    def test_resource_limits(self):
        with self.assertRaises(SafeEvalError):
            safe_eval("1" * (MAX_EXPRESSION_LENGTH + 1))

        with self.assertRaises(SafeEvalError):
            safe_eval(f"2 ** {MAX_EXPONENT + 1}")

        with self.assertRaises(SafeEvalError):
            safe_eval("1e101")

        expression = "+".join(["1"] * (MAX_AST_NODES + 1))
        with self.assertRaises(SafeEvalError):
            safe_eval(expression)

        with self.assertRaises(SafeEvalError):
            safe_eval("(-2) ** 0.5")


if __name__ == "__main__":
    unittest.main()
