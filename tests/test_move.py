"""Browser tests: move, turn and mirror keep the connections (rubber band and bridge wires).

Each case loads a sheet, does the action, and compares the connections: each element pin and its net,
read from the netlist. Then it checks for diagonal or covered wires, lost labels, grounds and ports,
and an exact undo and redo. Run: python3 tests/test_move.py (needs Playwright for Python and Chrome).
"""
import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_page as T  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

PINS_BY_LETTER = {'R': 2, 'C': 2, 'L': 2, 'D': 2, 'V': 2, 'I': 2, 'Q': 3, 'M': 4}   # spec 4.2, MOSFET with bulk
SETTLE_MS = 400
results = []


def check(name, ok, info=''):
    results.append(ok)
    print(('PASS ' if ok else 'FAIL ') + name + ('' if ok else ' ' + str(info)))


def connections(text):
    """Return the nets as sets of 'SECTION/ELEMENT.n' pins. Net names can change; the groups must not."""
    section, nets = '?', {}
    for line in text.splitlines():
        if not line or line.startswith('*'):
            continue
        tok = line.split()
        if tok[0].lower() == '.subckt':
            section = tok[1]
            continue
        if tok[0].startswith('.'):
            continue
        letter = tok[0][0]
        count = PINS_BY_LETTER.get(letter, len(tok) - 2)
        for j, net in enumerate(tok[1:1 + count]):
            key = (section, net) if net != '0' else ('', '0')
            nets.setdefault(key, set()).add(f'{section}/{tok[0]}.{j}')
    return sorted(sorted(v) for v in nets.values())


def bad_wires(sheet):
    ws = [(tuple(w['a']), tuple(w['b'])) for w in sheet['wires']]
    diagonal = [w for w in ws if w[0][0] != w[1][0] and w[0][1] != w[1][1]]
    norm = [tuple(sorted(w)) for w in ws]
    duplicate = len(norm) != len(set(norm))
    return diagonal, duplicate


def part(ref, typ, x, y, rot=0, mirror=False):
    return dict(ref=ref, type=typ, x=x, y=y, rot=rot, mirror=mirror, value='1k')


def sheet(parts, wires=(), labels=(), grounds=(), name='MAIN'):
    return dict(schema=1, name=name, parts=list(parts), wires=[dict(a=list(a), b=list(b)) for a, b in wires],
                labels=list(labels), grounds=[dict(x=x, y=y, rot=0) for x, y in grounds], ports=[])


def label(name, x, y):
    return dict(name=name, x=x, y=y, rot=0)


NPN_BIAS = sheet([part('Q1', 'NPN', 14, 10), part('RC', 'R', 16, 4, 1), part('RB', 'R', 8, 10), part('RE', 'R', 16, 16, 1)],
                 [((16, 6), (16, 8)), ((10, 10), (12, 10)), ((16, 12), (16, 14))], [label('VCC', 16, 2)], [(16, 18), (6, 10)])

# (name, sheet or None for the sample circuit, sheet ID, actions)
CASES = [
    ('turn a resistor between two wires', sheet([part('R0', 'R', 2, 10), part('R1', 'R', 10, 10), part('R2', 'R', 18, 10)],
     [((4, 10), (8, 10)), ((12, 10), (16, 10))], grounds=[(0, 10), (20, 10)]), 's_main', [('click', [(10, 10)]), ('key', ' ')]),
    ('sample AMP: turn R1', None, 's_amp', [('click', [(8, 12)]), ('key', ' ')]),
    ('sample MAIN: turn the sheet block X1', None, 's_main', [('click', [(16, 9)]), ('key', ' ')]),
    ('NPN bias: drag Q1 diagonally', NPN_BIAS, 's_main', [('click', [(14, 10)]), ('drag', (14, 10), (18, 13))]),
    ('NPN bias: turn Q1', NPN_BIAS, 's_main', [('click', [(14, 10)]), ('key', ' ')]),
    ('mirror a diode in parallel with a resistor', sheet([part('D1', 'D', 10, 10), part('R2', 'R', 10, 16)],
     [((8, 10), (8, 16)), ((12, 10), (12, 16))]), 's_main', [('click', [(10, 10)]), ('key', 'x')]),
    ('turn two selected resistors with touching pins', sheet([part('R1', 'R', 10, 10), part('R2', 'R', 14, 10)],
     labels=[label('A', 16, 10)], grounds=[(8, 10)]), 's_main', [('click', [(10, 10), (14, 10)]), ('key', ' ')]),
    ('turn two selected resistors with a wire between them', sheet([part('R1', 'R', 10, 10), part('R2', 'R', 20, 10)],
     [((12, 10), (18, 10))], [label('A', 22, 10)], [(8, 10)]), 's_main', [('click', [(10, 10), (20, 10)]), ('key', ' ')]),
    ('sample MAIN: turn V1 with its selected ground', None, 's_main', [('click', [(6, 12), (6, 14.6)]), ('key', ' ')]),
    ('sample AMP: drag U1 with the selected port OUT', None, 's_amp', [('click', [(20, 10), (28, 10)]), ('drag', (20, 10), (20, 13))]),
    ('drag a wire with a pin and a label on its inner part', sheet([part('R9', 'R', 14, 6, 1)], [((10, 4), (20, 4))],
     [label('A', 17, 4)], [(14, 8)]), 's_main', [('click', [(12, 4)]), ('drag', (12, 4), (12, 1))]),
    ('drag a label that is on a pin and a wire end', sheet([part('R1', 'R', 10, 10), part('R2', 'R', 20, 10)],
     [((12, 10), (18, 10))], [label('A', 12, 10)], [(8, 10)]), 's_main', [('click', [(12, 10)]), ('drag', (12, 10), (14, 10))]),
    ('sample MAIN: drag the ground of V1 alone', None, 's_main', [('click', [(6, 14.6)]), ('drag', (6, 14.6), (3, 17.6))]),
    ('drag a pin that is on a wire end and on a fixed pin', sheet([part('R1', 'R', 10, 10), part('R2', 'R', 14, 10)],
     [((12, 10), (12, 4))], [label('T', 12, 4)]), 's_main', [('click', [(10, 10)]), ('drag', (10, 10), (10, 13))]),
]


