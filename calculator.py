#!/usr/bin/env python3
"""Interactive calculator with safe expression parsing, domain discovery, and plotting."""

from __future__ import annotations

import ast
import math
import operator
import re
import sys
from collections.abc import Callable
from pathlib import Path

from prompt_toolkit import PromptSession
from prompt_toolkit.history import FileHistory

class CalculatorError(ValueError):
    """Raised when an expression is invalid or cannot be evaluated."""


CONSTANTS = {
    "pi": math.pi,
    "e": math.e,
    "tau": math.tau,
}

MATH_FUNCTIONS: dict[str, Callable[..., float]] = {
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "sinh": math.sinh,
    "cosh": math.cosh,
    "tanh": math.tanh,
    "sqrt": math.sqrt,
    "exp": math.exp,
    "log": math.log,
    "ln": math.log,
    "log10": math.log10,
    "log2": math.log2,
    "abs": abs,
    "floor": math.floor,
    "ceil": math.ceil,
    "pow": pow,
}

BINARY_OPERATORS: dict[type[ast.operator], Callable[[float, float], float]] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}

UNARY_OPERATORS: dict[type[ast.unaryop], Callable[[float], float]] = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


def _parse(expression: str) -> ast.Expression:
    if not expression.strip():
        raise CalculatorError("Enter an expression.")
    if len(expression) > 500:
        raise CalculatorError("Expressions must be 500 characters or fewer.")
    try:
        return ast.parse(expression.replace("^", "**"), mode="eval")
    except SyntaxError as exc:
        raise CalculatorError(f"Invalid expression: {exc.msg}.") from exc


def _evaluate_node(node: ast.AST, variables: dict[str, object]) -> object:
    if isinstance(node, ast.Expression):
        return _evaluate_node(node.body, variables)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return node.value
    if isinstance(node, ast.Name):
        if node.id in variables:
            return variables[node.id]
        if node.id in CONSTANTS:
            return CONSTANTS[node.id]
        raise CalculatorError(f"Unknown name '{node.id}'.")
    if isinstance(node, ast.BinOp) and type(node.op) in BINARY_OPERATORS:
        left = _evaluate_node(node.left, variables)
        right = _evaluate_node(node.right, variables)
        return BINARY_OPERATORS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in UNARY_OPERATORS:
        return UNARY_OPERATORS[type(node.op)](_evaluate_node(node.operand, variables))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        function = MATH_FUNCTIONS.get(node.func.id)
        if function is None:
            raise CalculatorError(f"Unknown function '{node.func.id}'.")
        if node.keywords:
            raise CalculatorError("Named function arguments are not supported.")
        arguments = [_evaluate_node(argument, variables) for argument in node.args]
        return function(*arguments)
    raise CalculatorError("That expression contains an unsupported operation.")


def evaluate(expression: str) -> object:
    """Evaluate an arithmetic expression without executing arbitrary Python."""
    try:
        return _evaluate_node(_parse(expression), {})
    except CalculatorError:
        raise
    except (ArithmeticError, TypeError, ValueError) as exc:
        raise CalculatorError(str(exc) or "The expression could not be evaluated.") from exc


