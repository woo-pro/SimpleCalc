# SimpleCalc

SimpleCalc is an interactive Python calculator for arithmetic, standard
trigonometric functions, exponentials, logarithms, powers, and plotting
elementary functions. It also uses symbolic analysis to discover real domains
of definition.

## Setup

Python 3.13 with Tk support is recommended for the GUI. On macOS, install the
Homebrew Python and matching Tk interface so the app does not use deprecated
Apple Tk 8.5:

```sh
brew install python@3.13 python-tk@3.13
python3.13 -m venv .venv
./.venv/bin/python -m pip install --upgrade pip
./.venv/bin/python -m pip install --upgrade -r requirements.txt
```

Launch the command-line or graphical calculator from the project directory:

```sh
./.venv/bin/python calculator.py
./.venv/bin/python gui.py
```

Check that your Python has Tk support before creating the environment:

```sh
python3.13 -c 'import tkinter; print(tkinter.TkVersion)'
```

## Commands

- Enter an expression to calculate it: `2 * (3 + 4)`, `sqrt(2)`, `log(8, 2)`,
  `2**10`, or `2^10`.
- Find an expression's real domain: `domain sqrt(x) / (x - 1)`.
- Plot a function over the default range `[-10, 10]`: `graph sin(x)`.
- Plot multiple functions together: `graph sin(x), cos(x), x^2`.
- Set x and y ranges with `[min:max]` pairs: `graph log(x) [-2:8] [-1:3]`.
- Leave a bound empty for automatic scaling: `graph sin(x) [:] [:2]` uses an
  automatic x-range and automatic ymin, with ymax set to `2`.
- Type `help` for the full list of supported functions, or `quit` to exit.

In an interactive terminal, use the Up and Down arrow keys to browse command
history. Commands are saved between runs in `~/.simplecalc_history`.
Press Ctrl-C to cancel the current input or interrupt a running command and
return to the prompt.

Trigonometric functions use radians. Domain discovery reports the real values
of `x` where the expression is continuous and defined. Plotting is interactive
and uses Matplotlib's configured graphical backend. Plot ranges automatically
ignore isolated extreme y-values around asymptotes (such as `1/x`) and break
the curve at clipped points so the main graph remains readable. Separate
multiple functions with commas; each curve is labeled in the plot legend.
In multi-graph mode, asymptote outliers are clipped more aggressively so they
do not make the other curves appear flat. When an asymptote is detected, the
shared y-axis is centered around zero and scaled to the robust range of all
curves, which helps when plotting shifted poles such as `1/x, 1/(x-2)^2`.
In the GUI, leave any xmin, xmax, ymin, or ymax field blank to use its
automatically selected value.

## Standalone application packages

The GUI can be packaged with Python, Matplotlib, SymPy, Tcl/Tk, and the other
runtime libraries bundled into the application. End users do not need Python,
pip, or project dependencies installed.

### Build on Windows

1. Install **64-bit Python 3.13** from [python.org/downloads/windows](https://www.python.org/downloads/windows/).
   In the installer, enable the Python launcher (`py`) and Tcl/Tk support
   (usually selected by default). Git is optional; you can also download and
   extract the repository ZIP from GitHub.
2. Open PowerShell in the extracted project folder. Confirm Python and Tkinter
   are available:

   ```powershell
   py -3.13 --version
   py -3.13 -c "import tkinter; print('Tk', tkinter.TkVersion)"
   ```

3. Create an isolated environment and install all application and packaging
   dependencies:

   ```powershell
   py -3.13 -m venv .venv
   .\.venv\Scripts\python.exe -m pip install --upgrade pip
   .\.venv\Scripts\python.exe -m pip install --upgrade -r requirements-build.txt
   ```

   `requirements-build.txt` includes the application packages from
   `requirements.txt` (NumPy, Matplotlib, prompt_toolkit, and SymPy) plus
   PyInstaller. The virtual environment keeps these packages separate from
   other Python projects.

4. Optionally run the GUI from the environment before packaging:

   ```powershell
   .\.venv\Scripts\python.exe gui.py
   ```

5. Build the standalone Windows app:

   ```powershell
   .\.venv\Scripts\python.exe scripts\build_app.py
   ```

   The distributable is `dist\SimpleCalc-windows-x86_64.exe`. Copy that
   executable to another Windows x64 computer to run it; Python and the
   packages installed above are not required on that computer.

Use the virtual environment's `python.exe` directly as shown, so PowerShell
execution-policy settings do not need to be changed. To rebuild after changing
the app, rerun the build command. If the Python check fails, rerun the Python
installer and ensure Tcl/Tk is included. Build on Windows itself; PyInstaller
does not cross-compile from macOS or Linux.

### Build on macOS

Install the build tools and package for the current OS:

```sh
./.venv/bin/python -m pip install --upgrade -r requirements-build.txt
./.venv/bin/python scripts/build_app.py
```

The script writes the distributable into `dist/`:

- Apple Silicon macOS: `SimpleCalc-macos-arm64.dmg` containing `SimpleCalc.app`.
- Intel macOS: `SimpleCalc-macos-x86_64.dmg` containing `SimpleCalc.app`.
- Windows x64: `SimpleCalc-windows-x86_64.exe`.

Build on the target operating system; PyInstaller does not cross-compile.
The GitHub Actions workflow builds both packages on native macOS and Windows
runners when manually started or when a `v*` tag is pushed. Download the
resulting packages from that workflow run's artifacts.

Packages are currently unsigned. macOS may require opening the app via
right-click > Open, and Windows SmartScreen may show an unrecognized-app
warning. Code signing and notarization require publisher certificates and
are not included.
