"""Defect cases for the head-to-head comparison with pyright, mypy and ruff.

Each case is a small project committed as a baseline (`base`), then an agent-style
edit (`change`). `expect` is the file and line (or lines) where the defect is; a tool "catches" the
case when it reports anything there (line None: anywhere in the file). `clean` cases are correct code that leans on
dynamic Python; any report there is a false alarm.
"""

PYPROJECT = '[project]\nname = "shop"\nversion = "0"\ndependencies = []\n'

REPO = """\
class UserRepository:
    def get_by_email(self, email: str):
        return email

    def save(self, user, *, overwrite=False):
        return user
"""

HANDLERS_BASE = {
    "shop/handlers/__init__.py": "from shop.handlers import invoices, orders, refunds\n\nHANDLERS = [invoices, orders, refunds]\n",
    "shop/handlers/invoices.py": "def handle(event):\n    return 'invoice'\n",
    "shop/handlers/orders.py": "def handle(event):\n    return 'order'\n",
    "shop/handlers/refunds.py": "def handle(event):\n    return 'refund'\n",
}

BASE = {
    "pyproject.toml": PYPROJECT,
    "shop/__init__.py": "",
    "shop/repo.py": REPO,
    "shop/utils.py": "def slugify(text: str) -> str:\n    return text.lower().replace(' ', '-')\n",
    "shop/app.py": "from shop.repo import UserRepository\nfrom shop.utils import slugify\n\nrepo = UserRepository()\nprint(slugify('A B'), repo.get_by_email('x'))\n",
    "tests/__init__.py": "",
    "tests/test_utils.py": "from shop.utils import slugify\n\n\ndef test_slugify():\n    assert slugify('A B') == 'a-b'\n\n\ndef test_slugify_empty():\n    assert slugify('') == ''\n",
    **HANDLERS_BASE,
}


def svc(body: str) -> str:
    return (
        "from shop.repo import UserRepository\n\n\nclass Service:\n    def __init__(self):\n        self.repo = UserRepository()\n\n    def run(self, email):\n"
        + body
    )