def _to_symbolic(node: ast.AST, symbol: object, sympy: object) -> object:
    if isinstance(node, ast.Expression):
        return _to_symbolic(node.body, symbol, sympy)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return sympy.sympify(node.value)
    if isinstance(node, ast.Name):
        if node.id == "x":
            return symbol
        if node.id == "pi":
            return sympy.pi
        if node.id == "e":
            return sympy.E
        if node.id == "tau":
            return 2 * sympy.pi
        raise CalculatorError("Domain discovery only accepts expressions in x.")
    if isinstance(node, ast.BinOp) and type(node.op) in BINARY_OPERATORS:
        left = _to_symbolic(node.left, symbol, sympy)
        right = _to_symbolic(node.right, symbol, sympy)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            return left / right
        if isinstance(node.op, ast.FloorDiv):
            return sympy.floor(left / right)
        if isinstance(node.op, ast.Mod):
            return sympy.Mod(left, right)
        return left**right
    if isinstance(node, ast.UnaryOp) and type(node.op) in UNARY_OPERATORS:
        operand = _to_symbolic(node.operand, symbol, sympy)
        return operand if isinstance(node.op, ast.UAdd) else -operand
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        if node.keywords:
            raise CalculatorError("Named function arguments are not supported.")
        functions = {
            "sin": sympy.sin,
            "cos": sympy.cos,
            "tan": sympy.tan,
            "asin": sympy.asin,
            "acos": sympy.acos,
            "atan": sympy.atan,
            "sinh": sympy.sinh,
            "cosh": sympy.cosh,
            "tanh": sympy.tanh,
            "sqrt": sympy.sqrt,
            "exp": sympy.exp,
            "log": sympy.log,
            "ln": sympy.log,
            "log10": lambda value: sympy.log(value, 10),
            "log2": lambda value: sympy.log(value, 2),
            "abs": sympy.Abs,
            "floor": sympy.floor,
            "ceil": sympy.ceiling,
            "pow": lambda base, exponent: base**exponent,
        }
        function = functions.get(node.func.id)
        if function is None:
            raise CalculatorError(f"Unknown function '{node.func.id}'.")
        arguments = [_to_symbolic(argument, symbol, sympy) for argument in node.args]
        return function(*arguments)
    raise CalculatorError("That expression contains an unsupported operation.")


def discover_domain(expression: str) -> str:
    """Return the real domain of an expression in x using SymPy."""
    try:
        import sympy
    except ImportError as exc:
        raise CalculatorError(
            "Domain discovery requires SymPy. Install dependencies with: "
            "python -m pip install -r requirements.txt"
        ) from exc

    symbol = sympy.Symbol("x", real=True)
    symbolic_expression = _to_symbolic(_parse(expression), symbol, sympy)
    try:
        domain = sympy.calculus.util.continuous_domain(
            symbolic_expression, symbol, sympy.S.Reals
        )
    except (NotImplementedError, TypeError, ValueError) as exc:
        raise CalculatorError(f"Could not determine the domain: {exc}") from exc
    return str(domain)


