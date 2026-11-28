"""Source discovery shared by generators; no business-module dependencies."""
from pathlib import Path

def release_roots(game, mod):
    """Published core must not vendor scripts from the builder's subscriptions.

    Keep active_roots for read-only profile audits. Any future optional
    compatibility package needs explicit dependencies and its own output.
    """
    return [(game, [])]


def effective_files(roots, category):
    result = {}
    for root, replace in roots:
        for prefix in replace:
            prefix = prefix.replace('\\', '/').rstrip('/') + '/'
            result = {k: v for k, v in result.items() if not (category + '/' + k).startswith(prefix)}
        directory = root / category
        if directory.exists():
            for file in sorted(directory.rglob('*.txt')):
                result[file.relative_to(directory).as_posix()] = file
    return result


