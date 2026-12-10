"""Read Azure Resource Manager (ARM) JSON templates for `import-infra`, never evaluating them.

An ARM template declares `resources` (a list, or with `languageVersion` 2.0 an object
keyed by symbolic name) whose names and properties may be expressions:
`"[parameters('vnetName')]"`, `"[resourceId('Microsoft.Network/virtualNetworks/subnets',
parameters('vnetName'), 'app')]"`. This module parses those expressions and resolves only
what a reader can see without running anything: a string or number, a parameter's literal
default (never a secure parameter), a variable's literal value, and `resourceId(...)`
whose names resolve. Everything else (`concat`, `format`, `resourceGroup()`, `copyIndex()`)
stays unresolved and keeps its text, so two unresolved names still match when they are
written the same way: `resourceId(..., parameters('vnetName'))` finds the VNet named
`[parameters('vnetName')]` even when the parameter has no default.
"""

from __future__ import annotations
import re

MAX_DEPTH = 32  # expression nesting and variable chains

_TOKEN = re.compile(
    r"\s*(?:(?P<string>'(?:[^']|'')*')|(?P<number>-?\d+)|(?P<name>[A-Za-z_][\w]*)"
    r"|(?P<punct>[(),.\[\]]))"
)


class ExpressionError(ValueError):
    pass


# What import-infra writes in place of a secret or an unknown value, never an expression.
PLACEHOLDERS = {"[REDACTED]", "[SENSITIVE]", "[UNKNOWN AFTER APPLY]"}


def is_expression(value) -> bool:
    """`[...]` is an expression; `[[...` is a literal string starting with `[`."""
    return (
        isinstance(value, str)
        and value.startswith("[")
        and not value.startswith("[[")
        and value.endswith("]")
        and value not in PLACEHOLDERS
    )


def parse(text: str):
    """Parse an expression body (without its brackets) into nested tuples:
    ("str", s), ("num", n), ("call", name, [args]), ("prop", target, name),
    ("index", target, expr)."""
    tokens, position = [], 0
    while position < len(text):
        if text[position:].strip() == "":
            break
        match = _TOKEN.match(text, position)
        if not match or match.end() == position:
            raise ExpressionError("unexpected character")
        position = match.end()
        kind = match.lastgroup
        tokens.append((kind, match.group(kind)))
    tokens.append(("end", None))
    index = 0

    def take(kind=None, value=None):
        nonlocal index
        token = tokens[index]
        if (kind and token[0] != kind) or (value and token[1] != value):
            raise ExpressionError("unexpected token")
        index += 1
        return token

    def expression(depth):
        if depth > MAX_DEPTH:
            raise ExpressionError("expression nested too deeply")
        kind, value = take()
        if kind == "string":
            node = ("str", value[1:-1].replace("''", "'"))
        elif kind == "number":
            node = ("num", int(value))
        elif kind == "name":
            take("punct", "(")
            args = []
            if tokens[index] != ("punct", ")"):
                args.append(expression(depth + 1))
                while tokens[index] == ("punct", ","):
                    take()
                    args.append(expression(depth + 1))
            take("punct", ")")
            node = ("call", value.lower(), args)
        else:
            raise ExpressionError("unexpected token")
        while tokens[index] in (("punct", "."), ("punct", "[")):
            if take()[1] == ".":
                node = ("prop", node, take("name")[1])
            else:
                node = ("index", node, expression(depth + 1))
                take("punct", "]")
        return node

    tree = expression(0)
    take("end")
    return tree


def canonical(node) -> str:
    """The expression as text, spelled one way (function names lowercased)."""
    kind = node[0]
    if kind == "str":
        return "'" + node[1].replace("'", "''") + "'"
    if kind == "num":
        return str(node[1])
    if kind == "call":
        return f"{node[1]}({', '.join(canonical(a) for a in node[2])})"
    if kind == "prop":
        return f"{canonical(node[1])}.{node[2]}"
    return f"{canonical(node[1])}[{canonical(node[2])}]"