def plot_expression(
    expressions: str,
    lower: float | None = None,
    upper: float | None = None,
    axes: object = None,
    y_lower: float | None = None,
    y_upper: float | None = None,
) -> None:
    try:
        import numpy as np
    except ImportError as exc:
        raise CalculatorError(
            "Plotting requires NumPy and Matplotlib. Install dependencies with: "
            "python -m pip install -r requirements.txt"
        ) from exc

    lower = -10.0 if lower is None else lower
    upper = 10.0 if upper is None else upper
    if not math.isfinite(lower) or not math.isfinite(upper) or lower >= upper:
        raise CalculatorError("Plot bounds must be finite, with xmin smaller than xmax.")
    if (y_lower is not None and not math.isfinite(y_lower)) or (
        y_upper is not None and not math.isfinite(y_upper)
    ):
        raise CalculatorError("Y plot bounds must be finite numbers.")

    expression_list = [part.strip() for part in expressions.split(",")]
    if not expression_list or any(not part for part in expression_list):
        raise CalculatorError("Separate graph expressions with ',' and do not leave an expression empty.")

    numpy_functions = {
        "sin": np.sin,
        "cos": np.cos,
        "tan": np.tan,
        "asin": np.arcsin,
        "acos": np.arccos,
        "atan": np.arctan,
        "sinh": np.sinh,
        "cosh": np.cosh,
        "tanh": np.tanh,
        "sqrt": np.sqrt,
        "exp": np.exp,
        "log": np.log,
        "ln": np.log,
        "log10": np.log10,
        "log2": np.log2,
        "abs": np.abs,
        "floor": np.floor,
        "ceil": np.ceil,
        "pow": np.power,
    }

    def evaluate_array(node: ast.AST, x_values: object) -> object:
        if isinstance(node, ast.Expression):
            return evaluate_array(node.body, x_values)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
            return node.value
        if isinstance(node, ast.Name):
            if node.id == "x":
                return x_values
            if node.id in CONSTANTS:
                return CONSTANTS[node.id]
            raise CalculatorError(f"Unknown name '{node.id}'.")
        if isinstance(node, ast.BinOp) and type(node.op) in BINARY_OPERATORS:
            left = evaluate_array(node.left, x_values)
            right = evaluate_array(node.right, x_values)
            if isinstance(node.op, ast.Add):
                return np.add(left, right)
            if isinstance(node.op, ast.Sub):
                return np.subtract(left, right)
            if isinstance(node.op, ast.Mult):
                return np.multiply(left, right)
            if isinstance(node.op, ast.Div):
                return np.divide(left, right)
            if isinstance(node.op, ast.FloorDiv):
                return np.floor_divide(left, right)
            if isinstance(node.op, ast.Mod):
                return np.mod(left, right)
            return np.power(left, right)
        if isinstance(node, ast.UnaryOp) and type(node.op) in UNARY_OPERATORS:
            value = evaluate_array(node.operand, x_values)
            return value if isinstance(node.op, ast.UAdd) else np.negative(value)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            function = numpy_functions.get(node.func.id)
            if function is None:
                raise CalculatorError(f"Unknown function '{node.func.id}'.")
            if node.keywords:
                raise CalculatorError("Named function arguments are not supported.")
            arguments = [evaluate_array(argument, x_values) for argument in node.args]
            if node.func.id == "log" and len(arguments) == 2:
                return np.log(arguments[0]) / np.log(arguments[1])
            return function(*arguments)
        raise CalculatorError("That expression contains an unsupported operation.")

    x_values = np.linspace(lower, upper, 2000)
    plotted_series = []
    outlier_limits = []
    curve_scales = []
    for expression in expression_list:
        try:
            with np.errstate(all="ignore"):
                y_values = np.asarray(evaluate_array(_parse(expression), x_values), dtype=float)
        except CalculatorError:
            raise
        except (ArithmeticError, TypeError, ValueError) as exc:
            raise CalculatorError(str(exc) or "The expression could not be plotted.") from exc
        if y_values.ndim == 0:
            y_values = np.full_like(x_values, y_values)
        y_values = np.broadcast_to(y_values, x_values.shape).copy()
        y_values[~np.isfinite(y_values)] = np.nan

        finite_values = y_values[np.isfinite(y_values)]
        if finite_values.size >= 20:
            quantiles = [10, 90] if len(expression_list) > 1 else [2, 98]
            low_quantile, high_quantile = np.percentile(finite_values, quantiles)
            central_span = high_quantile - low_quantile
            full_span = np.ptp(finite_values)
            if central_span > 0 and full_span > 8 * central_span:
                padding = central_span * 0.08
                y_limits = (low_quantile - padding, high_quantile + padding)
                outlier_limits.append(y_limits)
                curve_scales.append(max(abs(bound) for bound in y_limits))
            else:
                curve_scales.append(float(np.percentile(np.abs(finite_values), 98)))
        elif finite_values.size:
            curve_scales.append(float(np.max(np.abs(finite_values))))
        plotted_series.append((expression, y_values))

    if axes is None:
        try:
            import matplotlib.pyplot as plt
        except ImportError as exc:
            raise CalculatorError(
                "Plotting requires NumPy and Matplotlib. Install dependencies with: "
                "python -m pip install -r requirements.txt"
            ) from exc
        axes = plt.gca()
        show_plot = True
    else:
        show_plot = False

    axes.clear()
    for expression, y_values in plotted_series:
        axes.plot(x_values, y_values, label=expression)
    axes.relim()
    axes.autoscale_view(scalex=False, scaley=True)
    automatic_y_lower, automatic_y_upper = axes.get_ylim()

    axes.axhline(0, color="black", linewidth=0.7)
    axes.axvline(0, color="black", linewidth=0.7)
    axes.grid(True, alpha=0.3)
    axes.set_xlabel("x")
    axes.set_ylabel("y")
    axes.set_title("Graph")
    axes.set_xlim(lower, upper)
    if len(plotted_series) > 1:
        axes.legend()
    if outlier_limits:
        y_limit = max(
            max(abs(bound) for limits in outlier_limits for bound in limits),
            *curve_scales,
        )
        if y_limit > 0:
            automatic_y_lower, automatic_y_upper = -y_limit, y_limit
    resolved_y_lower = automatic_y_lower if y_lower is None else y_lower
    resolved_y_upper = automatic_y_upper if y_upper is None else y_upper
    if resolved_y_lower >= resolved_y_upper:
        raise CalculatorError("Y plot bounds must have ymin smaller than ymax.")
    for line, (_, y_values) in zip(axes.lines, plotted_series):
        y_values[(y_values < resolved_y_lower) | (y_values > resolved_y_upper)] = np.nan
        line.set_ydata(y_values)
    axes.set_ylim(resolved_y_lower, resolved_y_upper)
    axes.figure.tight_layout()
    if show_plot:
        plt.show()


