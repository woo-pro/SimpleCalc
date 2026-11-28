import math
import unittest

from calculator import CalculatorError, discover_domain, evaluate, plot_expression


class CalculatorTests(unittest.TestCase):
    def test_arithmetic_and_math_functions(self):
        self.assertEqual(evaluate("2**3 + 10 % 4"), 10)
        self.assertEqual(evaluate("2^3"), 8)
        self.assertEqual(evaluate("3^2^2"), 81)
        self.assertAlmostEqual(evaluate("sin(pi / 2)"), 1)
        self.assertAlmostEqual(evaluate("log(8, 2)"), 3)
        self.assertEqual(evaluate("pow(2, 5)"), 32)

    def test_rejects_python_execution(self):
        with self.assertRaises(CalculatorError):
            evaluate("__import__('os').system('echo unsafe')")

    def test_invalid_math_reports_calculator_error(self):
        with self.assertRaises(CalculatorError):
            evaluate("sqrt(-1)")

    def test_discovers_real_domains(self):
        self.assertEqual(discover_domain("sqrt(x)"), "Interval(0, oo)")
        self.assertEqual(discover_domain("log(x)"), "Interval.open(0, oo)")
        self.assertEqual(discover_domain("1 / (x - 2)"), "Union(Interval.open(-oo, 2), Interval.open(2, oo))")
        self.assertEqual(discover_domain("x^2"), "Reals")

    def test_plot_limits_ignore_asymptote_outliers_and_break_curve(self):
        from matplotlib.figure import Figure

        axes = Figure().add_subplot(111)
        plot_expression("1/x", -10, 10, axes)

        lower, upper = axes.get_ylim()
        self.assertGreater(lower, -10)
        self.assertLess(upper, 10)
        self.assertTrue(any(math.isnan(value) for value in axes.lines[0].get_ydata()))

    def test_plot_keeps_full_range_for_smooth_function(self):
        from matplotlib.figure import Figure

        axes = Figure().add_subplot(111)
        plot_expression("x^2", -10, 10, axes)

        self.assertGreater(axes.get_ylim()[1], 100)

    def test_plot_supports_multiple_expressions(self):
        from matplotlib.figure import Figure

        axes = Figure().add_subplot(111)
        plot_expression("sin(x), cos(x), x^2", -2, 2, axes)

        self.assertEqual(len(axes.lines), 5)
        self.assertEqual([line.get_label() for line in axes.lines[:3]], ["sin(x)", "cos(x)", "x^2"])
        self.assertIsNotNone(axes.get_legend())

    def test_multi_plot_scales_asymptote_without_flattening_other_curves(self):
        from matplotlib.figure import Figure

        axes = Figure().add_subplot(111)
        plot_expression("1/x, sin(x)", -10, 10, axes)

        lower, upper = axes.get_ylim()
        self.assertGreater(lower, -2)
        self.assertLess(upper, 2)
        self.assertTrue(any(math.isnan(value) for value in axes.lines[0].get_ydata()))

    def test_multi_plot_scales_multiple_shifted_asymptotes_around_zero(self):
        from matplotlib.figure import Figure

        axes = Figure().add_subplot(111)
        plot_expression("1/x, 1/(x-2)^2", -10, 10, axes)

        lower, upper = axes.get_ylim()
        self.assertAlmostEqual(lower, -upper)
        self.assertLess(upper, 2)
        for line in axes.lines[:2]:
            self.assertTrue(any(math.isnan(value) for value in line.get_ydata()))

    def test_multi_plot_curves_extend_to_shared_y_boundaries(self):
        import numpy as np
        from matplotlib.figure import Figure

        axes = Figure().add_subplot(111)
        plot_expression("1/x, 1/(x-2)^2", -10, 10, axes)

        lower, upper = axes.get_ylim()
        reciprocal = axes.lines[0].get_ydata()
        shifted_square = axes.lines[1].get_ydata()
        self.assertAlmostEqual(float(np.nanmin(reciprocal)), lower, delta=0.1)
        self.assertAlmostEqual(float(np.nanmax(shifted_square)), upper, delta=0.1)

    def test_plot_manual_bounds_override_auto_bounds_independently(self):
        from matplotlib.figure import Figure

        axes = Figure().add_subplot(111)
        plot_expression("sin(x)", None, 2, axes, y_upper=0.5)

        self.assertEqual(axes.get_xlim(), (-10, 2))
        self.assertLess(axes.get_ylim()[0], -1)
        self.assertEqual(axes.get_ylim()[1], 0.5)

    def test_cli_graph_range_syntax_supports_empty_bounds(self):
        from unittest.mock import patch
        from calculator import _handle_graph

        with patch("calculator.plot_expression") as plot:
            _handle_graph("graph sin(x), cos(x) [:] [:2]")

        plot.assert_called_once_with(
            "sin(x), cos(x)", None, None, y_lower=None, y_upper=2.0
        )

    def test_plot_rejects_empty_expression_in_list(self):
        from matplotlib.figure import Figure

        axes = Figure().add_subplot(111)
        with self.assertRaises(CalculatorError):
            plot_expression("sin(x), , cos(x)", -2, 2, axes)


if __name__ == "__main__":
    unittest.main()
