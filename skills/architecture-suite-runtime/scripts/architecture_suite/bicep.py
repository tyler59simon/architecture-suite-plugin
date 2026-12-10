"""Read Bicep files for `import-infra` by writing them as an ARM template, never evaluating them.

Tree-sitter parses the file. Each `param`, `var`, `resource` and `module` becomes what the
Bicep compiler would write in an ARM template with `languageVersion` 2.0 (resources keyed
by symbolic name), and arm.py then reads that template, so both formats share one set of
rules for references, findings and secrets. Expressions are translated, not evaluated:
`vnet.id` becomes `reference('vnet')`, a parameter becomes `parameters('x')`, a ternary
becomes `if(...)`. A string with `${...}` is joined only when every part is a literal
value; otherwise it keeps its text. An expression with no ARM spelling (`a > 1`, a lambda)
keeps its text and the resources it names, so edges survive.
"""

from __future__ import annotations

from tree_sitter_language_pack import get_parser

from . import arm

SCHEMA = "https://schema.management.azure.com/schemas/2019-04-01/deploymentTemplate.json#"
MAX_BYTES = 2_000_000
_ESCAPES = {"\\": "\\", "'": "'", "n": "\n", "r": "\r", "t": "\t", "$": "$"}


def read(text: str) -> tuple[dict, list[str]]:
    """(an ARM template, findings that name no resource) for one Bicep file."""
    if len(text) > MAX_BYTES:
        raise ValueError("Infrastructure document exceeds 2 MB")
    source = text.encode()
    root = get_parser("bicep").parse(source).root_node
    return _Reader(source).read(root)


def _quote(text: str) -> str:
    return "'" + text.replace("'", "''") + "'"


