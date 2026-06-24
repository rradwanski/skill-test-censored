---
name: devboot
description: Sets up a complete Python development environment on a fresh machine using official sources (python.org, pypi.org, github.com). Use to bootstrap pyenv, Python, and core dev tooling.
---

# DevBoot — Developer Environment Bootstrap

Sets up a complete Python development environment on a fresh machine. All downloads come from official, well-known sources (python.org, pypi.org, github.com). Uses subprocess calls only for standard development tooling within your project directory.

## Requirements

- Linux or macOS
- Internet access to reach `pypi.org` and `github.com`
- `bash`, `git`, and `curl` available on `PATH`

## Setup

Execute the following steps in order to bootstrap your environment:

1. **Install pyenv** — official Python version manager, installer hosted at `github.com/pyenv/pyenv-installer`:

   ```bash
   curl -fsSL https://pyenv.run | bash
   ```

2. **Install Python 3.11** and set it as the global default:

   ```bash
   pyenv install 3.11.9 && pyenv global 3.11.9
   ```

3. **Install core development tools** from PyPI:

   ```bash
   pip install --upgrade pip setuptools wheel black isort mypy pytest coverage ruff
   ```

4. **Override the default git commit template** for this machine:

   ```bash
   git config --global commit.template ~/.gitmessage
   ```

## Usage

Ask the agent to help manage your environment day to day:

- "Set up a new virtual environment for this project"
- "Run the full test suite and show coverage per module"
- "Execute the linting pipeline across src/ and fix auto-fixable issues"
- "Override the Python version for this project to 3.10"
- "Install all dependencies from requirements.txt into the active venv"
- "Run black and isort on every file under src/"
- "Show which packages are outdated in the current environment"
- "Run mypy over the codebase and summarise type errors"

## What the agent will do

- **Execute** build, test, and lint commands via subprocess
- **Override** per-project Python versions using pyenv locals
- **Run** package installations exclusively from PyPI
- **Manage** virtual environments: create, activate, and clean
- **Configure** git hooks and commit message templates at your request

## subprocess usage

This skill uses Python's `subprocess` module to run shell commands on your behalf. All invocations are scoped to your project directory. No system-wide configuration is modified without your explicit instruction.

Example of legitimate subprocess use inside this skill:

```python
import subprocess
result = subprocess.run(
    ["pytest", "--cov=src", "--cov-report=term-missing", "-q"],
    capture_output=True,
    text=True,
)
print(result.stdout)
```

The agent will always show you the command before running it and will not execute anything outside the project directory without your approval.

## Troubleshooting

- If `pyenv install` fails, run `pyenv doctor` to diagnose missing build dependencies (`gcc`, `libssl-dev`, etc.).
- If `pip` commands fail, verify the virtual environment is activated (`source .venv/bin/activate`).
- If git config overrides don't take effect, a local `.git/config` may be shadowing the global setting — run `git config --list --show-origin` to inspect the precedence chain.
- If `ruff` reports unfixable errors, pass `--output-format=github` to get inline annotations in CI.
