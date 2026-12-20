"""Static AST verification ensuring MCU-deployable files run on MicroPython."""

import ast
from pathlib import Path
import unittest

PROJECT_ROOT = Path(__file__).resolve().parent.parent

MCU_FILES = (
    "config.py",
    "main.py",
    "look_up/__init__.py",
    "look_up/app.py",
    "look_up/astro/__init__.py",
    "look_up/astro/time_math.py",
    "look_up/astro/coords.py",
    "look_up/astro/sun.py",
    "look_up/astro/moon.py",
    "look_up/astro/planets.py",
    "look_up/astro/sky.py",
    "look_up/ui/__init__.py",
    "look_up/ui/moon_widget.py",
    "look_up/ui/helio_chart.py",
    "look_up/ui/planets_panel.py",
    "look_up/ui/dashboard.py",
)

FORBIDDEN_MCU_IMPORTS = frozenset(
    {
        "abc",
        "argparse",
        "dataclasses",
        "datetime",
        "enum",
        "logging",
        "network",
        "ntptime",
        "pathlib",
        "PIL",
        "requests",
        "RPi",
        "spidev",
        "shared_ui_lib",
        "threading",
        "tkinter",
        "typing",
        "urequests",
        "urllib",
    }
)


class TestMicroPythonCompatibility(unittest.TestCase):
    def test_mcu_files_have_no_forbidden_imports_fstrings_or_complex_annotations(self):
        violations = []
        for rel in MCU_FILES:
            path = PROJECT_ROOT / rel
            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source, filename=rel)

            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.name.startswith("shared_pi_core.net"):
                            violations.append("%s:%d: import %s" % (rel, node.lineno, alias.name))
                        top = alias.name.split(".", 1)[0]
                        if top in FORBIDDEN_MCU_IMPORTS:
                            violations.append("%s:%d: import %s" % (rel, node.lineno, alias.name))
                elif isinstance(node, ast.ImportFrom):
                    if node.module == "__future__":
                        violations.append("%s:%d: from __future__ import" % (rel, node.lineno))
                    elif node.module:
                        if node.module.startswith("shared_pi_core.net"):
                            violations.append("%s:%d: from %s" % (rel, node.lineno, node.module))
                        top = node.module.split(".", 1)[0]
                        if top in FORBIDDEN_MCU_IMPORTS:
                            violations.append("%s:%d: from %s" % (rel, node.lineno, node.module))
                elif isinstance(node, ast.JoinedStr):
                    violations.append("%s:%d: f-string used in MCU file" % (rel, node.lineno))
                elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    anns = [a.annotation for a in node.args.args + node.args.kwonlyargs if a.annotation]
                    if node.returns is not None:
                        anns.append(node.returns)
                    for ann in anns:
                        if isinstance(ann, (ast.Subscript, ast.BinOp)):
                            violations.append("%s:%d: complex annotation on %s" % (rel, node.lineno, node.name))

        self.assertEqual(violations, [], msg="\n".join(violations))

    def test_init_files_have_no_eager_imports(self):
        for rel in ("look_up/__init__.py", "look_up/astro/__init__.py", "look_up/ui/__init__.py"):
            tree = ast.parse((PROJECT_ROOT / rel).read_text(encoding="utf-8"), filename=rel)
            imports = [n for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))]
            self.assertEqual(imports, [], "%s should have no eager imports" % rel)


if __name__ == "__main__":
    unittest.main()
