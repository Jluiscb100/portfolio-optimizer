import ast
from pathlib import Path

import optimizer

SRC = Path(optimizer.__file__).parent


def test_package_imports():
    assert optimizer.__version__


def test_core_never_imports_streamlit():
    for path in SRC.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom):
                modules = [node.module or ""]
            else:
                continue
            assert all(m.split(".")[0] != "streamlit" for m in modules), path
