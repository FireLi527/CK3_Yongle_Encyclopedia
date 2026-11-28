"""Pure, source-preserving structural helpers for a CK3 script subset.

This is a block scanner, not a full CK3 validator. Incomplete native blocks
are not yielded. Every returned offset refers to the original source text.
"""
import re

_TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|#[^\n]*|\?=|[{}=]|[^\s{}=#"?]+|"')
_NAME = re.compile(r'[\w.:@\-$]+\Z')


class ScriptBlockError(ValueError):
    """A named structural edit cannot identify exactly one target."""


def _scan_blocks(text, *, recursive):
    frames = []
    recent = []
    for match in _TOKEN.finditer(text):
        token = match[0]
        if token.startswith('#'):
            continue
        if token == '"':
            break  # Preserve tolerance for incomplete native quoted strings.
        if token.startswith('"'):
            recent = []
            continue
        if token == '{':
            current = None
            if (len(recent) >= 2 and recent[-1][0] in ('=', '?=')
                    and _NAME.fullmatch(recent[-2][0])):
                name, start = recent[-2]
                line_start = text.rfind('\n', 0, start) + 1
                if not text[line_start:start].strip():
                    start = line_start
                current = (name, start, match.start())
            frames.append(current)
            recent = []
        elif token == '}':
            current = frames.pop() if frames else None
            if current and (recursive or not frames):
                yield (*current, match.end())
            recent = []
        else:
            recent.append((token, match.start()))
            recent = recent[-2:]


def blocks(text):
    """Yield immediate named blocks in source order, including inline blocks."""
    yield from _scan_blocks(text, recursive=False)


def _start_with_blanks(text, start):
    while start > 0:
        previous = text.rfind('\n', 0, start - 1) + 1
        if text[previous:start].strip():
            break
        start = previous
    return start


def first_block(text, key, *, source='<text>', stage='find first block'):
    """Explicit legacy lookup: first matching block at any nesting depth."""
    matches = [entry for entry in _scan_blocks(text, recursive=True)
               if entry[0] == key]
    if not matches:
        raise ScriptBlockError(f'{source} [{stage}]: block {key!r}: found 0')
    _, start, opening, end = min(matches, key=lambda entry: entry[1])
    return _start_with_blanks(text, start), end, text[opening + 1:end - 1]


def block(text, key, *, source='<text>', stage='find block', leading_blanks=True):
    """Require one immediate block; never choose silently among duplicates."""
    found = [(start, opening, end) for name, start, opening, end in blocks(text)
             if name == key]
    if len(found) != 1:
        raise ScriptBlockError(
            f'{source} [{stage}]: block {key!r}: expected 1, found {len(found)}')
    start, opening, end = found[0]
    if leading_blanks:
        start = _start_with_blanks(text, start)
    return start, end, text[opening + 1:end - 1]


def body(text, key, *, source='<text>', stage='read block'):
    return block(text, key, source=source, stage=stage, leading_blanks=False)[2]


def declaration_prefix(text, start):
    """Return a declaration word before a block name, e.g. scripted_effect."""
    line_start = text.rfind('\n', 0, start) + 1
    prefix = text[line_start:start].strip()
    if not prefix and line_start:
        previous = text.rfind('\n', 0, line_start - 1) + 1
        prefix = text[previous:line_start].strip()
    return prefix if re.fullmatch(r'[A-Za-z_]\w*', prefix) else None


def scalar_fields(text):
    """Yield immediate (name, value_start, value_end, raw_value) scalar fields."""
    depth = 0
    recent = []
    for match in _TOKEN.finditer(text):
        token = match[0]
        if token.startswith('#'):
            continue
        if token == '"':
            break
        if token == '{':
            depth += 1
            recent = []
        elif token == '}':
            depth -= 1
            recent = []
        elif depth == 0:
            if (len(recent) >= 2 and recent[-1] in ('=', '?=')
                    and _NAME.fullmatch(recent[-2]) and token not in ('=', '?=')):
                yield recent[-2], match.start(), match.end(), token
                recent = []
            else:
                recent.append(token)
                recent = recent[-2:]


def top_scalar(text, key):
    for name, _, _, value in scalar_fields(text):
        if name == key and re.fullmatch(r'\w+', value):
            return value
    return None
