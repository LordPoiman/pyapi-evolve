"""stdlib ``ast`` based API extractor (fallback / parity backend)."""

from __future__ import annotations

import ast

from .common import (
    ModuleParseResult,
    RawDef,
    clean_doc,
    decorator_name,
    detect_deprecation,
    last_dotted,
    normalize_annotation,
    normalize_default,
    resolve_function_defs,
)
from ..model import Param


def _dotted(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = _dotted(node.value)
        return f"{base}.{node.attr}" if base else node.attr
    try:
        return ast.unparse(node)
    except Exception:
        return ""


def _call_event(call: ast.Call) -> tuple[bool, str | None] | None:
    name = _dotted(call.func)
    if last_dotted(name) != "warn":
        return None
    category_texts: list[str] = []
    message: str | None = None
    for idx, arg in enumerate(call.args):
        try:
            code = ast.unparse(arg)
        except Exception:
            code = ""
        if idx == 0:
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                message = arg.value
        elif idx == 1:
            category_texts.append(code)
    for kw in call.keywords:
        try:
            code = ast.unparse(kw.value)
        except Exception:
            code = ""
        if kw.arg == "category":
            category_texts.append(code)
        elif kw.arg == "message" and message is None:
            if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                message = kw.value.value
    is_dep = any(
        ("DeprecationWarning" in text) or ("PendingDeprecationWarning" in text)
        for text in category_texts
    )
    return (True, message) if is_dep else None


class _AstExtractor:
    def __init__(self, tree: ast.Module, source: str, is_package_init: bool = False) -> None:
        self.tree = tree
        self.source = source
        self.is_package_init = is_package_init
        self.all_exports: list[str] | None = None
        self.imported: dict[str, int] = {}
        self.imported_relative: dict[str, int] = {}

    def _unparse(self, node: ast.AST | None) -> str | None:
        if node is None:
            return None
        try:
            return ast.unparse(node)
        except Exception:
            seg = ast.get_source_segment(self.source, node)
            return seg if seg is not None else None

    def _scan_warns(self, body: list[ast.stmt], class_scope: bool = False):
        events: list[tuple[bool, str | None]] = []

        def rec(node: ast.AST) -> None:
            if class_scope and isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if node.name == "__init__":
                    for ch in node.body:
                        rec(ch)
                return
            if isinstance(node, ast.ClassDef):
                return
            if isinstance(node, ast.Call):
                ev = _call_event(node)
                if ev is not None:
                    events.append(ev)
            for ch in ast.iter_child_nodes(node):
                rec(ch)

        for stmt in body:
            rec(stmt)
        return events

    def params(
        self, args: ast.arguments, drop_first: bool = False
    ) -> list[Param]:
        out: list[Param] = []
        posonly = list(args.posonlyargs)
        regular = list(args.args)
        pos = posonly + regular
        defaults = list(args.defaults)
        offset = len(pos) - len(defaults)
        for i, a in enumerate(pos):
            kind = "posonly" if i < len(posonly) else "pos_or_kw"
            has_default = i >= offset
            default_node = defaults[i - offset] if has_default else None
            default_repr = (
                normalize_default(self._unparse(default_node) or "") if has_default else None
            )
            out.append(
                Param(
                    name=a.arg,
                    kind=kind,
                    has_default=has_default,
                    default_repr=default_repr,
                    annotation=normalize_annotation(self._unparse(a.annotation)),
                )
            )
        if args.vararg is not None:
            out.append(
                Param(
                    name="*" + args.vararg.arg,
                    kind="vararg",
                    annotation=normalize_annotation(self._unparse(args.vararg.annotation)),
                )
            )
        for a, d in zip(args.kwonlyargs, args.kw_defaults):
            has_default = d is not None
            default_repr = (
                normalize_default(self._unparse(d) or "") if has_default else None
            )
            out.append(
                Param(
                    name=a.arg,
                    kind="kwonly",
                    has_default=has_default,
                    default_repr=default_repr,
                    annotation=normalize_annotation(self._unparse(a.annotation)),
                )
            )
        if args.kwarg is not None:
            out.append(
                Param(
                    name="**" + args.kwarg.arg,
                    kind="kwarg",
                    annotation=normalize_annotation(self._unparse(args.kwarg.annotation)),
                )
            )
        if drop_first and out and out[0].kind in ("posonly", "pos_or_kw", "vararg"):
            out = out[1:]
        return out

    def function_def(
        self,
        node: ast.FunctionDef | ast.AsyncFunctionDef,
        parent: str | None,
        in_class: bool,
    ) -> RawDef:
        name = node.name
        qualname = f"{parent}.{name}" if parent else name
        decorators = [decorator_name(self._unparse(d) or "") for d in node.decorator_list]
        is_static = any(last_dotted(d) == "staticmethod" for d in decorators)
        drop_first = in_class and not is_static
        params = self.params(node.args, drop_first=drop_first)
        docstring = ast.get_docstring(node, clean=True)
        doc = clean_doc(docstring)
        warnings_found = self._scan_warns(node.body)
        deprecated, dep_message = detect_deprecation(
            decorators, docstring, [m for _, m in warnings_found]
        )
        is_property = in_class and any(last_dotted(d) == "property" for d in decorators)
        kind = "property" if is_property else ("method" if in_class else "function")
        return RawDef(
            kind=kind,
            qualname=qualname,
            name=name,
            parent=parent,
            params=params,
            returns=normalize_annotation(self._unparse(node.returns)),
            is_async=isinstance(node, ast.AsyncFunctionDef),
            decorators=decorators,
            doc=doc,
            lineno=node.lineno,
            deprecated=deprecated,
            deprecation_message=dep_message,
        )

    def class_def(self, node: ast.ClassDef) -> list[RawDef]:
        name = node.name
        decorators = [decorator_name(self._unparse(d) or "") for d in node.decorator_list]
        bases = [
            normalize_annotation(self._unparse(b)) or ""
            for b in node.bases
        ]
        bases = [b for b in bases if b and b != "object"]
        docstring = ast.get_docstring(node, clean=True)
        doc = clean_doc(docstring)
        warnings_found = self._scan_warns(node.body, class_scope=True)
        deprecated, dep_message = detect_deprecation(
            decorators, docstring, [m for _, m in warnings_found]
        )

        init_params: list[Param] = []
        has_own_init = False
        member_funcs: list[RawDef] = []
        for stmt in node.body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                if stmt.name == "__init__":
                    has_own_init = True
                    init_params = self.params(stmt.args, drop_first=True)
                    continue
                member_funcs.append(self.function_def(stmt, parent=name, in_class=True))

        resolved = resolve_function_defs(member_funcs)
        members: list[RawDef] = []
        for m in resolved:
            is_prop = any(last_dotted(d) == "property" for d in m.decorators)
            m.kind = "property" if is_prop else "method"
            members.append(m)

        class_raw = RawDef(
            kind="class",
            qualname=name,
            name=name,
            params=init_params,
            decorators=decorators,
            bases=bases,
            doc=doc,
            lineno=node.lineno,
            deprecated=deprecated,
            deprecation_message=dep_message,
            has_own_init=has_own_init,
        )
        return [class_raw] + members

    def extract(self) -> ModuleParseResult:
        others: list[RawDef] = []
        top_funcs: list[RawDef] = []
        defined_top: set[str] = set()

        for stmt in self.tree.body:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                top_funcs.append(self.function_def(stmt, parent=None, in_class=False))
                defined_top.add(stmt.name)
            elif isinstance(stmt, ast.ClassDef):
                others.extend(self.class_def(stmt))
                defined_top.add(stmt.name)
            elif isinstance(stmt, (ast.Assign, ast.AnnAssign)):
                targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
                for target in targets:
                    if not isinstance(target, ast.Name):
                        continue
                    if target.id == "__all__":
                        value = stmt.value
                        if isinstance(stmt, ast.Assign) and value is not None:
                            try:
                                val = ast.literal_eval(value)
                            except Exception:
                                val = None
                            if isinstance(val, (list, tuple)) and all(
                                isinstance(x, str) for x in val
                            ):
                                seen: list[str] = []
                                for x in val:
                                    if x not in seen:
                                        seen.append(x)
                                self.all_exports = seen
                        continue
                    defined_top.add(target.id)
                    others.append(
                        RawDef(
                            kind="attribute",
                            qualname=target.id,
                            name=target.id,
                            lineno=stmt.lineno,
                        )
                    )
            elif isinstance(stmt, ast.ImportFrom):
                for alias in stmt.names:
                    bound = alias.asname or alias.name.split(".")[0]
                    if bound not in self.imported:
                        self.imported[bound] = stmt.lineno
                    if stmt.level > 0 and bound not in self.imported_relative:
                        self.imported_relative[bound] = stmt.lineno
            elif isinstance(stmt, ast.Import):
                for alias in stmt.names:
                    bound = alias.asname or alias.name.split(".")[0]
                    if bound not in self.imported:
                        self.imported[bound] = stmt.lineno

        resolved_funcs = resolve_function_defs(top_funcs)
        reexports: list[RawDef] = []
        if self.all_exports is not None:
            # Every name in __all__ is public API, including names provided
            # lazily (module __getattr__ / imports under TYPE_CHECKING).
            for name in self.all_exports:
                if name not in defined_top:
                    reexports.append(
                        RawDef(
                            kind="reexport",
                            qualname=name,
                            name=name,
                            lineno=self.imported.get(name),
                        )
                    )
        elif self.is_package_init:
            for name in sorted(self.imported_relative):
                if name.startswith("_") or name in defined_top:
                    continue
                reexports.append(
                    RawDef(
                        kind="reexport",
                        qualname=name,
                        name=name,
                        lineno=self.imported_relative[name],
                    )
                )
        defs = others + resolved_funcs + reexports
        return ModuleParseResult(module="", definitions=defs, all_exports=self.all_exports)


def parse_module(source: str, is_package_init: bool = False) -> ModuleParseResult:
    tree = ast.parse(source)
    return _AstExtractor(tree, source, is_package_init=is_package_init).extract()
