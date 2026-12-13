"""Solve the fixed public work orders from their text, without reading the key."""

import json
from pathlib import Path


def above(numerator, divisor):
    """Round up to a whole pack, time interval, or block."""
    return -(-numerator // divisor)


def decision(job, x):
    # Each formula uses the quantities given in the corresponding job brief.
    if job == 'con03':
        n = above(6 * x + 4 - 17, 8)
        return n, 'quote' if n > 5 else 'order'
    if job == 'fin01':
        n = 1290 - 345 - x
        return n, 'call' if n >= 800 else 'email'
    if job == 'hos02':
        n = 2 * 160 * x // 100
        return n, 'desk' if n <= 65 else 'manager'
    if job == 'ops02':
        n = above(112 - 16, x)
        return n, 'send' if n <= 8 else 'split'
    if job == 'rea05':
        n = x - 835 - 240
        return n, 'book' if n >= 425 else 'defer'
    if job == 'hom02':
        n = 35 + 18 + x
        return n, 'keep' if n <= 70 else 'rebook'
    if job == 'mkt03':
        n = (x - 1385) // 6
        return n, 'pause' if n < 100 else 'run'
    if job == 'law06':
        n = 3 * (46 - 5 - x)
        return n, 'standard' if n <= 100 else 'oversize'
    if job == 'gap04':
        n = above(24 * x - 57, 10)
        return n, 'local' if n <= 4 else 'supplier'
    if job == 'ext08':
        n = 5 * 24 * (100 - x) // 100
        return n, 'free' if n >= 100 else 'paid'
    if job == 'ext15':
        n = (16 * 60 + 55) - (8 * 60 + 10) - x
        return n, 'review' if n > 480 else 'post'
    if job == 'ext18':
        n = (195 - 15) // x
        return n, 'keep' if n >= 7 else 'waitlist'
    if job == 'ext23':
        n = 12 * above(1825 - x, 100)
        return n, 'autopay' if n <= 60 else 'review'
    if job == 'ext26':
        n = above(118 - 6, x)
        return n, 'queue' if n <= 5 else 'stage'
    if job == 'gap11':
        n = x - 29 - 9
        return n, 'accept' if n >= 12 else 'rescope'
    raise ValueError('Unknown job ' + job)


def solve(orders):
    results = {}
    for section in orders.strip().split('\n\n'):
        header, _brief, *rows = section.splitlines()
        job, account, day, _unit = header.split(' | ')
        account = account.removeprefix('account ')
        day = int(day.removeprefix('decision day '))
        eligible = []
        for line in rows:
            code, owner, when, state, amount = line.split()
            if owner == account and state != 'draft' and int(when) <= day:
                eligible.append((int(when), code, state, amount))
        if not eligible or max(eligible)[2] == 'withdrawn':
            results[job] = ['none', None, 'ask']
            continue
        _, code, status, amount = max(eligible)
        assert status == 'approved'
        results[job] = [code, *decision(job, int(amount))]
    return results


if __name__ == '__main__':
    answer = solve(Path('/app/orders.txt').read_text())
    Path('/app/answer.json').write_text(json.dumps(answer) + '\n')
