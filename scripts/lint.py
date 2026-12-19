"""Source quality gate: syntax, indentation, whitespace, imports."""

import ast
from pathlib import Path
import tabnanny
import tokenize
import sys

ROOT = Path(__file__).resolve().parents[1]
errors = []
files = sorted(p for directory in ("src", "tests", "scripts", "experiments", "datasets", "examples")
               for p in (ROOT / directory).rglob("*.py") if "__pycache__" not in p.parts)
for path in files:
    try:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
        compile(tree, str(path), "exec")
        with tokenize.open(path) as f:
            tabnanny.process_tokens(tokenize.generate_tokens(f.readline))
        for i, line in enumerate(source.splitlines(), 1):
            if line.rstrip() != line:
                errors.append(f"{path}:{i}: trailing whitespace")
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and any(n.name == "*" for n in node.names):
                errors.append(f"{path}:{node.lineno}: wildcard import")
        if not source.endswith("\n"):
            errors.append(f"{path}: missing final newline")
    except (SyntaxError, tabnanny.NannyNag, UnicodeError) as exc:
        errors.append(f"{path}: {exc}")
print("\n".join(errors) if errors else f"Source quality checks passed for {len(files)} Python files")
sys.exit(bool(errors))
