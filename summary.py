"""Sanity-check and print the matched post-verification comparison."""
import csv
from pathlib import Path
from statistics import mean


def read(path):
    with Path(path).open(newline='') as f:
        return list(csv.DictReader(f))


rows = read('iseda2027-compare/per_design.csv')
policies = read('iseda2027-compare/policies.csv')
designs = set(Path('tasklist').read_text().split())
assert len(designs) == 8
assert len(rows) == 80
assert {(r['design'], r['policy']) for r in rows} == {
    (d, p) for d in designs for p in 'BLPRGHWADS'
}
implementations = {(r['design'], r['source']) for r in rows}
assert len(implementations) == 29
print(f'{len(designs)} designs, {len(rows)} cases, {len(implementations)} physical implementations')
checks = {r['policy']: r['checks'] for r in read('external/summary.csv') + read('dsize/summary.csv')}
print('policy   gain     reroutes  rollback  checks')
for row in policies:
    p = row['policy']
    selected = [r for r in rows if r['policy'] == p]
    gain = mean(100 * (1 - float(r['final_ps']) / float(r['base_ps'])) for r in selected)
    assert abs(gain - float(row['retained_pct'])) < 1e-8
    assert sum(int(r['edits']) > 0 for r in selected) == int(row['reroutes'])
    assert sum(r['decision'] == 'rollback' for r in selected) == int(row['rollback'])
    print(f"{p:6} {gain:6.2f}% {row['reroutes']:>9} {row['rollback']:>9} {checks.get(p, '-'):>7}")
