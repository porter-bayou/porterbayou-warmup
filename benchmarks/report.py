"""Recompute the ATM10 comparison from the published CSVs. Python 3.9+, no packages."""

import csv
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent


def read_csv(name):
    with (HERE / name).open(encoding='utf-8', newline='') as file:
        yield from csv.DictReader(file)


def tick_gaps(rows):
    last = {}
    longest = {}
    admission = {}
    for row in read_csv('ticks.csv'):
        key = row['run'], int(row['join'])
        tick, timestamp = int(row['tick']), int(row['elapsed_ms'])
        if key in last:
            previous_tick, previous_ms = last[key]
            if tick != previous_tick + 1 or timestamp < previous_ms:
                raise ValueError(f'Discontinuous tick trace: {key} at tick {tick}')
            longest[key] = max(longest.get(key, 0), timestamp - previous_ms)
            if key[1] == 1:
                boot = rows[key[0]]
                login = int(boot['first_login_offset_ms'])
                if previous_ms <= login < timestamp:
                    if login + int(boot['first_admit_ms']) > timestamp:
                        raise ValueError(f'Admission spans multiple intervals: {key}')
                    admission[key[0]] = timestamp - previous_ms
        last[key] = tick, timestamp
    return longest, admission


def measurements():
    rows = {}
    for row in read_csv('atm10.csv'):
        name = row['run']
        if name in rows:
            raise ValueError(f'Duplicate run: {name}')
        rows[name] = row
    gaps, admission = tick_gaps(rows)
    for name, row in rows.items():
        if admission[name] != int(row['first_login_gap_ms']):
            raise ValueError(f'Admission interval does not match trace: {name}')
        for n, phase in enumerate(('first', 'repeat'), start=1):
            if gaps.pop((name, n)) != int(row[f'{phase}_gap_ms']):
                raise ValueError(f'Gap does not match trace: {name}, join {n}')
    if gaps:
        raise ValueError(f'Unmatched traces: {list(gaps)}')
    return rows


def compare(label, stock, warm):
    print(f'\n{label} ({len(stock)} stock, {len(warm)} Warmup)')
    print(f'{"Timing":<24} {"Stock (s)":>10} {"Warmup (s)":>11} {"Delta (s)":>11} {"Change":>9}')
    for key in ('first_collect_ms', 'first_admit_ms', 'first_login_gap_ms', 'first_gap_ms', 'first_world_ms',
                'first_client_jei_ms', 'first_tick_ms', 'repeat_world_ms', 'repeat_gap_ms',
                'repeat_collect_ms', 'reload_collect_ms'):
        if any(not row[key] for row in stock + warm):
            continue
        a, b = (median(int(row[key]) for row in group) for group in (stock, warm))
        change = f'{(b-a)/a:+.1%}' if a else '—'
        print(f'{key[:-3]:<24} {a/1000:>10.3f} {b/1000:>11.3f} {(b-a)/1000:>+11.3f} {change:>9}')


if __name__ == '__main__':
    data = measurements()
    compare('Release check: 0.2.0', [data['S4']], [data['R1']])
    compare('Earlier 0.1.1: medians', [data[k] for k in ('S1', 'S2', 'S3')],
            [data[k] for k in ('W1', 'W2', 'W3')])
