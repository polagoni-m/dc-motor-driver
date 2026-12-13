"""Minimal S-expression reader/writer for KiCad files.

Strings are kept as `Str` so they are re-quoted on output; bare atoms stay as
plain `str`. Good enough to copy symbols out of the KiCad libraries.
"""


class Str(str):
    """A quoted string token."""


def parse(text):
    tokens = _tokenize(text)
    pos = 0

    def read():
        nonlocal pos
        tok = tokens[pos]
        pos += 1
        if tok == "(":
            out = []
            while tokens[pos] != ")":
                out.append(read())
            pos += 1
            return out
        return tok

    result = read()
    return result


def _tokenize(text):
    out = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c in " \t\r\n":
            i += 1
        elif c in "()":
            out.append(c)
            i += 1
        elif c == '"':
            j = i + 1
            buf = []
            while text[j] != '"':
                if text[j] == "\\":
                    nxt = text[j + 1]
                    buf.append({"n": "\n", "t": "\t", '"': '"', "\\": "\\"}.get(nxt, nxt))
                    j += 2
                else:
                    buf.append(text[j])
                    j += 1
            out.append(Str("".join(buf)))
            i = j + 1
        else:
            j = i
            while j < n and text[j] not in ' \t\r\n()"':
                j += 1
            out.append(text[i:j])
            i = j
    return out


def quote(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def dump(node, indent=0):
    """Serialize a node tree with one list per line (KiCad style, tabs)."""
    if not isinstance(node, list):
        return quote(node) if isinstance(node, Str) else str(node)
    tab = "\t" * indent
    if all(not isinstance(x, list) for x in node):
        return tab + "(" + " ".join(dump(x) for x in node) + ")"
    head = []
    rest = []
    for x in node:
        if isinstance(x, list) or rest:
            rest.append(x)
        else:
            head.append(dump(x))
    lines = [tab + "(" + " ".join(head)]
    for x in rest:
        if isinstance(x, list):
            lines.append(dump(x, indent + 1))
        else:
            lines.append("\t" * (indent + 1) + dump(x))
    lines.append(tab + ")")
    return "\n".join(lines)


def find(node, key):
    """First child list whose head is `key`."""
    for x in node:
        if isinstance(x, list) and x and x[0] == key:
            return x
    return None


def find_all(node, key):
    return [x for x in node if isinstance(x, list) and x and x[0] == key]


def load_symbol(lib_path, name):
    """Return the parsed (symbol "name" ...) node from a .kicad_sym file."""
    with open(lib_path, encoding="utf-8") as f:
        text = f.read()
    start = text.find('\n\t(symbol "%s"' % name)
    if start < 0:
        raise KeyError(f"{name} not in {lib_path}")
    start += 1
    depth, i, in_str = 0, start, False
    while True:
        c = text[i]
        if in_str:
            if c == "\\":
                i += 1
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                break
        i += 1
    return parse(text[start:i + 1])
