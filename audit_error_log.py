"""Stream CK3 errors; keep counts and bounded examples instead of dumping logs."""
from collections import Counter
from pathlib import Path
import argparse
import re


def audit(path, max_examples=1, max_chars=2400):
    counts = Counter()
    examples = {}
    entry = []
    size = 0
    relevant = False

    def finish():
        if not relevant or not entry:
            return
        block = ''.join(entry)
        error = re.search(r'^  Error: (.*)', block, re.M)
        key = error[1] if error else block.splitlines()[0].split(']: ', 1)[-1]
        counts[key] += 1
        samples = examples.setdefault(key, [])
        if len(samples) < max_examples:
            samples.append(block[:max_chars])

    with path.open(encoding='utf-8-sig', errors='replace') as handle:
        for line in handle:
            if re.match(r'^\[\d\d:\d\d:\d\d\]', line):
                finish()
                entry, size, relevant = [], 0, False
            relevant |= bool(re.search(r'yongle|YONGLE|ttidol|ttworld|TTWORLD|Regiment\.MakeScope', line))
            # Scan all lines for ownership, but bound retained text per entry.
            if size < max_chars:
                fragment = line[:max_chars - size]
                entry.append(fragment)
                size += len(fragment)
        finish()
    return counts, examples


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--log', type=Path, default=Path.home() / 'Documents/Paradox Interactive/Crusader Kings III/logs/error.log')
    parser.add_argument('--output', type=Path, default=Path(__file__).parent / 'diagnostics/latest-own-errors.txt')
    args = parser.parse_args()
    counts, examples = audit(args.log)
    rows = [f'Log: {args.log}', f'Unique mod-related errors: {len(counts)}', '']
    for key, count in counts.most_common():
        rows += [f'{count} | {key}', *examples[key], '']
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text('\n'.join(rows), encoding='utf-8')
    print(f'{sum(counts.values())} entries; {len(counts)} unique signatures. Report: {args.output}')
    for key, count in counts.most_common(12):
        print(f'{count:>6} | {key[:200]}')