def _plot(expression: str, lower: float, upper: float) -> None:
    plot_expression(expression, lower, upper)


HELP = """Commands:
  <expression>                 Calculate a value, e.g. 2 * (3 + 4)
  domain <expression in x>     Find the real domain, e.g. domain log(x) / (x - 1)
  graph <expression>           Plot over [-10, 10], e.g. graph sin(x)
  graph f(x), g(x)             Plot multiple expressions together
  graph <expression> [xmin:xmax] [ymin:ymax]
                               Set graph bounds; omit a bound for automatic
                               scaling, e.g. graph 1/x [:] [:2]
  help                         Show this help
  quit                         Exit

Functions: sin, cos, tan, asin, acos, atan, sinh, cosh, tanh, sqrt, exp,
           log (natural log; optional base), log10, log2, abs, floor, ceil, pow
Constants: pi, e, tau
Use ^ or ** for powers. Trigonometric functions use radians.
"""


def _handle_graph(command: str) -> None:
    parts = command.split(maxsplit=1)
    if len(parts) != 2:
        raise CalculatorError("Usage: graph <expression> [xmin:xmax] [ymin:ymax]")
    remainder = parts[1].strip()
    range_suffix = re.search(r"(?:\s+\[[^\[\]]*\]){1,2}\s*$", remainder)
    x_bounds: tuple[float | None, float | None] = (None, None)
    y_bounds: tuple[float | None, float | None] = (None, None)
    if range_suffix:
        expression = remainder[:range_suffix.start()].strip()
        ranges = re.findall(r"\[([^\[\]]*)\]", range_suffix.group())
        parsed_ranges = []
        for range_text in ranges:
            if range_text.count(":") != 1:
                raise CalculatorError("Ranges must use [min:max] syntax.")
            values = []
            for value in range_text.split(":"):
                try:
                    values.append(float(value) if value.strip() else None)
                except ValueError as exc:
                    raise CalculatorError(f"Invalid range bound '{value.strip()}'.") from exc
            parsed_ranges.append((values[0], values[1]))
        x_bounds = parsed_ranges[0]
        if len(parsed_ranges) == 2:
            y_bounds = parsed_ranges[1]
    else:
        expression = remainder
    if not expression:
        raise CalculatorError("Enter at least one expression to plot.")
    plot_expression(
        expression,
        x_bounds[0],
        x_bounds[1],
        y_lower=y_bounds[0],
        y_upper=y_bounds[1],
    )


def main() -> None:
    session = PromptSession(history=FileHistory(Path.home() / ".simplecalc_history"))
    print("SimpleCalc — type 'help' for commands.")
    while True:
        try:
            if sys.stdin.isatty():
                command = session.prompt("calc> ").strip()
            else:
                command = input("calc> ").strip()
        except EOFError:
            print("\nGoodbye.")
            return
        except KeyboardInterrupt:
            print("\nInterrupted.")
            continue
        if not command:
            continue
        if command.lower() in {"quit", "exit"}:
            print("Goodbye.")
            return
        try:
            if command.lower() == "help":
                print(HELP)
            elif command.lower().startswith("domain "):
                print(discover_domain(command.split(maxsplit=1)[1]))
            elif command.lower().startswith("graph"):
                _handle_graph(command)
            else:
                print(evaluate(command))
        except CalculatorError as exc:
            print(f"Error: {exc}")
        except KeyboardInterrupt:
            print("\nInterrupted.")


if __name__ == "__main__":
    main()
