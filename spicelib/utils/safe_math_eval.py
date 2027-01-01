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
# Name:        float_unit.py
# Purpose:
"""
Restricted mathematical expression evaluator.

Python 3.14 compatible.

Usage:
    safe_eval("sin(x) + exp(y)", {"x": 1.0, "y": 2.0})

Only explicitly supported mathematical expressions are accepted.
"""
#
# Author:      Nuno Brum (nuno.brum@gmail.com)
#
# Created:     01-01-2027
# License:     refer to the LICENSE file
#
# -------------------------------------------------------------------------------

import ast
import math
import operator
import numpy as np

import math

def cbrt(x):
    if hasattr(math, "cbrt"):
        return math.cbrt(x)
    return math.copysign(abs(x) ** (1.0 / 3.0), x)

class SafeEvalError(ValueError):
    """Raised when an expression contains unsupported operations."""


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

MAX_EXPRESSION_LENGTH = 2000
MAX_AST_NODES = 200
MAX_DEPTH = 30
MAX_ABS_VALUE = 1e100
MAX_INTEGER_BITS = 256
MAX_EXPONENT = 100


# ---------------------------------------------------------
# Supported operators
# ---------------------------------------------------------

BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
    ast.Not: operator.not_,
}

COMPARISON_OPERATORS = {
    ast.Eq: operator.eq,
    ast.NotEq: operator.ne,
    ast.Lt: operator.lt,
    ast.LtE: operator.le,
    ast.Gt: operator.gt,
    ast.GtE: operator.ge,
}


# ---------------------------------------------------------
# Supported mathematical functions
# ---------------------------------------------------------

FUNCTIONS = {
    # Basic
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,

    # Powers and logarithms
    "sqrt": math.sqrt,
    "cbrt": cbrt,
    "exp": math.exp,
    "exp2": math.exp2,
    "expm1": math.expm1,
    "log": math.log,
    "log10": math.log10,
    "log2": math.log2,
    "log1p": math.log1p,
    "pow": math.pow,

    # Trigonometric
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "atan2": math.atan2,

    # Hyperbolic
    "sinh": math.sinh,
    "cosh": math.cosh,
    "tanh": math.tanh,
    "asinh": math.asinh,
    "acosh": math.acosh,
    "atanh": math.atanh,

    # Rounding
    "floor": math.floor,
    "ceil": math.ceil,
    "trunc": math.trunc,

    # Miscellaneous
    "hypot": math.hypot,
    "degrees": math.degrees,
    "radians": math.radians,
    "fmod": math.fmod,
    "remainder": math.remainder,
    "copysign": math.copysign,

    # Special functions
    "erf": math.erf,
    "erfc": math.erfc,
    "gamma": math.gamma,
    "lgamma": math.lgamma,
}


CONSTANTS = {
    "pi": math.pi,
    "e": math.e,
    "tau": math.tau,
}


# ---------------------------------------------------------
# Validation
# ---------------------------------------------------------

def _check_number(value):

    if type(value) is bool:
        return value

    if type(value) is int:
        if value.bit_length() > MAX_INTEGER_BITS:
            raise SafeEvalError("Integer exceeds allowed size")

    elif type(value) is float:
        if not math.isfinite(value):
            raise SafeEvalError("Non-finite numeric value")

    elif isinstance(value, np.ndarray):
        if not np.issubdtype(value.dtype, np.number):
            raise SafeEvalError("Array contains non-numeric values")
        if not np.all(np.isfinite(value)):
            raise SafeEvalError("Array contains non-finite numeric values")
        if np.any(np.abs(value) > MAX_ABS_VALUE):
            raise SafeEvalError("Array contains numeric values exceeding allowed range")

    else:
        raise SafeEvalError(f"Unsupported numeric type: {type(value)}")

    if isinstance(value, (int, float)):
        if abs(value) > MAX_ABS_VALUE:
            raise SafeEvalError("Numeric value exceeds allowed range")
    elif isinstance(value, np.ndarray):
        if np.any(np.abs(value) > MAX_ABS_VALUE):
            raise SafeEvalError("Array contains numeric values exceeding allowed range")

    return value


def _check_result(value):
    """Validate the result of an operation."""

    return _check_number(value)


# ---------------------------------------------------------
# AST evaluator
# ---------------------------------------------------------

