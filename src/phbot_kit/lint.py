"""Static checks for phBot plugin files.

Two things decide whether phBot can use a plugin at all, and both are visible
without running anything:

* the module-level names (``pName``, ``pVersion`` and, in practice,
  ``pAuthor``/``pUrl``) that phBot and every plugin list read, and
* the shape of each hook: its name, how many arguments it takes, and - for the
  two packet hooks - that every path returns True or False.

Usage::

    python -m phbot_kit.lint Plugins/my_plugin.py
    python -m phbot_kit.lint Plugins/ --json
"""

from __future__ import annotations

import argparse
import ast
import difflib
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence

from .hooks import HOOKS, PACKET_HOOKS

VERSION_RE = re.compile(r"^\d+\.\d+(?:\.\d+)?$")
URL_RE = re.compile(r"^https?://[^\s]+$")

RULE_DOCS: Dict[str, str] = {
    "PK001": "pName is missing. phBot's plugin lists and every plugin manager read it.",
    "PK002": "pVersion is missing. Use a plain version string such as '1.0.0'.",
    "PK003": "pName and pVersion must be literal strings at module level.",
    "PK004": "pVersion is not in major.minor or major.minor.patch form.",
    "PK005": "pAuthor and pUrl should be literal strings when present.",
    "PK006": "pUrl is not an http(s) URL.",
    "PK010": "Function name looks like a misspelled hook, so phBot will never call it.",
    "PK011": "Hook has the wrong number of parameters.",
    "PK012": "A packet hook can return None. The docs describe True/False only.",
    "PK013": "A packet hook returns a name or call, so the value cannot be checked statically.",
    "PK020": "QtBind.init's first argument must be __name__, not a literal module name.",
    "PK021": "QtBind.init is called more than once at module level.",
}


@dataclass(frozen=True)
class Finding:
    """One lint finding."""

    code: str
    message: str
    line: int
    severity: str = "error"
    hint: str = ""

    def as_dict(self, filename: str) -> Dict[str, object]:
        return {
            "file": filename,
            "line": self.line,
            "code": self.code,
            "severity": self.severity,
            "message": self.message,
            "hint": self.hint,
        }

    def render(self, filename: str) -> str:
        text = "%s:%d: %s %s %s" % (filename, self.line, self.code, self.severity, self.message)
        if self.hint:
            text += "\n    hint: " + self.hint
        return text


def _literal_string(node: Optional[ast.AST]) -> Optional[str]:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    return None


def _module_assignments(tree: ast.Module) -> Dict[str, ast.AST]:
    values: Dict[str, ast.AST] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    values[target.id] = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            values[node.target.id] = node.value
    return values


def _block_always_returns(statements: Sequence[ast.stmt]) -> bool:
    """Best-effort: does this block return or raise on every path?

    The linter only needs to be right about the common shapes (straight-line
    code, if/else, try/except). Anything else is treated as falling through,
    which reports a finding a reader can confirm by eye.
    """
    for statement in statements:
        if isinstance(statement, (ast.Return, ast.Raise)):
            return True
        if isinstance(statement, ast.If):
            if statement.orelse and _block_always_returns(statement.body) and _block_always_returns(statement.orelse):
                return True
        if isinstance(statement, ast.Try):
            body_ok = _block_always_returns(statement.body)
            handlers_ok = all(_block_always_returns(h.body) for h in statement.handlers) if statement.handlers else True
            else_ok = _block_always_returns(statement.orelse) if statement.orelse else True
            if body_ok and handlers_ok and else_ok:
                return True
        if isinstance(statement, ast.While) and isinstance(statement.test, ast.Constant) and statement.test.value is True:
            if not any(isinstance(s, ast.Break) for s in ast.walk(statement)):
                return True
    return False


def _check_names(values: Dict[str, ast.AST], findings: List[Finding]) -> None:
    for field in ("pName", "pVersion"):
        code = "PK001" if field == "pName" else "PK002"
        if field not in values:
            findings.append(Finding(code, "%s is not defined at module level" % field, 1, "error", RULE_DOCS[code]))
            continue
        if _literal_string(values[field]) is None:
            findings.append(
                Finding(
                    "PK003",
                    "%s is not a literal string" % field,
                    getattr(values[field], "lineno", 1),
                    "error",
                    RULE_DOCS["PK003"],
                )
            )
    version = _literal_string(values.get("pVersion")) if "pVersion" in values else None
    if version is not None and not VERSION_RE.match(version):
        findings.append(
            Finding("PK004", "pVersion %r is not major.minor[.patch]" % version, values["pVersion"].lineno, "warning", RULE_DOCS["PK004"])
        )
    for field in ("pAuthor", "pUrl"):
        if field not in values:
            continue
        text = _literal_string(values[field])
        if text is None:
            findings.append(
                Finding("PK005", "%s is not a literal string" % field, getattr(values[field], "lineno", 1), "warning", RULE_DOCS["PK005"])
            )
        elif field == "pUrl" and not URL_RE.match(text):
            findings.append(Finding("PK006", "pUrl %r is not an http(s) URL" % text, values[field].lineno, "warning", RULE_DOCS["PK006"]))


