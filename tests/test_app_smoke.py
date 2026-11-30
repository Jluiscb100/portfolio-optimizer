import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

HOME = Path(__file__).parent.parent / "app" / "Home.py"


def test_home_runs_without_installed_package(monkeypatch):
    # Hide the editable install so only the sys.path insert in Home.py can find the package.
    monkeypatch.setattr(
        sys, "path", [p for p in sys.path if not p.replace("\\", "/").endswith("/src")]
    )
    for name in [m for m in sys.modules if m == "optimizer" or m.startswith("optimizer.")]:
        monkeypatch.delitem(sys.modules, name)

    at = AppTest.from_file(str(HOME)).run()

    assert not at.exception
    assert at.title[0].value == "Portfolio Optimizer"
    assert at.caption[0].value.startswith("Package version ")