async def run_case(browser, name, sh, sid, actions):
    errs = []
    ctx, pg = await T.setup(browser, errs)
    await pg.locator('#md button:has-text("Load the sample circuit")').click()
    await pg.wait_for_timeout(SETTLE_MS)
    if sh is not None:
        if sid == 's_amp':
            sh = dict(sh, name='AMP')
        await pg.evaluate(f"__cw('sheets/{sid}', r => {{ Object.assign(r, {json.dumps(sh)}); }})")
        await pg.wait_for_timeout(SETTLE_MS)
    await pg.locator(f'#sheetList li[data-sid="{sid}"]').click()
    await T.fixed_view(pg)
    sh0 = (await T.state(pg))['work']['sheets'][sid]
    n0 = await pg.evaluate('miniSpice.netlist()')
    edits = 0
    for a in actions:
        if a[0] == 'click':
            for j, (x, y) in enumerate(a[1]):
                sx, sy = await pg.evaluate(f'miniSpice.toScreen({x}, {y})')
                if j:
                    await pg.keyboard.down('Shift')
                await pg.mouse.click(sx, sy)
                if j:
                    await pg.keyboard.up('Shift')
                await pg.wait_for_timeout(60)
        elif a[0] == 'drag':
            await T.drag_world(pg, a[1], a[2])
            edits += 1
        elif a[0] == 'key':
            await pg.keyboard.press(a[1])
            edits += 1
        await pg.wait_for_timeout(100)
    sh1 = (await T.state(pg))['work']['sheets'][sid]
    n1 = await pg.evaluate('miniSpice.netlist()')
    diagonal, duplicate = bad_wires(sh1)
    lost = [k for k in ('labels', 'grounds', 'ports') if len(sh0.get(k, [])) != len(sh1.get(k, []))]
    check(name + ': same connections', connections(n0['text']) == connections(n1['text']), n1['text'])
    check(name + ': no new errors or warnings', n0['errors'] == n1['errors'] and n0['warnings'] == n1['warnings'], (n1['errors'], n1['warnings']))
    check(name + ': no diagonal or duplicate wires, nothing lost', not diagonal and not duplicate and not lost, (diagonal, duplicate, lost))
    await pg.keyboard.press('Escape')
    for _ in range(edits):
        await pg.keyboard.press('Control+z')
        await pg.wait_for_timeout(60)
    check(name + ': undo is exact', (await T.state(pg))['work']['sheets'][sid] == sh0)
    for _ in range(edits):
        await pg.keyboard.press('Control+y')
        await pg.wait_for_timeout(60)
    check(name + ': redo is exact', (await T.state(pg))['work']['sheets'][sid] == sh1)
    check(name + ': no page errors', not errs, errs)
    await ctx.close()


async def main():
    async with async_playwright() as p:
        browser = await p.chromium.launch(executable_path=T.CHROME, args=['--no-sandbox'])
        for name, sh, sid, actions in CASES:
            await run_case(browser, name, sh, sid, actions)
        await browser.close()
    print(f'{sum(results)}/{len(results)} passed')
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
