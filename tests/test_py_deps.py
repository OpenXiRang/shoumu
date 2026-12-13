"""XR-PY-001: xirang 九包 pyproject.toml 声明与 AST 跨包 import 双向闭锁检查。"""
import ast
import graphlib
import pathlib
import tomllib

PACKAGES_DIR = pathlib.Path(__file__).resolve().parent.parent / "packages"

PKG_LEVELS: dict[str, int] = {
    "xirang-core": 0,
    "xirang-back": 0,
    "xirang-solve": 1,
    "xirang-gen": 1,
    "xirang-area": 2,
    "xirang-out": 2,
    "xirang-ws": 3,
    "xirang-flow": 3,
    "xirang": 4,
}


def _ast_internal_imports(pkg_dir: pathlib.Path) -> set[str]:
    own = pkg_dir.name.replace("-", "_")
    found: set[str] = set()
    for py_file in (pkg_dir / "src").rglob("*.py"):
        tree = ast.parse(py_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top.startswith("xirang") and top != own:
                        found.add(top.replace("_", "-"))
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                top = node.module.split(".")[0]
                if top.startswith("xirang") and top != own:
                    found.add(top.replace("_", "-"))
    return found


def _pyproject_internal_deps(pkg_dir: pathlib.Path) -> set[str]:
    doc = tomllib.loads((pkg_dir / "pyproject.toml").read_text(encoding="utf-8"))
    raw = doc.get("project", {}).get("dependencies", [])
    return {
        dep.split(">=")[0].split("==")[0].split("<")[0].strip()
        for dep in raw
        if dep.strip().startswith("xirang")
    }


def test_xr_py_001_pyproject_matches_ast_and_levels():
    pkg_dirs = {p.name: p for p in sorted(PACKAGES_DIR.iterdir()) if (p / "pyproject.toml").is_file()}
    assert set(pkg_dirs) == set(PKG_LEVELS)

    edges: dict[str, set[str]] = {}
    for name, pdir in pkg_dirs.items():
        declared = _pyproject_internal_deps(pdir)
        actual = _ast_internal_imports(pdir)
        assert declared == actual, f"XR-PY-001 {name}: pyproject={sorted(declared)} != ast={sorted(actual)}"
        for dep in declared:
            assert PKG_LEVELS[dep] < PKG_LEVELS[name], f"level violation: {name} -> {dep}"
        edges[name] = declared

    order = list(graphlib.TopologicalSorter(edges).static_order())
    assert len(order) == 9