class Template:
    """One ARM template: its parameters, variables and resources, with the resolver."""

    def __init__(self, doc: dict):
        self.parameters = doc.get("parameters") if isinstance(doc.get("parameters"), dict) else {}
        self.variables = doc.get("variables") if isinstance(doc.get("variables"), dict) else {}
        self.findings: list[tuple[str | None, str]] = []

    def tree(self, value):
        """The parsed expression of a string, or None for a plain string or a parse error."""
        if not is_expression(value):
            return None
        try:
            return parse(value[1:-1])
        except (ExpressionError, RecursionError):
            self.findings.append((None, f"Expression not parsed: {value[:120]}"))
            return None

    def resolve(self, node, depth=0):
        """A literal string or number the expression stands for, or None."""
        if node is None or depth > MAX_DEPTH:
            return None
        kind = node[0]
        if kind in ("str", "num"):
            return node[1]
        if kind != "call" or len(node[2]) != 1:
            return None
        name = self.resolve(node[2][0], depth + 1)
        if node[1] == "parameters" and isinstance(name, str):
            spec = self.parameters.get(name)
            # A secure parameter never supplies a value; scrubbed ones are not mappings.
            if not isinstance(spec, dict) or str(spec.get("type", "")).lower().startswith("secure"):
                return None
            return self.value(spec.get("defaultValue"), depth + 1)
        if node[1] == "variables" and isinstance(name, str):
            return self.value(self.variables.get(name), depth + 1)
        return None

    def value(self, raw, depth=0):
        """A template value (literal or expression string) as a literal, or None."""
        if isinstance(raw, bool):
            return None
        if isinstance(raw, int):
            return raw
        if isinstance(raw, str):
            if raw.startswith("[["):
                return raw[1:]
            if not is_expression(raw):
                return raw
            return self.resolve(self.tree(raw), depth)
        return None

    def segment(self, node, depth=0) -> str:
        """A name segment: its literal value, or its expression text when unresolved."""
        value = self.resolve(node, depth)
        return str(value) if value is not None else "[" + canonical(node) + "]"

    def name_segments(self, raw) -> list[str]:
        """`paystream-vnet/app` -> two segments; an unresolved expression is one segment."""
        node = self.tree(raw)
        if node is None:
            return str(raw).split("/") if isinstance(raw, str) else [str(raw)]
        value = self.resolve(node)
        return str(value).split("/") if value is not None else ["[" + canonical(node) + "]"]

    def references(self, value, depth=0):
        """(type, name segments) for each `resourceId(...)` the value uses, following
        variables, plus ("", [name]) for `reference('name')` and friends."""
        if depth > MAX_DEPTH:
            return
        if isinstance(value, dict):
            for item in value.values():
                yield from self.references(item, depth + 1)
        elif isinstance(value, list):
            for item in value:
                yield from self.references(item, depth + 1)
        elif is_expression(value):
            yield from self._calls(self.tree(value), depth + 1)

    def _calls(self, node, depth):
        if node is None or depth > MAX_DEPTH:
            return
        kind = node[0]
        if kind == "prop":
            yield from self._calls(node[1], depth + 1)
            return
        if kind == "index":
            yield from self._calls(node[1], depth + 1)
            yield from self._calls(node[2], depth + 1)
            return
        if kind != "call":
            return
        name, args = node[1], node[2]
        if name == "variables" and len(args) == 1:
            key = self.resolve(args[0], depth + 1)
            if isinstance(key, str):
                yield from self.references(self.variables.get(key), depth + 1)
            return
        if name == "resourceid":
            values = [self.resolve(a, depth + 1) for a in args]
            # resourceId([subscriptionId], [resourceGroupName], type, name1, name2, ...)
            for position, value in enumerate(values):
                if isinstance(value, str) and "/" in value and "." in value.split("/")[0]:
                    names = [self.segment(a, depth + 1) for a in args[position + 1 :]]
                    yield value, names
                    break
            return
        if name in ("reference", "listkeys", "resourceinfo") and args:
            first = args[0]
            if first[0] == "call":
                yield from self._calls(first, depth + 1)
            else:
                target = self.resolve(first, depth + 1)
                if isinstance(target, str):
                    yield "", [target]
            return
        for arg in args:
            yield from self._calls(arg, depth + 1)


