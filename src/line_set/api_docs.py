"""Generate the complete API reference for ``line_set`` from source AST.

The generator reads ``src/line_set/**/*.py`` with the standard-library
``ast`` module and never imports a package module. Generation and checking
therefore cannot execute sibling bindings or touch ``sys.path``.

Output is deterministic: modules sort by import name, and signatures,
exports, constants, and summaries come only from the source. The generated
page covers every Python module in the package, including the
``line_set.figures`` subpackage. ``scripts/build_api_docs.py`` exposes
``--write`` and ``--check`` over this module.
"""

from __future__ import annotations

import ast
import re
from pathlib import Path

#: Repository root when this module runs from a checkout.
PROJECT_ROOT: Path = Path(__file__).resolve().parents[2]

#: Package source tree relative to the project root.
PACKAGE_SOURCE: Path = Path("src") / "line_set"

#: Generated API reference relative to the project root.
API_INDEX: Path = Path("docs") / "api" / "index.md"

#: Dunder methods worth listing as part of a class's public surface.
_PUBLIC_DUNDERS: frozenset[str] = frozenset(
    {"__init__", "__call__", "__len__", "__iter__", "__getitem__", "__contains__"}
)

_FunctionNode = ast.FunctionDef | ast.AsyncFunctionDef
_DocumentedNode = ast.Module | ast.ClassDef | _FunctionNode


def _package_dir(root: Path) -> Path:
    package = root / PACKAGE_SOURCE
    if not package.is_dir():
        raise FileNotFoundError(f"package source not found: {package}")
    return package


