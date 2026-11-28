"""Checked, source-preserving edits; no file I/O or business-module imports."""
import re
from dataclasses import dataclass
from script_blocks import block, blocks


class PatchError(ValueError):
    """An anchor changed or became ambiguous; the patch must not run."""


@dataclass(frozen=True)
class PatchContext:
    source: str
    stage: str

    def replace(self, text, old, new, *, expected, count=None):
        if not self.source or not self.stage:
            raise ValueError('Patch context requires source and stage')
        if not old or type(expected) is not int or expected < 1:
            raise ValueError('Patch requires a nonempty anchor and positive expected count')
        if count is not None and (type(count) is not int or not 1 <= count <= expected):
            raise ValueError('Partial replacement count must be between 1 and expected')
        actual = text.count(old)
        if actual != expected:
            anchor = next((line.strip() for line in old.splitlines() if line.strip()),
                          repr(old))[:100]
            raise PatchError(
                f'{self.source} [{self.stage}]: expected {expected} match(es), '
                f'found {actual}; anchor={anchor!r}')
        return text.replace(old, new) if count is None else text.replace(old, new, count)

    def replace_regex(self, text, pattern, replacement, *, expected, flags=0, count=None):
        """Check all regex matches before evaluating a replacement callback."""
        if not self.source or not self.stage:
            raise ValueError('Patch context requires source and stage')
        if type(expected) is not int or expected < 0:
            raise ValueError('Regex patch requires an explicit nonnegative match count')
        if count is not None and (type(count) is not int or not 1 <= count <= expected):
            raise ValueError('Partial replacement count must be between 1 and expected')
        compiled = re.compile(pattern, flags)
        if not compiled.pattern:
            raise ValueError('Regex patch requires a nonempty pattern')
        actual = sum(1 for _ in compiled.finditer(text))
        if actual != expected:
            raise PatchError(f'{self.source} [{self.stage}]: expected {expected} regex '
                             f'match(es), found {actual}; pattern={compiled.pattern[:100]!r}')
        return compiled.sub(replacement, text, count=0 if count is None else count)

    def once(self, text, old, new):
        return self.replace(text, old, new, expected=1)

    def gate_fields(self, text, fields):
        """Prefix optional native condition fields (zero or one of each)."""
        entries = list(blocks(text))
        edits = []
        found = set()
        for field in fields:
            actual = sum(name == field for name, *_ in entries)
            if actual > 1:
                raise PatchError(f'{self.source} [{self.stage}]: field {field!r}: '
                                 f'expected zero or one block, found {actual}')
        for name, _, opening, _ in entries:
            if name in fields:
                edits.append((opening + 1, '\n        ' + fields[name] + '\n'))
                found.add(name)
        for point, value in reversed(edits):
            text = text[:point] + value + text[point:]
        for name, gate in fields.items():
            if name not in found:
                text = f'\n    {name} = {{ {gate} }}\n' + text
        return text

    def replace_in_block(self, text, key, old, new, *, expected, count=None):
        _, _, content = block(text, key, source=self.source, stage=self.stage)
        updated = self.replace(content, old, new, expected=expected, count=count)
        return self.replace_block(text, key, updated, body_only=True)

    def replace_block(self, text, key, replacement, *, body_only=False):
        start, end, _ = block(text, key, source=self.source, stage=self.stage,
                              leading_blanks=False)
        if body_only:
            opening = next(opening for name, _, opening, _ in blocks(text) if name == key)
            start, end = opening + 1, end - 1
        return text[:start] + replacement + text[end:]


def replace_once(text, old, new, *, source, stage):
    return PatchContext(str(source), stage).once(text, old, new)
