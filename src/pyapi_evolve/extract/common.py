"""Shared helpers for extractors (backend-agnostic)."""

from __future__ import annotations

import ast
import copy
import inspect
from dataclasses import dataclass, field
from typing import Iterable

from ..config import Config
from ..model import Param, Symbol

_EMPTY = object()


def clean_doc(doc: str | None, limit: int = 160) -> str | None:
    """Return the first non-empty line of a docstring (cleaned, truncated)."""
    if not doc:
        return None
    text = inspect.cleandoc(doc).strip()
    if not text:
        return None
    first = next((line.strip() for line in text.splitlines() if line.strip()), "")
    if not first:
        return None
    return first[:limit]


def normalize_annotation(text: str | None) -> str | None:
    if text is None:
        return None
    s = " ".join(text.split())
    if not s:
        return None
    try:
        return ast.unparse(ast.parse(s, mode="eval").body)
    except Exception:
        return s


def normalize_default(text: str) -> str:
    """Canonical textual form of a default value expression."""
    raw = text.strip()
    try:
        value = ast.literal_eval(raw)
    except Exception:
        return " ".join(raw.split())
    try:
        return repr(value)
    except Exception:
        return raw


def decorator_name(code: str) -> str:
    """Normalize a decorator expression to its dotted name (without call args)."""
    s = code.strip()
    if s.startswith("@"):
        s = s[1:].strip()
    idx = s.find("(")
    if idx != -1:
        s = s[:idx].strip()
    return " ".join(s.split())


def last_dotted(name: str) -> str:
    return name.rsplit(".", 1)[-1]


def detect_deprecation(
    decorators: Iterable[str],
    docstring: str | None,
    warn_messages: Iterable[str | None] = (),
) -> tuple[bool, str | None]:
    """Whether a symbol is marked deprecated, and the best message we saw."""
    dep = False
    message: str | None = None
    for d in decorators:
        if "deprecated" in last_dotted(d).lower():
            dep = True
    if docstring and "deprecated" in docstring.lower():
        dep = True
    for msg in warn_messages:
        dep = True
        if message is None and msg:
            message = msg
    return dep, message


@dataclass
class RawDef:
    """Backend-independent intermediate representation of one definition."""

    kind: str  # function | class | method | property | attribute | reexport
    qualname: str
    name: str
    parent: str | None = None
    params: list[Param] = field(default_factory=list)
    returns: str | None = None
    is_async: bool = False
    decorators: list[str] = field(default_factory=list)
    bases: list[str] = field(default_factory=list)
    doc: str | None = None
    lineno: int | None = None
    deprecated: bool = False
    deprecation_message: str | None = None
    has_own_init: bool = False
    inherited: bool = False


@dataclass
class ModuleParseResult:
    module: str
    definitions: list[RawDef]
    all_exports: list[str] | None = None


def _simple_base(expr: str) -> str:
    """Reduce a base-class expression like ``Base[T]`` to its simple name."""
    name = expr.split("[", 1)[0].strip()
    return name.rsplit(".", 1)[-1].strip()


def apply_inheritance(modules: dict[str, list[RawDef]]) -> None:
    """Resolve class inheritance and materialize inherited members in place.

    Backends only record members that are *textually defined* in each class.
    Many libraries rely on inherited ``__init__`` signatures and methods
    (including via private base classes and bases imported from sibling
    modules), so inherited members are copied onto subclasses here.

    Resolution scope: bases defined in the same module, plus classes with the
    same simple name inside the same top-level package when the match is
    unambiguous.  External bases (other distributions, aliased imports) remain
    unresolved.  Inherited members are flagged ``inherited=True`` so the diff
    engine can report each change once at the class that defines it.
    """
    classes: dict[tuple[str, str], RawDef] = {}
    simple_index: dict[str, list[tuple[str, str]]] = {}
    for module, defs in modules.items():
        for d in defs:
            if d.kind == "class" and d.parent is None:
                key = (module, d.qualname)
                classes[key] = d
                simple_index.setdefault(d.qualname, []).append(key)

    direct_members: dict[tuple[str, str], dict[str, RawDef]] = {}
    for module, defs in modules.items():
        for d in defs:
            if d.parent is not None:
                direct_members.setdefault((module, d.parent), {})[d.name] = d

    def resolve_base(base_expr: str, module: str) -> tuple[str, str] | None:
        expr = base_expr.split("[", 1)[0].strip()
        simple = _simple_base(expr)
        if "." in expr:
            mod_part, cls_part = expr.rsplit(".", 1)
            if (mod_part, cls_part) in classes:
                return (mod_part, cls_part)
            pkg = module.split(".", 1)[0]
            if (f"{pkg}.{mod_part}", cls_part) in classes:
                return (f"{pkg}.{mod_part}", cls_part)
        if (module, simple) in classes:
            return (module, simple)
        pkg = module.split(".", 1)[0]
        cands = [
            k for k in simple_index.get(simple, []) if k[0].split(".", 1)[0] == pkg
        ]
        if len(cands) == 1:
            return cands[0]
        public_cands = [
            k
            for k in cands
            if all(not part.startswith("_") for part in k[0].split("."))
        ]
        if len(public_cands) == 1:
            return public_cands[0]
        return None

    resolved_members: dict[tuple[str, str], dict[str, RawDef]] = {}
    resolved_ancestors: dict[tuple[str, str], list[str]] = {}
    in_progress: set[tuple[str, str]] = set()

    def resolve(key: tuple[str, str]) -> None:
        module, qname = key
        cls = classes.get(key)
        if cls is None or key in resolved_members or key in in_progress:
            return
        in_progress.add(key)
        own = dict(direct_members.get(key, {}))
        effective: dict[str, RawDef] = dict(own)
        ancestors: list[str] = []
        for base_expr in list(cls.bases):
            bkey = resolve_base(base_expr, module)
            if bkey is None or bkey == key or bkey in in_progress:
                continue
            resolve(bkey)
            if bkey not in resolved_members:
                continue
            base_cls = classes[bkey]
            if not cls.has_own_init and not cls.params and base_cls.params:
                cls.params = [copy.deepcopy(p) for p in base_cls.params]
            for mname, member in resolved_members[bkey].items():
                if mname in effective:
                    continue
                inherited = copy.deepcopy(member)
                inherited.parent = qname
                inherited.qualname = f"{qname}.{mname}"
                inherited.has_own_init = False
                inherited.inherited = True
                effective[mname] = inherited
            if bkey[0] == module:
                if bkey[1] not in ancestors:
                    ancestors.append(bkey[1])
                for anc in resolved_ancestors.get(bkey, []):
                    if anc not in ancestors:
                        ancestors.append(anc)
        # Expand bases with same-module ancestors so that replacing a base by
        # a subclass of it is not reported as a removed base class.
        present = {_simple_base(b) for b in cls.bases}
        for anc in ancestors:
            if anc not in present:
                cls.bases.append(anc)
                present.add(anc)
        resolved_members[key] = effective
        resolved_ancestors[key] = ancestors
        in_progress.discard(key)

    for key in list(classes):
        resolve(key)

    for (module, qname), members in resolved_members.items():
        defs = modules[module]
        existing = {d.qualname for d in defs}
        own = direct_members.get((module, qname), {})
        for mname, member in members.items():
            if mname in own:
                continue
            q = f"{qname}.{mname}"
            if q in existing:
                continue
            defs.append(member)
            existing.add(q)