def _check_hook(func: ast.AST, findings: List[Finding]) -> None:
    name = func.name  # type: ignore[attr-defined]
    if name not in HOOKS:
        return
    expected, _kind = HOOKS[name]
    args = func.args  # type: ignore[attr-defined]
    positional = len(args.posonlyargs) + len(args.args)
    defaults = len(args.defaults)
    if positional - defaults > expected or positional < expected:
        findings.append(
            Finding(
                "PK011",
                "%s takes %d positional parameter(s), phBot passes %d" % (name, positional, expected),
                func.lineno,  # type: ignore[attr-defined]
                "error",
                RULE_DOCS["PK011"],
            )
        )
    if name not in PACKET_HOOKS:
        return
    returns = [node for node in ast.walk(func) if isinstance(node, ast.Return)]
    if not returns:
        findings.append(
            Finding("PK012", "%s never returns, so phBot receives None" % name, func.lineno, "error", RULE_DOCS["PK012"])  # type: ignore[attr-defined]
        )
        return
    for node in returns:
        if node.value is None:
            findings.append(Finding("PK012", "%s has a bare return" % name, node.lineno, "error", RULE_DOCS["PK012"]))
            continue
        value = node.value
        if isinstance(value, ast.Constant) and isinstance(value.value, bool):
            continue
        if isinstance(value, ast.UnaryOp) and isinstance(value.operand, ast.Constant):
            continue
        findings.append(
            Finding("PK013", "%s returns a non-literal value" % name, node.lineno, "info", RULE_DOCS["PK013"])
        )
    body = func.body  # type: ignore[attr-defined]
    if body and not _block_always_returns(body) and not isinstance(body[-1], ast.Return):
        findings.append(
            Finding(
                "PK012",
                "%s can fall off the end and return None" % name,
                body[-1].lineno,
                "error",
                RULE_DOCS["PK012"],
            )
        )


def _check_unknown_hooks(tree: ast.Module, findings: List[Finding]) -> None:
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        name = node.name
        if name in HOOKS:
            continue
        match = difflib.get_close_matches(name, list(HOOKS), n=1, cutoff=0.85)
        if match:
            findings.append(
                Finding("PK010", "%r is close to the hook %r" % (name, match[0]), node.lineno, "error", RULE_DOCS["PK010"])
            )


def _module_level_calls(tree: ast.Module) -> List[ast.Call]:
    """Calls that run when phBot imports the file, including in assignments."""
    calls: List[ast.Call] = []
    for node in tree.body:
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            calls.append(node.value)
        elif isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            calls.append(node.value)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.value, ast.Call):
            calls.append(node.value)
    return calls


def _check_qtbind(tree: ast.Module, findings: List[Finding]) -> None:
    inits = []
    for call in _module_level_calls(tree):
        func = call.func
        if isinstance(func, ast.Attribute) and func.attr == "init":
            inits.append(call)
    if len(inits) > 1:
        findings.append(Finding("PK021", "QtBind.init is called %d times at module level" % len(inits), inits[1].lineno, "warning", RULE_DOCS["PK021"]))
    for call in inits:
        if not call.args:
            findings.append(Finding("PK020", "QtBind.init has no module argument", call.lineno, "error", RULE_DOCS["PK020"]))
            continue
        first = call.args[0]
        if not (isinstance(first, ast.Name) and first.id == "__name__"):
            findings.append(Finding("PK020", "QtBind.init's first argument is not __name__", first.lineno, "error", RULE_DOCS["PK020"]))


def lint_source(source: str, filename: str = "<plugin>") -> List[Finding]:
    """Lint plugin source text."""
    try:
        tree = ast.parse(source, filename=filename)
    except SyntaxError as exc:
        return [Finding("PK000", "could not parse: %s" % exc.msg, exc.lineno or 1, "error", "Fix the syntax error first.")]
    findings: List[Finding] = []
    _check_names(_module_assignments(tree), findings)
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            _check_hook(node, findings)
    _check_unknown_hooks(tree, findings)
    _check_qtbind(tree, findings)
    findings.sort(key=lambda f: (f.line, f.code))
    return findings


def lint_path(path: Any) -> List[Finding]:
    """Lint one file."""
    from .loader import read_plugin_source

    return lint_source(read_plugin_source(path), filename=str(path))


def lint_paths(paths: Iterable[Any]) -> Dict[str, List[Finding]]:
    """Lint files and directories (every ``*.py`` under a directory)."""
    result: Dict[str, List[Finding]] = {}
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            for child in sorted(path.rglob("*.py")):
                result[str(child)] = lint_path(child)
        else:
            result[str(path)] = lint_path(path)
    return result


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Command line entry point."""
    parser = argparse.ArgumentParser(prog="phbot-plugin-lint", description="Check phBot plugin files.")
    parser.add_argument("paths", nargs="+", help="plugin files or directories")
    parser.add_argument("--json", action="store_true", dest="as_json", help="machine-readable output")
    parser.add_argument("--select", action="append", default=[], metavar="CODE", help="only these rule codes")
    parser.add_argument("--ignore", action="append", default=[], metavar="CODE", help="skip these rule codes")
    parser.add_argument("--info", action="store_true", help="include informational findings")
    parser.add_argument("--strict", action="store_true", help="treat warnings as failures")
    parser.add_argument("--quiet", action="store_true", help="print nothing when clean")
    args = parser.parse_args(argv)

    report = lint_paths(args.paths)
    total_errors = 0
    total_warnings = 0
    payload = []
    lines = []
    for filename, findings in report.items():
        for finding in findings:
            if args.select and finding.code not in args.select:
                continue
            if finding.code in args.ignore:
                continue
            if finding.severity == "info" and not args.info:
                continue
            if finding.severity == "error":
                total_errors += 1
            elif finding.severity == "warning":
                total_warnings += 1
            payload.append(finding.as_dict(filename))
            lines.append(finding.render(filename))
    if args.as_json:
        print(json.dumps({"findings": payload, "errors": total_errors, "warnings": total_warnings}, indent=2))
    elif lines:
        print("\n".join(lines))
    failed = total_errors > 0 or (args.strict and total_warnings > 0)
    if not args.as_json and not args.quiet:
        print(
            "\n%d file(s) checked: %d error(s), %d warning(s)%s"
            % (len(report), total_errors, total_warnings, "" if failed else " - clean")
        )
    return 1 if failed else 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
