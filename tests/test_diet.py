"""Dependency-diet guard: core src/ must use only the standard library."""

import ast
import os
import sys

ROOT = os.path.join(os.path.dirname(__file__), "..")
SRC = os.path.join(ROOT, "src", "swapgate")

BANNED_TOP_LEVELS = ("litellm",)
ALLOWED_TOP_LEVELS = set(sys.stdlib_module_names) | {"swapgate", "__future__"}


def _absolute_imports(path: str) -> list[tuple[int, str]]:
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read(), filename=path)
    found: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.append((node.lineno, alias.name.split(".")[0]))
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                found.append((node.lineno, node.module.split(".")[0]))
    return found


def test_no_extra_imports_in_src():
    violations = []
    for dirpath, _, filenames in os.walk(SRC):
        for filename in sorted(filenames):
            if not filename.endswith(".py"):
                continue
            path = os.path.join(dirpath, filename)
            rel = os.path.relpath(path, ROOT)
            for lineno, root in _absolute_imports(path):
                if root in BANNED_TOP_LEVELS or root not in ALLOWED_TOP_LEVELS:
                    violations.append(f"{rel}:{lineno}: {root}")
    assert not violations, f"non-stdlib or banned imports in src/: {violations}"
