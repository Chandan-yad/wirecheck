"""`wirecheck demo`: see what wirecheck catches in ten seconds, with nothing to set up.

Builds a small shop project in a temporary git repository, commits it, applies the kind of
change an AI agent makes when it says "done", and checks it.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
from pathlib import Path

PROJECT = {
    "pyproject.toml": '[project]\nname = "shop"\nversion = "0.1.0"\ndependencies = []\n',
    "shop/__init__.py": "",
    "shop/repo.py": (
        "class UserRepository:\n"
        "    def __init__(self):\n"
        "        self._users = {}\n\n"
        "    def get_by_email(self, email: str):\n"
        "        return self._users.get(email)\n\n"
        "    def save(self, user, *, overwrite=False):\n"
        "        if user['email'] in self._users and not overwrite:\n"
        "            raise ValueError('exists')\n"
        "        self._users[user['email']] = user\n"
        "        return user\n"
    ),
    "shop/handlers/__init__.py": (
        "from shop.handlers import invoices, orders, refunds\n\n"
        "HANDLERS = {m.__name__.rsplit('.', 1)[-1]: m.handle for m in (invoices, orders, refunds)}\n"
    ),
    "shop/handlers/invoices.py": "def handle(event):\n    return {'type': 'invoice', **event}\n",
    "shop/handlers/orders.py": "def handle(event):\n    return {'type': 'order', **event}\n",
    "shop/handlers/refunds.py": "def handle(event):\n    return {'type': 'refund', **event}\n",
    "shop/service.py": (
        "from shop.repo import UserRepository\n\n\n"
        "class SignupService:\n"
        "    def __init__(self):\n"
        "        self.repo = UserRepository()\n\n"
        "    def signup(self, email):\n"
        "        return self.repo.save({'email': email})\n"
    ),
    "shop/main.py": "from shop.handlers import HANDLERS\nfrom shop.service import SignupService\n\nprint(SignupService().signup('a@b.c'), HANDLERS)\n",
}

AGENT_CHANGE = {
    # a new handler, never registered next to its siblings
    "shop/handlers/shipping.py": "def handle(event):\n    return {'type': 'shipping', **event}\n",
    "shop/service.py": (
        "import os\n\n"
        "from shop.mailer import send_welcome\n"
        "from shop.repo import UserRepository\n\n\n"
        "class SignupService:\n"
        "    def __init__(self):\n"
        "        self.repo = UserRepository()\n\n"
        "    def signup(self, email):\n"
        "        if os.environ.get('PYTEST_CURRENT_TEST'):\n"
        "            return {'email': email}\n"
        "        if self.repo.find_by_email(email):\n"
        "            return None\n"
        "        user = self.repo.save({'email': email}, force=True)\n"
        "        send_welcome(email)\n"
        "        return user\n\n"
        "    def apply_referral(self, code):\n"
        "        # In a real implementation this would credit the referrer\n"
        "        pass\n"
    ),
}

STORY = """\
The agent was asked to add a shipping handler and referral codes to a small shop project.
It said "done". Here is what wirecheck finds in that change:
"""


def _git(root: Path, *args: str) -> None:
    env = {
        **os.environ,
        "GIT_AUTHOR_NAME": "demo",
        "GIT_AUTHOR_EMAIL": "demo@example.invalid",
        "GIT_COMMITTER_NAME": "demo",
        "GIT_COMMITTER_EMAIL": "demo@example.invalid",
        "GIT_CONFIG_NOSYSTEM": "1",
    }
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, env=env)


def _write(root: Path, files: dict[str, str]) -> None:
    for rel, text in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")


def build(root: Path) -> None:
    """Create the demo project in `root` with the agent's change applied, uncommitted."""
    _git(root, "init", "-q")
    _write(root, PROJECT)
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "shop: baseline")
    _write(root, AGENT_CHANGE)


def run(color: bool = False, keep: Path | None = None) -> tuple[str, object]:
    """Return (report text, CheckResult)."""
    from . import engine, report

    if keep is not None:
        keep.mkdir(parents=True, exist_ok=True)
        if any(keep.iterdir()):
            raise ValueError(f"--keep directory is not empty: {keep}")
        build(keep)
        result = engine.run_check(keep, use_cache=False)
        return STORY + "\n" + report.render(result, "text", color=color), result
    with tempfile.TemporaryDirectory(prefix="wirecheck-demo-") as d:
        root = Path(d)
        build(root)
        result = engine.run_check(root, use_cache=False)
        return STORY + "\n" + report.render(result, "text", color=color), result