def _module_name(path: Path, package: Path) -> str:
    parts = list(path.relative_to(package.parent).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def _module_sources(root: Path) -> tuple[tuple[str, Path], ...]:
    package = _package_dir(root)
    found = [
        (_module_name(path, package), path)
        for path in package.rglob("*.py")
        if "__pycache__" not in path.parts
    ]
    return tuple(sorted(found))


def _summary(node: _DocumentedNode) -> str:
    docstring = ast.get_docstring(node, clean=True)
    if not docstring:
        return ""
    paragraph = re.split(r"\n\s*\n", docstring.strip(), maxsplit=1)[0]
    return " ".join(paragraph.split())


def _cell(text: str) -> str:
    return text.replace("|", "\\|")


def _segment(source: str, node: ast.AST | None) -> str:
    """Source text for one node, whitespace-collapsed across line wraps."""
    if node is None:
        return ""
    segment = ast.get_source_segment(source, node)
    return " ".join(segment.split()) if segment else ast.unparse(node)


def _decorators(node: ast.ClassDef | _FunctionNode, source: str) -> tuple[str, ...]:
    return tuple(f"@{_segment(source, item)}" for item in node.decorator_list)


def _argument_text(node: ast.arg, source: str, default: ast.expr | None) -> str:
    rendered = node.arg
    if node.annotation is not None:
        rendered += f": {_segment(source, node.annotation)}"
    if default is not None:
        rendered += f" = {_segment(source, default)}"
    return rendered


def _arguments_text(arguments: ast.arguments, source: str) -> str:
    positional = [*arguments.posonlyargs, *arguments.args]
    defaults = [None] * (len(positional) - len(arguments.defaults)) + list(
        arguments.defaults
    )
    rendered = [
        _argument_text(argument, source, default)
        for argument, default in zip(positional, defaults, strict=True)
    ]
    if arguments.posonlyargs:
        rendered.insert(len(arguments.posonlyargs), "/")
    if arguments.vararg is not None:
        rendered.append(f"*{_argument_text(arguments.vararg, source, None)}")
    elif arguments.kwonlyargs:
        rendered.append("*")
    rendered.extend(
        _argument_text(argument, source, default)
        for argument, default in zip(
            arguments.kwonlyargs, arguments.kw_defaults, strict=True
        )
    )
    if arguments.kwarg is not None:
        rendered.append(f"**{_argument_text(arguments.kwarg, source, None)}")
    return ", ".join(rendered)


def _function_signature(node: _FunctionNode, source: str) -> str:
    prefix = "async def " if isinstance(node, ast.AsyncFunctionDef) else "def "
    arguments = _arguments_text(node.args, source)
    returns = "" if node.returns is None else f" -> {_segment(source, node.returns)}"
    return f"{prefix}{node.name}({arguments}){returns}"


def _class_signature(node: ast.ClassDef, source: str) -> str:
    bases = [_segment(source, base) for base in node.bases]
    bases.extend(_segment(source, keyword) for keyword in node.keywords)
    heritage = f"({', '.join(bases)})" if bases else ""
    return f"class {node.name}{heritage}"


def _decorated(signature: str, node: ast.ClassDef | _FunctionNode, source: str) -> str:
    decorators = " ".join(f"`{item}`" for item in _decorators(node, source))
    return f"{decorators} `{signature}`" if decorators else f"`{signature}`"


def _symbol_line(
    node: ast.ClassDef | _FunctionNode,
    signature: str,
    source: str,
    *,
    indent: str = "",
) -> str:
    summary = _summary(node)
    suffix = f" — {summary}" if summary else ""
    return f"{indent}- {_decorated(signature, node, source)}{suffix}"


def _public_methods(node: ast.ClassDef) -> list[_FunctionNode]:
    methods: list[_FunctionNode] = []
    for item in node.body:
        if not isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if item.name.startswith("_"):
            if item.name not in _PUBLIC_DUNDERS:
                continue
        elif item.name.startswith("__") and item.name.endswith("__"):
            # Dunder helpers not in the explicit public set stay internal.
            continue
        methods.append(item)
    return methods


def _public_class(node: ast.ClassDef) -> bool:
    return not node.name.startswith("_")


def _public_function(node: _FunctionNode) -> bool:
    return not node.name.startswith("_")


def _export_names(tree: ast.Module) -> tuple[str, ...]:
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        if not any(
            isinstance(target, ast.Name) and target.id == "__all__"
            for target in node.targets
        ):
            continue
        try:
            value = ast.literal_eval(node.value)
        except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
            return ()
        if isinstance(value, (list, tuple)) and all(
            isinstance(item, str) for item in value
        ):
            return tuple(value)
        return ()
    return ()


def _constant_value(source: str, node: ast.AST | None) -> str:
    rendered = _segment(source, node)
    return rendered if rendered and len(rendered) <= 72 else ""


def _public_constant(name: str) -> bool:
    if name == "__all__":
        return False
    if name == "__version__":
        return True
    return not name.startswith("_")


def _constant_line(
    name: str,
    annotation: ast.AST | None,
    value: ast.AST | None,
    source: str,
) -> str:
    rendered = _constant_value(source, value)
    if rendered:
        return f"- `{name} = {rendered}`"
    if annotation is not None:
        return f"- `{name}: {_segment(source, annotation)}`"
    return f"- `{name}`"


def _constants(tree: ast.Module, source: str) -> list[str]:
    lines: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and _public_constant(target.id):
                    lines.append(_constant_line(target.id, None, node.value, source))
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            if _public_constant(node.target.id):
                lines.append(
                    _constant_line(node.target.id, node.annotation, node.value, source)
                )
    return lines


def _module_section(module: str, path: Path, root: Path) -> str:
    source = path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(path))
    display = path.relative_to(root).as_posix()
    lines = [f"## `{module}`", "", f"`{display}`", ""]
    summary = _summary(tree)
    if summary:
        lines.extend([summary, ""])
    exports = _export_names(tree)
    if exports:
        lines.extend(
            [
                "Exports: " + ", ".join(f"`{name}`" for name in exports),
                "",
            ]
        )
    classes = [
        node
        for node in tree.body
        if isinstance(node, ast.ClassDef) and _public_class(node)
    ]
    functions = [
        node
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and _public_function(node)
    ]
    constants = _constants(tree, source)
    if classes:
        lines.append("**Classes**")
        lines.append("")
        for node in classes:
            lines.append(_symbol_line(node, _class_signature(node, source), source))
            for method in _public_methods(node):
                lines.append(
                    _symbol_line(
                        method,
                        _function_signature(method, source),
                        source,
                        indent="    ",
                    )
                )
        lines.append("")
    if functions:
        lines.append("**Functions**")
        lines.append("")
        lines.extend(
            _symbol_line(node, _function_signature(node, source), source)
            for node in functions
        )
        lines.append("")
    if constants:
        lines.append("**Constants**")
        lines.append("")
        lines.extend(constants)
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def render_api_index(root: Path = PROJECT_ROOT) -> str:
    """Render the complete API reference for the package under ``root``."""
    sources = _module_sources(root)
    figures = sum(1 for module, _ in sources if module.startswith("line_set.figures"))
    rows = []
    for module, path in sources:
        summary = _summary(ast.parse(path.read_text(encoding="utf-8")))
        rows.append(
            f"| `{module}` | `{path.relative_to(root).as_posix()}` | {_cell(summary)} |"
        )
    sections = [_module_section(module, path, root) for module, path in sources]
    header = (
        "# API index — line_set\n\n"
        "Generated by `scripts/build_api_docs.py --write` from the package source\n"
        "with the standard-library AST. Do not edit by hand; verify with\n"
        "`uv run --no-sync python scripts/build_api_docs.py --check`.\n\n"
        f"The package lives at `src/line_set/`. This reference covers all "
        f"{len(sources)} Python modules under that package, including "
        f"{figures} modules under `line_set.figures`. Module summaries, exports,\n"
        "constants, public classes, public functions, signatures, and summaries\n"
        "are read from source. See [the API guide](README.md) for the interface\n"
        "overview and `tests/test_api_docs.py` for freshness checks.\n\n"
        "## Modules\n\n"
        "| Module | Path | Summary |\n"
        "| --- | --- | --- |\n" + "\n".join(rows) + "\n\n"
    )
    return header + "\n".join(sections)


def write_api_index(root: Path = PROJECT_ROOT) -> Path:
    """Write the generated API reference under ``root`` and return its path."""
    path = root / API_INDEX
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_api_index(root), encoding="utf-8", newline="\n")
    return path


def check_api_index(root: Path = PROJECT_ROOT) -> bool:
    """Whether the committed API reference matches generator output exactly."""
    path = root / API_INDEX
    if not path.is_file():
        return False
    return path.read_bytes() == render_api_index(root).encode("utf-8")


__all__ = [
    "API_INDEX",
    "PACKAGE_SOURCE",
    "PROJECT_ROOT",
    "check_api_index",
    "render_api_index",
    "write_api_index",
]
