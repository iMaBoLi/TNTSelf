"""Static inventory of the project (AST based, no imports of project code).

Usage:  python tools/inventory.py [--json out.json]
Used to prove that no file, plugin, command or DB table disappears.
"""
import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PKG = ROOT / "TNTSelf"


def _calls(tree, names):
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            f = node.func
            name = f.attr if isinstance(f, ast.Attribute) else getattr(f, "id", None)
            if name in names:
                yield name, node


def _kw(node, key):
    for k in node.keywords:
        if k.arg == key and isinstance(k.value, ast.Constant):
            return k.value.value
    return None


def collect():
    data = {"files": [], "plugins": {}, "commands": {}, "callbacks": {},
            "bot_commands": {}, "functions": {}, "db_tables": []}
    for path in sorted(p for p in ROOT.rglob("*") if p.is_file()
                       and ".git" not in p.parts and "__pycache__" not in p.parts
                       and "tests" not in p.parts and "tools" not in p.parts
                       and "docs" not in p.parts and p.suffix != ".zip"):
        data["files"].append(str(path.relative_to(ROOT)))
    for path in sorted(PKG.rglob("*.py")):
        rel = str(path.relative_to(ROOT))
        src = path.read_text(encoding="utf-8")
        try:
            tree = ast.parse(src)
        except SyntaxError as exc:
            data.setdefault("syntax_errors", []).append(f"{rel}: {exc}")
            continue
        data["functions"][rel] = sorted(
            n.name for n in ast.walk(tree)
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)))
        if "/plugins/" in rel or "/bot/" in rel:
            data["plugins"][rel] = {"has_info": "__INFO__" in src}
        for name, node in _calls(tree, {"Command", "Callback", "BotCommand", "Inline"}):
            key = {"Command": "commands", "Callback": "callbacks",
                   "BotCommand": "bot_commands", "Inline": "callbacks"}[name]
            pat = _kw(node, "command") or _kw(node, "data") or _kw(node, "pattern") \
                or (node.args[0].value if node.args and isinstance(node.args[0], ast.Constant) else None)
            data[key].setdefault(rel, []).append(pat)
    for m in re.finditer(r"CREATE TABLE IF NOT EXISTS\s+(\w+)",
                         (PKG / "functions/database.py").read_text(encoding="utf-8")):
        data["db_tables"].append(m.group(1))
    return data


def summary(d):
    return {
        "files": len(d["files"]),
        "python_modules": len(d["functions"]),
        "plugin_modules(plugins+bot)": len(d["plugins"]),
        "command_decorators": sum(len(v) for v in d["commands"].values()),
        "callback_decorators": sum(len(v) for v in d["callbacks"].values()),
        "bot_command_decorators": sum(len(v) for v in d["bot_commands"].values()),
        "functions_and_classes": sum(len(v) for v in d["functions"].values()),
        "db_tables": d["db_tables"],
    }


if __name__ == "__main__":
    d = collect()
    if "--json" in sys.argv:
        Path(sys.argv[sys.argv.index("--json") + 1]).write_text(
            json.dumps(d, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print(json.dumps(summary(d), indent=1, ensure_ascii=False))