def read_template(doc: dict, canonical_type) -> tuple[list, dict, dict, list]:
    """(entries, references, depends, findings) for one ARM template.

    entries: (key, type, properties, None) as `import_infrastructure` adds them; the key
    is `<last type segment>/<full name>`, unique in the template. references and depends:
    {key: [keys]}. findings: (key or None, message). `canonical_type` spells a type the
    way the deployment tables do."""
    template = Template(doc)
    declared = []  # (key, type, segments, resource, parent key)
    taken = set()
    by_symbol = {}

    def walk(resources, parent=None, symbols=None):
        items = (
            list(resources.items())
            if isinstance(resources, dict)
            else [(None, r) for r in resources]
            if isinstance(resources, list)
            else []
        )
        for symbol, resource in items:
            if not isinstance(resource, dict) or not isinstance(resource.get("type"), str):
                template.findings.append((None, "ARM resource without a type; skipped"))
                continue
            kind = resource["type"]
            segments = template.name_segments(resource.get("name", ""))
            if parent is not None:  # a nested child: `subnets` in a VNet
                parent_type, parent_segments = parent[1], parent[2]
                if "/" not in kind:
                    kind = parent_type + "/" + kind
                    segments = parent_segments + segments
            kind = canonical_type(kind)
            key = base = kind.rsplit("/", 1)[-1] + "/" + "/".join(segments)
            suffix = 2
            while key in taken:  # the same unresolved name twice
                key, suffix = f"{base} #{suffix}", suffix + 1
            taken.add(key)
            entry = (key, kind, segments, resource, parent[0] if parent else None)
            declared.append(entry)
            if symbol:
                by_symbol[symbol] = key
            walk(resource.get("resources"), entry)

    walk(doc.get("resources"))
    # Inline subnets of a VNet are subnets of their own, as Azure stores them; they join
    # the index before any reference is read, so a NIC naming `paystream-vnet/app` finds one.
    inline = {}  # VNet key -> [(key, type, segments, properties)]
    keys = {d[0] for d in declared}
    for key, kind, segments, resource, _ in declared:
        if kind.lower() != "microsoft.network/virtualnetworks":
            continue
        props = resource.get("properties") if isinstance(resource.get("properties"), dict) else {}
        subnets = props.get("subnets") if isinstance(props.get("subnets"), list) else []
        for subnet in subnets:
            if not isinstance(subnet, dict) or not isinstance(subnet.get("name"), str):
                continue
            child_kind = canonical_type(kind + "/subnets")
            child_segments = segments + template.name_segments(subnet["name"])
            child_key = "subnets/" + "/".join(child_segments)
            if child_key in keys:  # also declared as a resource of its own
                continue
            keys.add(child_key)
            child_props = dict(subnet.get("properties")) if isinstance(subnet.get("properties"), dict) else {}
            child_props["name"] = "/".join(child_segments)
            inline.setdefault(key, []).append((child_key, child_kind, child_segments, child_props))
    index = {(d[1].lower(), tuple(s.lower() for s in d[2])): d[0] for d in declared}
    for children in inline.values():
        for child_key, child_kind, child_segments, _ in children:
            index[(child_kind.lower(), tuple(s.lower() for s in child_segments))] = child_key
    by_name = {}
    for d in declared:
        by_name.setdefault("/".join(d[2]).lower(), []).append(d[0])

    def find(kind, segments):
        """The declared resource a type and names identify, or its nearest declared
        container (`applicationGateways/backendAddressPools` -> the gateway)."""
        parts, names = kind.split("/"), [s.lower() for s in segments]
        while len(parts) >= 2 and names:
            found = index.get(("/".join(parts).lower(), tuple(names)))
            if found:
                return found
            parts, names = parts[:-1], names[:-1]
        return None

    entries, references, depends = [], {}, {}
    for key, kind, segments, resource, parent_key in declared:
        props = dict(resource.get("properties")) if isinstance(resource.get("properties"), dict) else {}
        props["name"] = "/".join(segments)
        location = template.value(resource.get("location"))
        props["location"] = location if location is not None else resource.get("location")
        if isinstance(resource.get("zones"), list):
            props["zones"] = [template.value(z) for z in resource["zones"]]
        sku = resource.get("sku")
        if isinstance(sku, dict):
            props["sku"] = sku
            capacity = template.value(sku.get("capacity"))
            if isinstance(capacity, int):
                props["capacity"] = capacity
        entries.append((key, kind, props, None))
        if "copy" in resource:
            template.findings.append((key, "ARM copy loop: drawn once; the number of copies is not stated"))
        if "condition" in resource:
            template.findings.append((key, "ARM condition: drawn as if deployed"))
        if kind.lower() == "microsoft.resources/deployments":
            template.findings.append((key, "Nested deployment: its template is not followed"))
        targets = []
        if parent_key:
            targets.append(parent_key)
        elif len(segments) > 1 and kind.count("/") > 1:  # a top-level child, `vnet/app`
            owner = find(kind.rsplit("/", 1)[0], segments[:-1])
            if owner:
                targets.append(owner)
        for ref_kind, ref_names in template.references(resource.get("properties")):
            target = _target(ref_kind, ref_names, find, by_name, by_symbol)
            if target and target != key:
                targets.append(target)
            elif not target:
                template.findings.append(
                    (key, f"Refers to {ref_kind or 'resource'} {'/'.join(ref_names)[:120]}, "
                     "not in the template; no edge")
                )
        references[key] = sorted(set(targets))
        order = []
        for dependency in resource.get("dependsOn") or []:
            if not isinstance(dependency, str):
                continue
            if is_expression(dependency):
                found = [
                    _target(k, n, find, by_name, by_symbol)
                    for k, n in template.references(dependency)
                ]
            elif dependency in by_symbol:
                found = [by_symbol[dependency]]
            elif "/" in dependency and "." in dependency.split("/")[0]:
                # `Microsoft.Network/virtualNetworks/paystream-vnet`: type then names.
                parts = dependency.split("/")
                kind_parts = 2 + max(0, (len(parts) - 2) // 2)
                found = [find("/".join(parts[:kind_parts]), parts[kind_parts:])]
            else:
                found = [_target("", [dependency], find, by_name, by_symbol)]
            order.extend(f for f in found if f and f != key)
        depends[key] = sorted(set(order))
        for child_key, child_kind, _, child_props in inline.get(key, []):
            entries.append((child_key, child_kind, child_props, None))
            references[child_key] = [key]
            depends[child_key] = []
    return entries, references, depends, template.findings


def _target(kind, names, find, by_name, by_symbol):
    if kind:
        return find(kind, names)
    name = names[0] if names else ""
    if name in by_symbol:
        return by_symbol[name]
    matches = by_name.get(name.lower(), [])
    return matches[0] if len(matches) == 1 else None
