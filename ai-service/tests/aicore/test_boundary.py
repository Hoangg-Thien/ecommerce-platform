import ast
from pathlib import Path

AICORE = Path(__file__).resolve().parents[2] / "aicore"
FORBIDDEN = {"app", "fastapi"}


def imported_roots(path: Path) -> set[str]:
    roots = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            roots |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            roots.add(node.module.split(".")[0])
    return roots


def test_aicore_does_not_import_app_or_fastapi():
    violations = [f"{p.relative_to(AICORE.parent)}: {sorted(imported_roots(p) & FORBIDDEN)}"
                  for p in AICORE.rglob("*.py") if imported_roots(p) & FORBIDDEN]
    assert violations == []
