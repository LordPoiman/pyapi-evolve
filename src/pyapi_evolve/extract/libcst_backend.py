"""libcst-based API extractor (primary backend)."""

from __future__ import annotations

import ast

import libcst as cst
from libcst.helpers import get_full_name_for_node
from libcst.metadata import MetadataWrapper, PositionProvider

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

_SENTINEL = cst.MaybeSentinel.DEFAULT


def _literal_str(code: str) -> str | None:
    try:
        value = ast.literal_eval(code.strip())
    except Exception:
        return None
    return value if isinstance(value, str) else None


class _LibCSTExtractor:
    def __init__(self, wrapper: MetadataWrapper, is_package_init: bool = False) -> None:
        self.mod: cst.Module = wrapper.module
        self.positions = wrapper.resolve(PositionProvider)
        self.is_package_init = is_package_init
        self.all_exports: list[str] | None = None
        self.imported: dict[str, int] = {}
        self.imported_relative: dict[str, int] = {}

    # -- utilities -----------------------------------------------------------
    def code(self, node: cst.CSTNode) -> str:
        return self.mod.code_for_node(node)

    def line(self, node: cst.CSTNode) -> int | None:
        pos = self.positions.get(node)
        return pos.start.line if pos else None

    # -- parameters ----------------------------------------------------------
    def _has_default(self, default: object) -> bool:
        return (
            default is not None
            and default is not _SENTINEL
            and not isinstance(default, cst.MaybeSentinel)
        )

    def _param(self, p: cst.Param, kind: str) -> Param:
        has_default = self._has_default(p.default)
        default_repr = (
            normalize_default(self.code(p.default)) if has_default else None
        )
        annotation = None
        if p.annotation is not None:
            annotation = normalize_annotation(self.code(p.annotation.annotation))
        name = p.name.value
        if kind == "kwarg":
            name = "**" + name if name else name
        elif kind == "vararg":
            name = "*" + name
        return Param(
            name=name,
            kind=kind,
            has_default=has_default,
            default_repr=default_repr,
            annotation=annotation,
        )

    def params(self, params: cst.Parameters, drop_first: bool = False) -> list[Param]:
        out: list[Param] = []
        for p in params.posonly_params:
            out.append(self._param(p, "posonly"))
        for p in params.params:
            out.append(self._param(p, "pos_or_kw"))
        star = params.star_arg
        if isinstance(star, cst.Param) and star.name.value:
            out.append(self._param(star, "vararg"))
        for p in params.kwonly_params:
            out.append(self._param(p, "kwonly"))
        if params.star_kwarg is not None:
            out.append(self._param(params.star_kwarg, "kwarg"))
        if drop_first and out and out[0].kind in ("posonly", "pos_or_kw", "vararg"):
            out = out[1:]
        return out

    # -- deprecation ---------------------------------------------------------
    def _call_event(self, node: cst.Call) -> tuple[bool, str | None] | None:
        name = get_full_name_for_node(node.func)
        if name is None:
            name = self.code(node.func).strip()
        if last_dotted(name) != "warn":
            return None
        category_texts: list[str] = []
        message: str | None = None
        for idx, arg in enumerate(node.args):
            code = self.code(arg.value)
            kw = self.code(arg.keyword).strip() if arg.keyword is not None else None
            if kw == "category":
                category_texts.append(code)
            elif kw == "message":
                if message is None:
                    message = _literal_str(code)
            elif kw is None and idx == 0:
                if message is None:
                    message = _literal_str(code)
            elif kw is None and idx == 1:
                category_texts.append(code)
        is_dep = any(
            ("DeprecationWarning" in text) or ("PendingDeprecationWarning" in text)
            for text in category_texts
        )
        return (is_dep, message) if is_dep else None

    def _scan_warns(self, body_node: cst.CSTNode, class_scope: bool = False):
        events: list[tuple[bool, str | None]] = []

        def rec(node: cst.CSTNode) -> None:
            if class_scope and isinstance(node, cst.FunctionDef):
                if node.name.value == "__init__":
                    for ch in node.body.children:
                        rec(ch)
                return
            if isinstance(node, cst.ClassDef):
                return
            if isinstance(node, cst.Call):
                ev = self._call_event(node)
                if ev is not None:
                    events.append(ev)
            for ch in node.children:
                rec(ch)

        for child in body_node.children:
            rec(child)
        return events

    # -- functions -----------------------------------------------------------
    def function_def(
        self,
        node: cst.FunctionDef,
        parent: str | None,
        in_class: bool,
    ) -> RawDef:
        name = node.name.value
        qualname = f"{parent}.{name}" if parent else name
        decorators = [decorator_name(self.code(d.decorator)) for d in node.decorators]
        is_static = any(last_dotted(d) == "staticmethod" for d in decorators)
        drop_first = in_class and not is_static
        params = self.params(node.params, drop_first=drop_first)
        returns = (
            normalize_annotation(self.code(node.returns.annotation))
            if node.returns is not None
            else None
        )
        docstring = node.get_docstring()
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
            returns=returns,
            is_async=node.asynchronous is not None,
            decorators=decorators,
            doc=doc,
            lineno=self.line(node),
            deprecated=deprecated,
            deprecation_message=dep_message,
        )

    # -- classes -------------------------------------------------------------
    def class_def(self, node: cst.ClassDef) -> list[RawDef]:
        name = node.name.value
        decorators = [decorator_name(self.code(d.decorator)) for d in node.decorators]
        bases = [
            normalize_annotation(self.code(b.value))
            for b in node.bases
            if b.keyword is None
            and getattr(b, "star", "") == ""
            and normalize_annotation(self.code(b.value)) != "object"
        ]
        bases = [b for b in bases if b]
        docstring = node.get_docstring()
        doc = clean_doc(docstring)
        warnings_found = self._scan_warns(node.body, class_scope=True)
        deprecated, dep_message = detect_deprecation(
            decorators, docstring, [m for _, m in warnings_found]
        )

        init_params: list[Param] = []
        has_own_init = False
        member_funcs: list[RawDef] = []
        for stmt in node.body.body:
            if isinstance(stmt, cst.FunctionDef):
                if stmt.name.value == "__init__":
                    has_own_init = True
                    init_params = self.params(stmt.params, drop_first=True)
                    continue
                member_funcs.append(self.function_def(stmt, parent=name, in_class=True))

        resolved_members = resolve_function_defs(member_funcs)
        members: list[RawDef] = []
        for m in resolved_members:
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
            lineno=self.line(node),
            deprecated=deprecated,
            deprecation_message=dep_message,
            has_own_init=has_own_init,
        )
        return [class_raw] + members

    # -- top-level -----------------------------------------------------------
    def _handle_all(self, targets, value_node) -> None:
        for t in targets:
            if isinstance(t, cst.Name) and t.value == "__all__":
                try:
                    val = ast.literal_eval(self.code(value_node))
                except Exception:
                    return
                if isinstance(val, (list, tuple)) and all(isinstance(x, str) for x in val):
                    seen: list[str] = []
                    for x in val:
                        if x not in seen:
                            seen.append(x)
                    self.all_exports = seen
                return

    def _record_import(
        self, bound: str, lineno: int | None, relative: bool
    ) -> None:
        if not bound or lineno is None:
            return
        if bound not in self.imported:
            self.imported[bound] = lineno
        if relative and bound not in self.imported_relative:
            self.imported_relative[bound] = lineno

    def extract(self) -> ModuleParseResult:
        module_name = ""
        others: list[RawDef] = []
        top_funcs: list[RawDef] = []
        defined_top: set[str] = set()

        for stmt in self.mod.body:
            if isinstance(stmt, cst.FunctionDef):
                top_funcs.append(self.function_def(stmt, parent=None, in_class=False))
                defined_top.add(stmt.name.value)
            elif isinstance(stmt, cst.ClassDef):
                defs = self.class_def(stmt)
                others.extend(defs)
                defined_top.add(stmt.name.value)
            elif isinstance(stmt, cst.SimpleStatementLine):
                for small in stmt.body:
                    if isinstance(small, cst.Assign):
                        self._handle_all([t.target for t in small.targets], small.value)
                        for t in small.targets:
                            if isinstance(t.target, cst.Name):
                                nm = t.target.value
                                if nm == "__all__":
                                    continue
                                defined_top.add(nm)
                                others.append(
                                    RawDef(
                                        kind="attribute",
                                        qualname=nm,
                                        name=nm,
                                        lineno=self.line(small),
                                    )
                                )
                    elif isinstance(small, cst.AnnAssign):
                        if isinstance(small.target, cst.Name):
                            nm = small.target.value
                            if nm == "__all__":
                                continue
                            defined_top.add(nm)
                            others.append(
                                RawDef(
                                    kind="attribute",
                                    qualname=nm,
                                    name=nm,
                                    lineno=self.line(small),
                                )
                            )
                    elif isinstance(small, cst.ImportFrom):
                        relative = len(small.relative) > 0
                        for alias in small.names:
                            if isinstance(alias.name, cst.Name):
                                orig = alias.name.value
                            else:
                                orig = self.code(alias.name).strip().split(".")[0]
                            if alias.asname is not None:
                                bound = alias.asname.name.value
                            else:
                                bound = orig
                            self._record_import(bound, self.line(small), relative)
                    elif isinstance(small, cst.Import):
                        for alias in small.names:
                            if alias.asname is not None:
                                bound = alias.asname.name.value
                            else:
                                bound = self.code(alias.name).strip().split(".")[0]
                            self._record_import(bound, self.line(small), False)
            # Other compound statements (if/try/with) are intentionally skipped.

        resolved_funcs = resolve_function_defs(top_funcs)
        reexports: list[RawDef] = []
        if self.all_exports is not None:
            # Every name in __all__ is part of the module's public surface,
            # even when it is provided lazily (e.g. via module __getattr__ or
            # an import hidden behind ``if TYPE_CHECKING``).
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
            # A package __init__ without __all__ conventionally re-exports the
            # names it imports relatively (e.g. ``from .core import Command``).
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
        return ModuleParseResult(module=module_name, definitions=defs, all_exports=self.all_exports)


def parse_module(source: str, is_package_init: bool = False) -> ModuleParseResult:
    wrapper = MetadataWrapper(cst.parse_module(source))
    return _LibCSTExtractor(wrapper, is_package_init=is_package_init).extract()