def _evaluate(node, parameters, depth=0):

    if depth > MAX_DEPTH:
        raise SafeEvalError("Expression nesting too deep")

    def evaluate(child):
        return _evaluate(child, parameters, depth + 1)

    # Numeric and Boolean constants
    if isinstance(node, ast.Constant):
        return _check_number(node.value)

    # Variables and mathematical constants
    if isinstance(node, ast.Name):

        if node.id in parameters:
            return _check_number(parameters[node.id])

        if node.id in CONSTANTS:
            return CONSTANTS[node.id]

        raise SafeEvalError(
            f"Unknown variable: {node.id}"
        )

    # Binary arithmetic operators
    if isinstance(node, ast.BinOp):

        op = BINARY_OPERATORS.get(type(node.op))

        if op is None:
            raise SafeEvalError("Unsupported binary operator")

        left = evaluate(node.left)
        right = evaluate(node.right)

        if type(left) is bool or type(right) is bool:
            raise SafeEvalError("Boolean arithmetic is not allowed")

        if isinstance(node.op, ast.Pow):
            if abs(right) > MAX_EXPONENT:
                raise SafeEvalError("Exponent exceeds allowed range")

            if left < 0 and not float(right).is_integer():
                raise SafeEvalError("Complex results are not supported")

        result = op(left, right)

        return _check_result(result)

    # Unary operators
    if isinstance(node, ast.UnaryOp):

        op = UNARY_OPERATORS.get(type(node.op))

        if op is None:
            raise SafeEvalError("Unsupported unary operator")

        operand = evaluate(node.operand)

        if isinstance(node.op, ast.Not):
            return not operand

        if type(operand) is bool:
            raise SafeEvalError("Boolean arithmetic is not allowed")

        return _check_result(op(operand))

    # Comparisons
    if isinstance(node, ast.Compare):

        left = evaluate(node.left)

        for op_node, comparator in zip(
            node.ops, node.comparators
        ):

            op = COMPARISON_OPERATORS.get(type(op_node))

            if op is None:
                raise SafeEvalError("Unsupported comparison operator")

            right = evaluate(comparator)

            if not op(left, right):
                return False

            left = right

        return True

    # Boolean operators
    if isinstance(node, ast.BoolOp):

        if isinstance(node.op, ast.And):

            for value in node.values:
                if not bool(evaluate(value)):
                    return False

            return True

        if isinstance(node.op, ast.Or):

            for value in node.values:
                if bool(evaluate(value)):
                    return True

            return False

        raise SafeEvalError("Unsupported Boolean operator")

    # Conditional expressions
    if isinstance(node, ast.IfExp):

        condition = evaluate(node.test)

        if condition:
            return evaluate(node.body)

        return evaluate(node.orelse)

    # Mathematical function calls
    if isinstance(node, ast.Call):

        if not isinstance(node.func, ast.Name):
            raise SafeEvalError("Only direct function calls are allowed")

        function_name = node.func.id

        function = FUNCTIONS.get(function_name)

        if function is None:
            raise SafeEvalError(
                f"Function not allowed: {function_name}"
            )

        if node.keywords:
            raise SafeEvalError(
                "Keyword arguments are not supported"
            )

        args = [evaluate(arg) for arg in node.args]

        if any(type(arg) is bool for arg in args):
            raise SafeEvalError(
                "Boolean function arguments are not allowed"
            )

        try:
            result = function(*args)

        except (ValueError, OverflowError, ZeroDivisionError) as exc:
            raise SafeEvalError(
                f"Mathematical evaluation failed: {exc}"
            ) from exc

        return _check_result(result)

    # Everything else is rejected
    raise SafeEvalError(
        f"Unsupported expression: {type(node).__name__}"
    )


# ---------------------------------------------------------
# Public API
# ---------------------------------------------------------

def safe_eval(expression: str, parameter_dict=None):
    """
    Evaluate a restricted mathematical expression.

    Parameters
    ----------
    expression : str
        Mathematical expression to evaluate.

    parameter_dict : dict, optional
        Variables available to the expression.
        Values must be int, float, or bool.

    Returns
    -------
    int, float, or bool

    Raises
    ------
    SafeEvalError
        If the expression contains unsupported operations.
    """

    if not isinstance(expression, str):
        raise TypeError("Expression must be a string")

    if len(expression) > MAX_EXPRESSION_LENGTH:
        raise SafeEvalError("Expression is too long")

    if parameter_dict is None:
        parameter_dict = {}

    if not isinstance(parameter_dict, dict):
        raise TypeError("parameter_dict must be a dictionary")

    # Validate parameters
    for name, value in parameter_dict.items():

        if not isinstance(name, str) or not name.isidentifier():
            raise SafeEvalError(
                f"Invalid variable name: {name!r}"
            )

        _check_number(value)

    try:
        tree = ast.parse(expression, mode="eval")

        # Limit AST complexity
        node_count = sum(1 for _ in ast.walk(tree))

        if node_count > MAX_AST_NODES:
            raise SafeEvalError("Expression is too complex")

        return _evaluate(tree.body, parameter_dict)

    except (SyntaxError, RecursionError) as exc:
        raise SafeEvalError("Invalid expression") from exc

    except (OverflowError, ZeroDivisionError) as exc:
        raise SafeEvalError(str(exc)) from exc