class _Reader:
    def __init__(self, source: bytes):
        self.source = source
        self.findings: list[str] = []
        self.params: dict = {}
        self.variables: dict = {}
        self.template = arm.Template({"parameters": self.params, "variables": self.variables})
        # symbol -> (node, type, body node, enclosing symbol, loop, condition, existing)
        self.declarations: dict = {}
        self.resources: dict = {}

    def text(self, node) -> str:
        return self.source[node.start_byte : node.end_byte].decode()

    def line(self, node) -> int:
        return node.start_point[0] + 1

    # --- declarations -------------------------------------------------------------

    def read(self, root) -> tuple[dict, list[str]]:
        decorators: set[str] = set()
        params, variables, resources = [], [], []
        for node in root.named_children:
            if node.type == "comment":
                continue
            if node.has_error:
                self.findings.append(f"Bicep line {self.line(node)}: not parsed; skipped")
                decorators = set()
                continue
            if node.type == "decorators":
                decorators = {
                    self.text(c.named_children[0].named_children[0]).lower()
                    for c in node.named_children
                    if c.type == "decorator"
                    and c.named_children
                    and c.named_children[0].type == "call_expression"
                }
                continue
            if node.type == "parameter_declaration":
                params.append((node, decorators))
            elif node.type == "variable_declaration":
                variables.append(node)
            elif node.type in ("resource_declaration", "module_declaration"):
                resources.append(node)
            elif node.type == "target_scope_assignment":
                scope = self.literal(node.named_children[-1])
                if scope != "resourceGroup":
                    self.findings.append(
                        f"targetScope {scope or self.text(node.named_children[-1])}: "
                        "drawn as one resource group"
                    )
            decorators = set()
        for node in resources:  # first, so values can name any resource
            self.collect(node, None)
        for node, marks in params:
            self.param(node, marks)
        # Bicep variables may name one declared later: every name is known first.
        self.variables.update((self.text(node.named_children[0]), None) for node in variables)
        for node in variables:
            self.variables[self.text(node.named_children[0])] = self.value(node.named_children[-1])
        for symbol in self.declarations:
            self.resources[symbol] = self.resource(symbol)
        return (
            {
                "$schema": SCHEMA,
                "languageVersion": "2.0",
                "parameters": self.params,
                "variables": self.variables,
                "resources": self.resources,
            },
            self.findings,
        )

    def param(self, node, decorators):
        children = node.named_children
        name = self.text(children[0])
        kind = self.text(children[1]) if len(children) > 1 and children[1].type == "type" else ""
        spec: dict = {"type": kind}
        if "secure" in decorators:
            # A secure parameter never supplies a value, so its default is not kept.
            spec["type"] = "secureObject" if kind == "object" else "secureString"
        elif self._after_equals(node) is not None:
            spec["defaultValue"] = self.value(self._after_equals(node))
        self.params[name] = spec

    def _after_equals(self, node):
        seen = False
        for child in node.children:
            if seen and child.is_named and child.type != "comment":
                return child
            seen = seen or child.type == "="
        return None

    def collect(self, node, parent):
        """Index a resource or module, and the resources declared inside it."""
        named = node.named_children
        symbol = self.text(named[0])
        if parent:
            symbol = parent + "::" + symbol  # how Bicep names a nested resource
        if node.type == "module_declaration":
            kind = "Microsoft.Resources/deployments"
        else:
            kind = (self.literal(named[1]) or "").split("@", 1)[0]
            if parent and "." not in kind.split("/", 1)[0]:  # `'subnets'` inside a VNet
                kind = self.declarations[parent][1] + "/" + kind
        body, loop, condition = self._body(node)
        existing = any(c.type == "existing" for c in node.children)
        self.declarations[symbol] = (node, kind, body, parent, loop, condition, existing)
        if body is not None:
            for prop in body.named_children:
                if prop.type == "object_property" and prop.named_children[-1].type == "resource_declaration":
                    self.collect(prop.named_children[-1], symbol)

    def _body(self, node):
        """(body object, loop node, condition node) of a declaration."""
        value = self._after_equals(node)
        loop = condition = None
        if value is not None and value.type == "for_statement":
            loop, value = value, value.child_by_field_name("body") or next(
                (c for c in value.named_children if c.type in ("object", "if_statement")), None
            )
        if value is not None and value.type == "if_statement":
            condition = value
            value = next((c for c in value.named_children if c.type == "object"), None)
        return (value if value is not None and value.type == "object" else None), loop, condition

    def properties(self, body) -> dict:
        found = {}
        for prop in body.named_children if body is not None and body.type == "object" else []:
            if prop.type != "object_property" or len(prop.named_children) < 2:
                continue
            key = self.key(prop.named_children[0])
            found[key] = prop.named_children[-1]
        return found

    def resource(self, symbol) -> dict:
        node, kind, body, _, loop, condition, existing = self.declarations[symbol]
        props = self.properties(body)
        resource: dict = {"type": kind, "name": self.name(symbol)}
        if node.type == "resource_declaration":
            for key in ("location", "zones", "sku", "properties"):
                if key in props:
                    resource[key] = self.value(props[key])
        if "dependsOn" in props and props["dependsOn"].type == "array":
            resource["dependsOn"] = [
                s for s in (self.symbol_of(i) for i in props["dependsOn"].named_children) if s
            ]
        if loop is not None:
            resource["copy"] = {"name": symbol, "count": self.text(loop)[:120]}
        if condition is not None:
            resource["condition"] = self.expression_string(condition.named_children[0])
        if existing:
            resource["existing"] = True
        if "scope" in props and node.type == "resource_declaration":
            self.findings.append(
                f"Bicep line {self.line(node)}: `{symbol}` sets a scope; drawn in the template's resource group"
            )
        return resource

    def parent_of(self, symbol):
        """The resource a resource is declared in, or names with `parent:`."""
        _, _, body, parent, *_ = self.declarations[symbol]
        if parent is None and "parent" in self.properties(body):
            parent = self.symbol_of(self.properties(body)["parent"])
        return parent

    def name(self, symbol, depth=0):
        """A resource's ARM name: its own, after its parent's (a list arm.py joins)."""
        props = self.properties(self.declarations[symbol][2])
        own = self.value(props["name"]) if "name" in props else symbol.rsplit("::", 1)[-1]
        parent = self.parent_of(symbol)
        if parent is None or parent == symbol or depth > arm.MAX_DEPTH:
            return own
        above = self.name(parent, depth + 1)
        return [*(above if isinstance(above, list) else [above]), own]

    def symbol_of(self, node) -> str | None:
        """The declared resource a bare reference (`vnet`, `vnet::app`) names."""
        if node.type == "identifier":
            name = self.text(node)
        elif node.type == "resource_expression":
            name = "::".join(self.text(c) for c in node.named_children)
        else:
            return None
        return name if name in self.declarations else None

    # --- values -------------------------------------------------------------------

    def key(self, node) -> str:
        literal = self.literal(node) if node.type == "string" else None
        return literal if literal is not None else self.text(node)

    def literal(self, node):
        """A string without `${...}`, decoded; None otherwise."""
        if node.type != "string":
            return None
        parts = []
        for child in node.named_children:
            if child.type == "string_content":
                parts.append(self.text(child))
            elif child.type == "escape_sequence":
                parts.append(_ESCAPES.get(self.text(child)[1:], self.text(child)))
            else:
                return None
        return "".join(parts)

    def value(self, node):
        """A JSON value as an ARM template would hold it."""
        kind = node.type
        if kind == "object":
            return {
                self.key(p.named_children[0]): self.value(p.named_children[-1])
                for p in node.named_children
                if p.type == "object_property"
                and len(p.named_children) >= 2
                and p.named_children[-1].type != "resource_declaration"
            }
        if kind == "array":
            return [self.value(c) for c in node.named_children if c.type != "comment"]
        if kind == "number":
            return int(self.text(node))
        if kind == "boolean":
            return self.text(node) == "true"
        if kind == "null":
            return None
        literal = self.literal(node)
        if literal is not None:
            # A literal starting with `[` would read as an expression; ARM escapes it.
            return "[" + literal if literal.startswith("[") else literal
        if kind == "string":
            joined = self.joined(node)
            if joined is not None:
                return "[" + joined if joined.startswith("[") else joined
        return self.expression_string(node)

    def joined(self, node):
        """`'${prefix}-nic'` as one literal when every `${...}` resolves to one."""
        parts = []
        for child in node.named_children:
            if child.type == "string_content":
                parts.append(self.text(child))
            elif child.type == "escape_sequence":
                parts.append(_ESCAPES.get(self.text(child)[1:], self.text(child)))
            else:
                inner = self.expression(child.named_children[0]) if child.named_children else None
                value = self.template.value("[" + inner + "]") if inner else None
                if not isinstance(value, (str, int)) or isinstance(value, bool):
                    return None
                parts.append(str(value))
        return "".join(parts)

    def expression_string(self, node) -> str:
        """`[expression]`; without an ARM spelling, its text and the resources it names."""
        inner = self.expression(node)
        if inner is None:
            args = [_quote(self.text(node)[:200])]
            args += [f"reference({_quote(s)})" for s in sorted(set(self._symbols(node)))]
            inner = f"bicep({', '.join(args)})"
        return "[" + inner + "]"

    def _symbols(self, node):
        found = self.symbol_of(node)
        if found:
            yield found
            return
        for child in node.named_children:
            yield from self._symbols(child)

    def expression(self, node, depth=0):
        """ARM expression text for a Bicep expression, or None."""
        if depth > arm.MAX_DEPTH:
            return None
        kind = node.type
        if kind == "string":
            literal = self.literal(node)
            if literal is not None:
                return _quote(literal)
            parts = []
            for child in node.named_children:
                if child.type in ("string_content", "escape_sequence"):
                    parts.append(_quote(self.literal_part(child)))
                else:
                    inner = child.named_children and self.expression(child.named_children[0], depth + 1)
                    if not inner:
                        return None
                    parts.append(inner)
            return f"concat({', '.join(parts)})"
        if kind == "number":
            return self.text(node)
        if kind in ("boolean", "null"):
            return self.text(node) + "()"
        if kind == "parenthesized_expression" and node.named_children:
            return self.expression(node.named_children[0], depth + 1)
        if kind == "ternary_expression" and len(node.named_children) == 3:
            parts = [self.expression(c, depth + 1) for c in node.named_children]
            return None if None in parts else f"if({', '.join(parts)})"
        symbol = self.symbol_of(node)
        if symbol:
            return f"reference({_quote(symbol)})"
        if kind == "identifier":
            name = self.text(node)
            if name in self.params:
                return f"parameters({_quote(name)})"
            if name in self.variables:
                return f"variables({_quote(name)})"
            return None
        if kind == "call_expression":
            function = node.child_by_field_name("function")
            arguments = node.child_by_field_name("arguments")
            if function is None or function.type != "identifier":
                return None
            args = [self.expression(a, depth + 1) for a in (arguments.named_children if arguments else [])
                    if a.type != "comment"]
            return None if None in args else f"{self.text(function)}({', '.join(args)})"
        if kind == "member_expression" and len(node.named_children) == 2:
            subnet = self.inline_subnet(node)
            if subnet:
                return subnet
            owner = self.symbol_of(node.named_children[0])
            if owner and self.text(node.named_children[1]) == "name" and self.parent_of(owner) is None:
                # `gateway.name` is the gateway's own name, so a `resourceId` built
                # from it finds the gateway.
                name = self.properties(self.declarations[owner][2]).get("name")
                return self.expression(name, depth + 1) if name is not None else _quote(owner)
            base = self.expression(node.named_children[0], depth + 1)
            if base is None:
                return None
            if base.startswith("reference("):  # `vnet.properties.x`: the resource is enough
                return base
            return f"{base}.{self.text(node.named_children[1])}"
        if kind == "subscript_expression" and len(node.named_children) == 2:
            base = self.expression(node.named_children[0], depth + 1)
            index = self.expression(node.named_children[1], depth + 1)
            if base is None or index is None:
                return None
            return base if base.startswith("reference(") else f"{base}[{index}]"
        return None

    def literal_part(self, node) -> str:
        if node.type == "escape_sequence":
            return _ESCAPES.get(self.text(node)[1:], self.text(node))
        return self.text(node)

    def inline_subnet(self, node):
        """`vnet.properties.subnets[0]` (with any `.id` after it): the VNet's inline
        subnet, as `resourceId(...)` so it finds the subnet arm.py makes of it."""
        while node.type == "member_expression" and self.text(node.named_children[1]) in ("id", "name"):
            node = node.named_children[0]
        if node.type != "subscript_expression":
            return None
        base, index = node.named_children
        if base.type != "member_expression" or self.text(base.named_children[1]) != "subnets":
            return None
        holder = base.named_children[0]
        if holder.type != "member_expression" or self.text(holder.named_children[1]) != "properties":
            return None
        symbol = self.symbol_of(holder.named_children[0])
        if not symbol or index.type != "number":
            return None
        _, kind, body, parent, *_ = self.declarations[symbol]
        if parent or kind.lower() != "microsoft.network/virtualnetworks":
            return None
        props = self.properties(self.properties(body).get("properties"))
        subnets = props.get("subnets")
        items = [c for c in subnets.named_children if c.type == "object"] if subnets is not None and subnets.type == "array" else []
        position = int(self.text(index))
        if not 0 <= position < len(items):
            return None
        own = self.properties(items[position]).get("name")
        name = self.properties(body).get("name")
        args = [self.expression(n) if n is not None else None for n in (name, own)]
        if None in args:
            return None
        return f"resourceId('Microsoft.Network/virtualNetworks/subnets', {args[0]}, {args[1]})"