def resolve_function_defs(defs: Iterable[RawDef]) -> list[RawDef]:
    """Resolve overloads and property setters for one scope.

    * ``@overload`` stubs are dropped when a real implementation exists; if only
      overloads are present the first stub is kept.
    * ``x.setter`` / ``x.deleter`` duplicates are merged into the ``@property``
      getter when one exists.
    """
    order: list[str] = []
    groups: dict[str, list[RawDef]] = {}
    for d in defs:
        if d.name not in groups:
            groups[d.name] = []
            order.append(d.name)
        groups[d.name].append(d)

    result: list[RawDef] = []
    for name in order:
        group = groups[name]
        prop = next(
            (d for d in group if any(last_dotted(x) == "property" for x in d.decorators)),
            None,
        )
        if prop is not None:
            result.append(prop)
            continue
        non_overloads = [
            d for d in group if not any(last_dotted(x) == "overload" for x in d.decorators)
        ]
        if non_overloads:
            result.append(non_overloads[-1])
        else:
            result.append(group[0])
    return result


def finalize_symbols(
    module: str,
    module_public: bool,
    defs: list[RawDef],
    all_exports: list[str] | None,
    cfg: Config,
) -> list[Symbol]:
    """Apply public/private rules and collapse duplicates into Symbol objects."""
    by_key: dict[str, RawDef] = {}
    order: list[str] = []
    for d in defs:
        if d.qualname not in by_key:
            order.append(d.qualname)
            by_key[d.qualname] = d
        else:
            existing = by_key[d.qualname]
            # A real definition (function/class/method) beats a plain attribute
            # when both appear for the same qualified name.
            if existing.kind == "attribute" and d.kind != "attribute":
                by_key[d.qualname] = d

    # Publicness of top-level definitions.
    top_public: dict[str, bool] = {}
    for d in by_key.values():
        if d.parent is not None:
            continue
        name = d.name
        if d.kind == "reexport":
            if all_exports is None:
                # Only package __init__ modules emit re-exports in this mode.
                pub = module_public and not name.startswith("_")
            else:
                pub = module_public and name in all_exports
        else:
            pub = (
                module_public
                and not name.startswith("_")
                and (all_exports is None or name in all_exports)
            )
        top_public[name] = pub

    public_dunders = set(cfg.public_dunders)
    symbols: list[Symbol] = []
    for qualname in order:
        d = by_key[qualname]
        name = d.name
        if d.parent is None:
            is_public = top_public.get(name, False)
        else:
            parent_pub = top_public.get(d.parent, False)
            is_public = parent_pub and (
                not name.startswith("_") or name in public_dunders
            )
        # Private class members are not tracked at all; they would only add
        # noise. Private top-level symbols are kept so internal churn can be
        # counted between versions.
        if d.parent is not None and not is_public:
            continue
        symbols.append(
            Symbol(
                key=f"{module}.{qualname}",
                kind=d.kind,
                module=module,
                qualname=qualname,
                name=name,
                is_public=is_public,
                params=list(d.params),
                returns=d.returns,
                is_async=d.is_async,
                decorators=list(d.decorators),
                bases=[
                    b
                    for b in d.bases
                    if not _simple_base(b).startswith("_") and _simple_base(b) != "object"
                ],
                doc=d.doc,
                lineno=d.lineno,
                deprecated=d.deprecated,
                deprecation_message=d.deprecation_message,
                inherited=d.inherited,
            )
        )
    return symbols