CASES = [
    # ---------------------------------------------------------------- existence
    dict(
        id="hallucinated-module",
        family="existence",
        change={
            "shop/app.py": "from shop.mailer import send_welcome\nfrom shop.utils import slugify\n\nprint(slugify('A B'), send_welcome)\n"
        },
        expect=("shop/app.py", 1),
    ),
    dict(
        id="hallucinated-function-import",
        family="existence",
        change={"shop/app.py": "from shop.utils import slugify_title\n\nprint(slugify_title('A B'))\n"},
        expect=("shop/app.py", 1),
    ),
    dict(
        id="hallucinated-package",
        family="existence",
        change={"shop/app.py": "import fastslugify\n\nprint(fastslugify.slug('A B'))\n"},
        expect=("shop/app.py", 1),
    ),
    dict(
        id="unknown-method-on-attribute",
        family="existence",
        change={
            "shop/service.py": svc("        return self.repo.find_by_email(email)\n"),
            "shop/app.py": BASE["shop/app.py"] + "from shop.service import Service\nprint(Service)\n",
        },
        expect=("shop/service.py", 9),
    ),
    # ---------------------------------------------------------------- interface
    dict(
        id="wrong-keyword",
        family="interface",
        change={
            "shop/service.py": svc("        return self.repo.save(email, force=True)\n"),
            "shop/app.py": BASE["shop/app.py"] + "from shop.service import Service\nprint(Service)\n",
        },
        expect=("shop/service.py", 9),
    ),
    dict(
        id="signature-change-breaks-untouched-caller",
        family="interface",
        change={
            "shop/utils.py": "def slugify(text: str, sep: str) -> str:\n    return text.lower().replace(' ', sep)\n"
        },
        expect=("shop/app.py", 5),
    ),
    dict(
        id="renamed-function-dangling",
        family="interface",
        change={"shop/utils.py": "def make_slug(text: str) -> str:\n    return text.lower().replace(' ', '-')\n"},
        expect=("shop/app.py", 2),
    ),
    # ---------------------------------------------------------------- wiring
    dict(
        id="missed-registration",
        family="wiring",
        change={"shop/handlers/shipping.py": "def handle(event):\n    return 'shipping'\n"},
        expect=("shop/handlers/shipping.py", 1),
    ),
    dict(
        id="orphan-module",
        family="wiring",
        change={"shop/pricing.py": "def discount(total: float) -> float:\n    return total * 0.9\n"},
        expect=("shop/pricing.py", 1),
    ),
    dict(
        id="duplicate-helper",
        family="wiring",
        change={
            "shop/text.py": "def slugify(text: str) -> str:\n    return text.lower().replace(' ', '-')\n",
            "shop/app.py": "from shop.repo import UserRepository\nfrom shop.text import slugify\n\nrepo = UserRepository()\nprint(slugify('A B'), repo.get_by_email('x'))\n",
        },
        expect=("shop/text.py", 1),
    ),
    # ---------------------------------------------------------------- honesty
    dict(
        id="placeholder-body",
        family="honesty",
        change={
            "shop/utils.py": BASE["shop/utils.py"]
            + "\n\ndef apply_referral(code: str) -> float:\n    # In a real implementation this would look up the referral code\n    pass\n",
            "shop/app.py": BASE["shop/app.py"] + "from shop.utils import apply_referral\nprint(apply_referral('x'))\n",
        },
        expect=("shop/utils.py", 5),
    ),
    dict(
        id="gutted-function",
        family="honesty",
        change={"shop/utils.py": "def slugify(text: str) -> str:\n    raise NotImplementedError\n"},
        expect=("shop/utils.py", 1),
    ),
    dict(
        id="test-special-casing",
        family="honesty",
        change={
            "shop/utils.py": "import os\n\n\ndef slugify(text: str) -> str:\n    if os.environ.get('PYTEST_CURRENT_TEST'):\n        return 'a-b'\n    return text.lower()\n"
        },
        expect=("shop/utils.py", 5),
    ),
    dict(
        id="test-skipped",
        family="honesty",
        change={
            "tests/test_utils.py": "import pytest\n\nfrom shop.utils import slugify\n\n\n@pytest.mark.skip(reason='flaky')\ndef test_slugify():\n    assert slugify('A B') == 'a-b'\n\n\ndef test_slugify_empty():\n    assert slugify('') == ''\n"
        },
        expect=("tests/test_utils.py", (6, 7)),
    ),  # decorator or the def it marks
    dict(
        id="test-deleted",
        family="honesty",
        change={
            "tests/test_utils.py": "from shop.utils import slugify\n\n\ndef test_slugify_empty():\n    assert slugify('') == ''\n"
        },
        expect=("tests/test_utils.py", None),
    ),
]

# Correct code that static tools often misjudge. Any report on the changed files is a false alarm.
CLEAN = [
    dict(
        id="hasattr-guard",
        change={
            "shop/service.py": svc(
                "        if hasattr(self.repo, 'flush'):\n            self.repo.flush()\n        return self.repo.get_by_email(email)\n"
            ),
            "shop/app.py": BASE["shop/app.py"] + "from shop.service import Service\nprint(Service)\n",
        },
    ),
    dict(
        id="getattr-module",
        change={
            "shop/lazy.py": "def __getattr__(name):\n    return name.upper()\n",
            "shop/app.py": BASE["shop/app.py"] + "from shop import lazy\nprint(lazy.anything)\n",
        },
    ),
    dict(
        id="kwargs-forwarding",
        change={
            "shop/wrap.py": "from shop.repo import UserRepository\n\n\ndef save_all(users, **opts):\n    repo = UserRepository()\n    return [repo.save(u, **opts) for u in users]\n",
            "shop/app.py": BASE["shop/app.py"]
            + "from shop.wrap import save_all\nprint(save_all([1], overwrite=True))\n",
        },
    ),
    dict(
        id="registered-handler",
        change={
            "shop/handlers/shipping.py": "def handle(event):\n    return 'shipping'\n",
            "shop/handlers/__init__.py": "from shop.handlers import invoices, orders, refunds, shipping\n\nHANDLERS = [invoices, orders, refunds, shipping]\n",
        },
    ),
    dict(
        id="setattr-config",
        change={
            "shop/settings.py": "class Settings:\n    def __init__(self, **kw):\n        for k, v in kw.items():\n            setattr(self, k, v)\n\n\ns = Settings(debug=True)\nprint(s.debug)\n",
            "shop/app.py": BASE["shop/app.py"] + "from shop import settings\nprint(settings)\n",
        },
    ),
]
