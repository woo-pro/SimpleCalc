#!/usr/bin/env python3
"""Tkinter graphical interface for SimpleCalc."""

import tkinter as tk
from tkinter import ttk

from calculator import CalculatorError, discover_domain, evaluate, plot_expression


class CalculatorGUI:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        root.title("SimpleCalc")
        root.geometry("800x600")
        root.minsize(520, 400)

        main = ttk.Frame(root, padding=12)
        main.pack(fill=tk.BOTH, expand=True)

        ttk.Label(main, text="Expression (separate plot functions with commas)").grid(row=0, column=0, sticky="w")
        self.expression = tk.StringVar()
        self.entry = ttk.Entry(main, textvariable=self.expression)
        self.entry.grid(row=1, column=0, columnspan=5, sticky="ew", pady=(4, 8))
        self.entry.bind("<Return>", lambda _event: self.calculate())

        self.lower = tk.StringVar()
        self.upper = tk.StringVar()
        self.y_lower = tk.StringVar()
        self.y_upper = tk.StringVar()
        ttk.Button(main, text="Calculate", command=self.calculate).grid(row=2, column=0, sticky="ew")
        ttk.Button(main, text="Find domain", command=self.show_domain).grid(row=2, column=1, sticky="ew", padx=4)
        ttk.Button(main, text="Plot", command=self.plot).grid(row=2, column=2, sticky="ew")
        ttk.Label(main, text="xmin").grid(row=2, column=3, padx=(12, 3))
        ttk.Entry(main, textvariable=self.lower, width=8).grid(row=2, column=4, sticky="ew")
        ttk.Label(main, text="ymin").grid(row=2, column=5, padx=(12, 3))
        ttk.Entry(main, textvariable=self.y_lower, width=8).grid(row=2, column=6, sticky="ew")
        ttk.Label(main, text="xmax").grid(row=3, column=3, padx=(12, 3), pady=(4, 0))
        ttk.Entry(main, textvariable=self.upper, width=8).grid(row=3, column=4, sticky="ew", pady=(4, 0))
        ttk.Label(main, text="ymax").grid(row=3, column=5, padx=(12, 3), pady=(4, 0))
        ttk.Entry(main, textvariable=self.y_upper, width=8).grid(row=3, column=6, sticky="ew", pady=(4, 0))

        self.result = tk.StringVar(value="Enter an expression or function of x.")
        ttk.Label(main, textvariable=self.result, wraplength=760).grid(
            row=4, column=0, columnspan=7, sticky="w", pady=(8, 4)
        )

        try:
            from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
            from matplotlib.figure import Figure
        except ImportError as exc:
            raise RuntimeError(
                "The GUI plot requires Matplotlib. Install dependencies with: "
                "python -m pip install -r requirements.txt"
            ) from exc

        self.figure = Figure(figsize=(6, 3.5), dpi=100)
        self.axes = self.figure.add_subplot(111)
        self.axes.set_xlim(-10, 10)
        self.axes.set_ylim(-1, 1)
        self.axes.set_xlabel("x")
        self.axes.set_ylabel("y")
        self.axes.set_title("Function plot")
        self.axes.grid(True, alpha=0.3)
        self.axes.text(
            0.5,
            0.5,
            "Enter a function above and click Plot",
            ha="center",
            va="center",
            transform=self.axes.transAxes,
            color="gray",
        )
        self.canvas = FigureCanvasTkAgg(self.figure, master=main)
        self.canvas.get_tk_widget().grid(row=5, column=0, columnspan=7, sticky="nsew", pady=(8, 0))
        self.canvas.draw()

        for column in range(7):
            main.columnconfigure(column, weight=1 if column < 3 else 0)
        main.rowconfigure(5, weight=1)
        self.entry.focus_set()

    def calculate(self) -> None:
        try:
            result = evaluate(self.expression.get())
        except CalculatorError as exc:
            self.result.set(f"Error: {exc}")
        except KeyboardInterrupt:
            self.result.set("Interrupted.")
        else:
            self.result.set(str(result))

    def show_domain(self) -> None:
        try:
            domain = discover_domain(self.expression.get())
        except CalculatorError as exc:
            self.result.set(f"Error: {exc}")
        except KeyboardInterrupt:
            self.result.set("Interrupted.")
        else:
            self.result.set(f"Domain: {domain}")

    def plot(self) -> None:
        try:
            lower = float(self.lower.get()) if self.lower.get().strip() else None
            upper = float(self.upper.get()) if self.upper.get().strip() else None
            y_lower = float(self.y_lower.get()) if self.y_lower.get().strip() else None
            y_upper = float(self.y_upper.get()) if self.y_upper.get().strip() else None
            plot_expression(
                self.expression.get(), lower, upper, self.axes,
                y_lower=y_lower, y_upper=y_upper,
            )
        except CalculatorError as exc:
            self.result.set(f"Error: {exc}")
        except ValueError:
            self.result.set("Error: Plot bounds must be numbers.")
        except KeyboardInterrupt:
            self.result.set("Interrupted.")
        else:
            self.canvas.draw_idle()
            self.result.set(f"Plotted {len(self.expression.get().split(','))} graph(s)")


def main() -> None:
    root = tk.Tk()
    app = CalculatorGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
