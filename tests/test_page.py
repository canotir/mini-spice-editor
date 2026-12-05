"""Browser tests for the mini-spice page (headless Chrome, mock database).

Run: python3 tests/test_page.py   (needs Playwright for Python and Chrome at /usr/bin/google-chrome)
The mock database is tests/mock.js. Each check prints PASS or FAIL.
"""
import asyncio
import json
import os
import sys

from playwright.async_api import async_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
URL = 'file://' + os.path.join(HERE, '..', 'skill', 'mini-spice', 'assets', 'index.html')
MOCK = os.path.join(HERE, 'mock.js')
CHROME = os.environ.get('CHROME', '/usr/bin/google-chrome')
results = []


def check(name, cond, info=''):
    results.append((name, bool(cond)))
    print(('PASS ' if cond else 'FAIL ') + name + (f'  [{info}]' if info and not cond else ''))


# Claude-side helper: the write procedure of spec 8.1 (history first, then the record).
CLAUDE_JS = """
window.__cw = (path, mutate, cs) => {
  const cur = __store.get(path); const hid = path === 'meta/project' ? 'project' : path.split('/')[1];
  if (cur) __store.set('history/' + hid + '@' + cur.rev, { unit: path, rev: cur.rev, record: cur });
  const rec = JSON.parse(JSON.stringify(cur || {})); mutate(rec);
  rec.rev = (cur ? cur.rev : 0) + 1; rec.by = 'claude'; rec.at = new Date().toISOString(); rec.changeset = cs || null; delete rec.byUser;
  __store.set(path, rec); __notify(); return rec.rev;
};
window.__get = k => __store.get(k);
window.__hist = unit => [...__store.entries()].filter(([k, v]) => k.startsWith('history/') && v.unit === unit).map(([k, v]) => v.rev).sort((a, b) => a - b);
"""


async def setup(b, errs, mock=True, init=''):
    ctx = await b.new_context(viewport={'width': 1400, 'height': 820})
    if init:
        await ctx.add_init_script(script=init)
    if mock:
        await ctx.add_init_script(path=MOCK)
        await ctx.add_init_script(script=CLAUDE_JS)
    pg = await ctx.new_page()
    pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(URL)
    await pg.wait_for_timeout(500 if mock else 3500)
    return ctx, pg


async def fixed_view(pg):
    await pg.evaluate('miniSpice.setView(60, 40, 1.5)')


async def state(pg):
    return await pg.evaluate('miniSpice.state()')


async def click_world(pg, x, y, dbl=False):
    sx, sy = await pg.evaluate(f'miniSpice.toScreen({x}, {y})')
    if dbl:
        await pg.mouse.dblclick(sx, sy)
    else:
        await pg.mouse.click(sx, sy)
    await pg.wait_for_timeout(60)


async def drag_world(pg, a, b):
    sx, sy = await pg.evaluate(f'miniSpice.toScreen({a[0]}, {a[1]})')
    tx, ty = await pg.evaluate(f'miniSpice.toScreen({b[0]}, {b[1]})')
    await pg.mouse.move(sx, sy)
    await pg.mouse.down()
    await pg.mouse.move((sx + tx) / 2, (sy + ty) / 2, steps=3)
    await pg.mouse.move(tx, ty, steps=3)
    await pg.mouse.up()
    await pg.wait_for_timeout(80)


async def save(pg, wait=400):
    await pg.keyboard.press('Control+s')
    await pg.wait_for_timeout(wait)


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=CHROME, args=['--no-sandbox'])
        errs = []

        # ---------- empty database: welcome, sample, first save ----------
        ctx, pg = await setup(b, errs)
        check('welcome dialog on an empty project', await pg.locator('#md:not([hidden]) >> text=Load the sample circuit').count() == 1)
        await pg.locator('#md button:has-text("Load the sample circuit")').click()
        await pg.wait_for_timeout(600)
        await fixed_view(pg)
        proj = await pg.evaluate("__get('meta/project')")
        main_ = await pg.evaluate("__get('sheets/s_main')")
        check('project and sheets written with rev 1', proj and proj['rev'] == 1 and main_['rev'] == 1 and main_['by'] == 'you' and main_['byUser'] == 'u1')
        net = await pg.evaluate("__get('netlist/main')")
        check('netlist record written after the save', net and net['ok'] and net['algo'] == 1 and '.subckt AMP IN OUT' in net['text'])
        check('netlist sources match the units', net['sources'] == {'project': 1, 'sheets': {'s_amp': 1, 's_main': 1}, 'models': {}}, net['sources'])
        live = await pg.evaluate('miniSpice.netlist().text')
        check('database netlist equals the live netlist', live == net['text'])
        check('status shows project synced and netlist current', 'Project synced' in await pg.locator('#stMode').inner_text()
              and 'current' in await pg.locator('#stNet').inner_text())

        # ---------- place a part, edit its value, save, history ----------
        await pg.keyboard.press('r')
        await click_world(pg, 36, 20)
        await pg.keyboard.press('Escape')
        st = await state(pg)
        parts = st['work']['sheets']['s_main']['parts']
        check('R key and click place R1 at the grid point', any(q['ref'] == 'R1' and q['x'] == 36 and q['y'] == 20 for q in parts), parts[-1])
        await click_world(pg, 36, 20)
        await pg.fill('#insp input[name="value"]', '4k7')
        await pg.press('#insp input[name="value"]', 'Enter')
        await pg.wait_for_timeout(100)
        st = await state(pg)
        r1 = [q for q in st['work']['sheets']['s_main']['parts'] if q['ref'] == 'R1'][0]
        check('inspector edits the value', r1['value'] == '4k7')
        check('unsaved marker in the sheet list', await pg.locator('#sheetList li[data-sid="s_main"] .dot').count() == 1)
        await save(pg)
        rec = await pg.evaluate("__get('sheets/s_main')")
        check('save writes rev 2', rec['rev'] == 2)
        check('history keeps the old revision', await pg.evaluate("__hist('sheets/s_main')") == [1])
        net = await pg.evaluate("__get('netlist/main')")
        check('netlist updated with the new part', 'R1 N1 N2 4.7k' in net['text'] and net['sources']['sheets']['s_main'] == 2, net['text'][-200:])
        for i in range(6):
            await pg.keyboard.press('r')
            await click_world(pg, 4 + 6 * i, 40)
            await pg.keyboard.press('Escape')
            await save(pg, 300)
        check('history keeps the last 5 revisions', await pg.evaluate("__hist('sheets/s_main')") == [3, 4, 5, 6, 7], await pg.evaluate("__hist('sheets/s_main')"))

        # ---------- wires and net names ----------
        await pg.keyboard.press('w')
        await click_world(pg, 38, 20)          # R1 pin 2
        await click_world(pg, 42, 24, dbl=True)  # the first click adds the point, the second ends the wire
        await pg.keyboard.press('Escape')
        st = await state(pg)
        ws = st['work']['sheets']['s_main']['wires']
        check('wire tool draws two orthogonal segments', {'a': [38, 20], 'b': [42, 20]} in ws and {'a': [42, 20], 'b': [42, 24]} in ws, ws[-3:])
        await click_world(pg, 40, 20)
        insp = await pg.locator('#insp').inner_text()
        check('click on a wire shows its net name', 'Net: N2' in insp.replace('\n', ' '), insp)
        await pg.keyboard.press('Control+z')
        await pg.wait_for_timeout(100)
        st = await state(pg)
        check('undo removes the wire segments', {'a': [38, 20], 'b': [42, 20]} not in st['work']['sheets']['s_main']['wires'])
        await pg.keyboard.press('Control+y')
        await pg.wait_for_timeout(100)
        st = await state(pg)
        check('redo restores the segments', {'a': [38, 20], 'b': [42, 20]} in st['work']['sheets']['s_main']['wires'] and {'a': [42, 20], 'b': [42, 24]} in st['work']['sheets']['s_main']['wires'])
        await save(pg)

        # ---------- move a part: wires stretch and stay orthogonal ----------
        before = (await pg.evaluate('miniSpice.netlist()'))['text']
        await pg.keyboard.press('Escape')
        await drag_world(pg, (28, 10), (31, 13))        # R3 in MAIN (its centre)
        st = await state(pg)
        r3 = [q for q in st['work']['sheets']['s_main']['parts'] if q['ref'] == 'R3'][0]
        ws = st['work']['sheets']['s_main']['wires']
        diag = [w for w in ws if w['a'][0] != w['b'][0] and w['a'][1] != w['b'][1]]
        check('drag moves the part', (r3['x'], r3['y']) == (31, 13), r3)
        check('stretched wires stay orthogonal', not diag, diag)
        after = (await pg.evaluate('miniSpice.netlist()'))['text']
        check('the netlist after the move has the same connections', before == after, after)
        gnd = st['work']['sheets']['s_main']['grounds']
        check('a ground on a moved pin moves with it', {'x': 31, 'y': 15, 'rot': 0} in gnd, gnd)
        await pg.keyboard.press('Control+z')
        await pg.wait_for_timeout(100)

        # ---------- trackpad and mouse: scroll pans, pinch zooms ----------
        await fixed_view(pg)
        sx, sy = await pg.evaluate('miniSpice.toScreen(20, 20)')
        await pg.mouse.move(sx, sy)
        await pg.mouse.wheel(30, 50)
        await pg.wait_for_timeout(100)
        v = (await state(pg))['view']
        check('two-finger scroll pans the view and keeps the zoom', (v['x'], v['y'], v['z']) == (30, -10, 1.5), v)
        w0 = await pg.evaluate('miniSpice.toScreen(20, 20)')
        await pg.mouse.move(w0[0], w0[1])
        await pg.keyboard.down('Control')
        await pg.mouse.wheel(0, -20)
        await pg.keyboard.up('Control')
        await pg.wait_for_timeout(100)
        v = (await state(pg))['view']
        w1 = await pg.evaluate('miniSpice.toScreen(20, 20)')
        check('pinch (Ctrl + wheel) zooms in around the pointer', v['z'] > 1.5 and abs(w1[0] - w0[0]) < 1 and abs(w1[1] - w0[1]) < 1, (v, w0, w1))
        await pg.keyboard.down('Shift')
        await pg.mouse.wheel(0, 40)
        await pg.keyboard.up('Shift')
        await pg.wait_for_timeout(100)
        v2 = (await state(pg))['view']
        check('Shift + wheel pans sideways', v2['x'] == v['x'] - 40 and v2['y'] == v['y'], (v, v2))
        await pg.evaluate("""(() => { const cv = document.getElementById('cv'); const ev = (t, sc) => { const e = new Event(t, { cancelable: true }); e.scale = sc; e.clientX = 400; e.clientY = 300; cv.dispatchEvent(e); };
          ev('gesturestart', 1); ev('gesturechange', 2); ev('gestureend', 2); })()""")
        v3 = (await state(pg))['view']
        check('Safari pinch gesture zooms', abs(v3['z'] - min(8, v2['z'] * 2)) < 1e-9, (v2, v3))
        await pg.keyboard.press('-')
        check('minus key zooms out', abs((await state(pg))['view']['z'] - v3['z'] / 1.25) < 1e-9)
        await fixed_view(pg)

        # ---------- moving, turning and mirroring keep the connections ----------
        async def keeps(name, sid, action, steps=1):
            await pg.locator(f'#sheetList li[data-sid="{sid}"]').click()
            await fixed_view(pg)
            n0 = (await pg.evaluate('miniSpice.netlist()'))['text']
            await action()
            st = await state(pg)
            n1 = (await pg.evaluate('miniSpice.netlist()'))['text']
            diag = [w for w in st['work']['sheets'][sid]['wires'] if w['a'][0] != w['b'][0] and w['a'][1] != w['b'][1]]
            check(name, n0 == n1 and not diag, (n1 if n0 != n1 else '') + (f' diagonal: {diag}' if diag else ''))
            await pg.keyboard.press('Escape')
            for _ in range(steps):              # undo exactly the edits of this case
                await pg.keyboard.press('Control+z')
            await pg.wait_for_timeout(100)
        async def turn_r3():
            await click_world(pg, 28, 10)
            await pg.keyboard.press(' ')
        async def mirror_u1():
            await click_world(pg, 20, 10)
            await pg.keyboard.press('x')
        async def drag_twice():
            await drag_world(pg, (18, 16), (18, 18))
            await drag_world(pg, (18, 18), (21, 19))
        async def with_wire():
            await click_world(pg, 28, 10)
            sx, sy = await pg.evaluate('miniSpice.toScreen(21, 8)')
            await pg.keyboard.down('Shift')
            await pg.mouse.click(sx, sy)
            await pg.keyboard.up('Shift')
            await drag_world(pg, (28, 10), (28, 13))
        await keeps('turn (Space) keeps the connections', 's_main', turn_r3)
        await keeps('mirror (X) keeps the connections', 's_amp', mirror_u1)
        await keeps('two drags in a row keep the connections', 's_amp', drag_twice, steps=2)
        await keeps('a selected wire keeps its end on a part that stays', 's_main', with_wire)
        await pg.evaluate("__cw('sheets/s_main', r => { r.parts.push({ ref: 'C9', type: 'C', x: 9, y: 10, rot: 1, mirror: false, value: '1n' }); r.grounds.push({ x: 9, y: 12, rot: 0 }); })")
        await pg.wait_for_timeout(300)
        await keeps('a pin in the middle of a wire stays connected', 's_main', lambda: drag_world(pg, (9, 10), (9, 13)))
        await pg.evaluate("__cw('sheets/s_main', r => { r.parts = r.parts.filter(p => p.ref !== 'C9'); r.grounds = r.grounds.filter(g => !(g.x === 9 && g.y === 12)); })")
        await pg.wait_for_timeout(300)
        await pg.locator('#sheetList li[data-sid="s_main"]').click()

        # ---------- hierarchy: open a block, sheet path ----------
        await click_world(pg, 16, 8, dbl=True)            # block X1
        await pg.wait_for_timeout(200)
        st = await state(pg)
        check('double-click on a block opens the child sheet', st['cur'] == 's_amp' and len(st['path']) == 2)
        check('sheet path shows both sheets', 'MAIN' in await pg.locator('#crumbs').inner_text() and 'AMP' in await pg.locator('#crumbs').inner_text())
        await pg.locator('#crumbs button').first.click()
        await pg.wait_for_timeout(100)
        await fixed_view(pg)
        check('sheet path goes back up', (await state(pg))['cur'] == 's_main')

        # ---------- remote change from Claude without local edits ----------
        await pg.evaluate("__cw('sheets/s_amp', r => { r.parts.find(p => p.ref === 'R2').value = '220k'; })")
        await pg.wait_for_timeout(2200)
        st = await state(pg)
        r2 = [q for q in st['work']['sheets']['s_amp']['parts'] if q['ref'] == 'R2'][0]
        check('remote change replaces the clean copy', r2['value'] == '220k' and not st['conflicts'])
        net = await pg.evaluate("__get('netlist/main')")
        check('page updates a stale netlist after a remote change', 'R2 N1 OUT 220k' in net['text'] and net['by'] == 'you'
              and net['sources']['sheets']['s_amp'] == (await pg.evaluate("__get('sheets/s_amp')"))['rev'])
        # Claude writes the same netlist, with the keys in another order: the page does not write again
        writes0 = await pg.evaluate("__writes.filter(w => w === 'netlist/main').length")
        await pg.evaluate("""(() => { const n = __get('netlist/main'); const s = n.sources;
          __store.set('netlist/main', { ...n, by: 'claude', sources: { models: s.models, sheets: Object.fromEntries(Object.entries(s.sheets).reverse()), project: s.project } }); __notify(); })()""")
        await pg.wait_for_timeout(2000)
        writes1 = await pg.evaluate("__writes.filter(w => w === 'netlist/main').length")
        check('no rewrite of a current netlist with keys in another order', writes1 == writes0)

        # ---------- remote change while there are local edits: conflict ----------
        await pg.keyboard.press('c')
        await click_world(pg, 10, 30)
        await pg.keyboard.press('Escape')
        await pg.evaluate("__cw('sheets/s_main', r => { r.parts.find(p => p.ref === 'R3').value = '22k'; })")
        await pg.wait_for_timeout(300)
        check('conflict bar shows', await pg.locator('#conflict:not([hidden])').count() == 1
              and 'Claude changed sheet MAIN' in await pg.locator('#conflictText').inner_text())
        rev_before = (await pg.evaluate("__get('sheets/s_main')"))['rev']
        await save(pg)
        check('save is refused during a conflict', (await pg.evaluate("__get('sheets/s_main')"))['rev'] == rev_before)
        await pg.locator('#btnMine').click()
        await save(pg)
        rec = await pg.evaluate("__get('sheets/s_main')")
        check('keep mine saves over the newer revision', rec['rev'] == rev_before + 1 and any(q['ref'] == 'C1' for q in rec['parts']))
        check('history has the revision of Claude', rev_before in await pg.evaluate("__hist('sheets/s_main')"))
        await pg.keyboard.press('c')
        await click_world(pg, 14, 30)
        await pg.keyboard.press('Escape')
        await pg.evaluate("__cw('sheets/s_main', r => { r.title = 'x'; })")
        await pg.wait_for_timeout(300)
        await pg.locator('#btnTheirs').click()
        await pg.wait_for_timeout(200)
        st = await state(pg)
        check('load theirs drops the local edits', not st['dirty'] and not st['conflicts']
              and not any(q['ref'] == 'C2' for q in st['work']['sheets']['s_main']['parts']))

        # ---------- safety banner ----------
        check('no banner for the sample', await pg.locator('#banner[hidden]').count() == 1)
        await pg.evaluate("__cw('sheets/s_main', r => { r.parts.find(p => p.ref === 'V1').value = 'SIN(0 325 50)'; })")
        await pg.wait_for_timeout(300)
        check('banner for a 325 V peak sine source', await pg.locator('#banner:not([hidden])').count() == 1
              and 'Dangerous voltage' in await pg.locator('#banner').inner_text())
        await pg.evaluate("__cw('sheets/s_main', r => { r.parts.find(p => p.ref === 'V1').value = '5'; r.labels.push({ name: 'MAINS_L', x: 0, y: 0 }); })")
        await pg.wait_for_timeout(300)
        check('banner for a mains net label', 'MAINS_L' in await pg.locator('#banner').inner_text())
        await pg.evaluate("__cw('sheets/s_main', r => { r.labels = r.labels.filter(l => l.name !== 'MAINS_L'); })")
        await pg.wait_for_timeout(300)

        # ---------- escaping of data from the database ----------
        await pg.evaluate("""__cw('meta/project', r => { r.title = '<img src=x onerror="window.__pwn=1">'; })""")
        await pg.evaluate("""__cw('sheets/s_main', r => { r.labels.push({ name: '<b onmouseover=x>', x: 2, y: 2 }); r.parts.push({ ref: 'R99', type: 'R', x: 50, y: 50, value: '<script>window.__pwn=1</script>' }); })""")
        await pg.evaluate("""__store.set('models/m_evil', { name: 'EVIL', kind: 'model', text: '.model EVIL D', license: '<img src=x onerror="window.__pwn=1">', rev: 1 }); __notify();""")
        await pg.wait_for_timeout(400)
        await pg.locator('#btnModels').click()
        await pg.wait_for_timeout(150)
        check('no script injection from records', not await pg.evaluate('window.__pwn') and await pg.locator('img').count() == 0)
        await pg.keyboard.press('Escape')
        check('incorrect label name is an error in the problems list', 'is not a correct name' in await pg.locator('#problems').inner_text())

        # ---------- models ----------
        await pg.locator('#btnModels').click()
        await pg.locator('#md button:has-text("Add a model")').click()
        await pg.wait_for_timeout(100)
        await pg.fill('#md textarea', '.subckt BAD A K\n.control\nshell ls\n.endc\n.ends')
        await pg.locator('#md select').first.select_option('subckt')
        await pg.locator('#md input').first.fill('MIT')
        await pg.locator('#md button:has-text("Keep")').click()
        check('model with .control is refused', 'not allowed' in await pg.locator('#md').inner_text() and await pg.locator('#md:not([hidden])').count() == 1)
        await pg.fill('#md textarea', '.model D1N_TEST D(IS=2n N=1.8)')
        await pg.locator('#md select').first.select_option('model')
        await pg.locator('#md button:has-text("Keep")').click()
        await pg.wait_for_timeout(100)
        st = await state(pg)
        check('valid model is kept', 'm_d1n_test' in st['work']['models'] and st['work']['models']['m_d1n_test']['license'] == 'MIT')

        # ---------- exports ----------
        await pg.locator('#btnExport').click()
        await pg.wait_for_timeout(100)
        txt = await pg.locator('#md textarea').input_value()
        check('export shows the netlist', txt.startswith('* ') or 'errors' in txt)
        await pg.locator('#md button:has-text("BOM")').click()
        bom = await pg.locator('#md textarea').input_value()
        check('BOM has hierarchical references', bom.startswith('Qty,References') and 'X1/R1' in bom, bom[:200])
        await pg.locator('#md button:has-text("Sheet")').click()
        svg = await pg.locator('#md textarea').input_value()
        check('SVG export', svg.startswith('<?xml') and '<svg' in svg and 'onerror' not in svg.split('<!--')[0])
        await pg.keyboard.press('Escape')

        # ---------- delete a sheet, create it again: revisions continue ----------
        await pg.evaluate("__cw('sheets/s_main', r => { r.labels = r.labels.filter(l => /^[A-Z]/.test(l.name)); r.parts = r.parts.filter(p => p.ref !== 'R99'); })")
        await pg.evaluate("__store.delete('models/m_evil'); __notify();")
        await pg.wait_for_timeout(300)
        amp_rev = (await pg.evaluate("__get('sheets/s_amp')"))['rev']
        await pg.locator('#sheetList li[data-sid="s_amp"] button.danger').click()
        await pg.locator('#md button:has-text("Delete")').click()
        await pg.wait_for_timeout(400)
        check('deleted sheet gives a netlist error', 'does not exist' in await pg.locator('#problems').inner_text())
        await save(pg)
        check('save deletes the record and keeps its history', not await pg.evaluate("__get('sheets/s_amp')") and amp_rev in await pg.evaluate("__hist('sheets/s_amp')"))
        await pg.locator('#btnNewSheet').click()
        await pg.fill('#md input', 'AMP')
        await pg.press('#md input', 'Enter')
        await pg.wait_for_timeout(100)
        await save(pg)
        check('a new sheet with the old name continues the revisions', (await pg.evaluate("__get('sheets/s_amp')"))['rev'] == amp_rev + 1)
        check('no page errors (database mode)', not errs, errs)
        await ctx.close()

        # ---------- read only ----------
        errs2 = []
        ctx, pg = await setup(b, errs2, init="window.__canWrite = false;")
        await pg.evaluate("""(() => { __store.set('meta/project', { schema: 1, title: 'RO', top: 's_main', rev: 1 });
          __store.set('sheets/s_main', { schema: 1, name: 'MAIN', parts: [{ ref: 'R1', type: 'R', x: 0, y: 0, value: '1k' }], rev: 1 }); __notify(); })()""")
        await pg.wait_for_timeout(300)
        await fixed_view(pg)
        n0 = await pg.evaluate('__writes.length')
        await pg.keyboard.press('r')
        await click_world(pg, 10, 10)
        st = await state(pg)
        check('read only: no editing and no Save button', await pg.locator('#btnSave').is_hidden() and len(st['work']['sheets']['s_main']['parts']) == 1)
        await pg.wait_for_timeout(1800)
        check('read only: the page writes nothing, also no netlist', await pg.evaluate('__writes.length') == n0)
        check('read only: status', 'Read only' in await pg.locator('#stMode').inner_text())
        await ctx.close()

        # ---------- Claude creates the project while the welcome dialog is open ----------
        errs4 = []
        ctx, pg = await setup(b, errs4)
        await pg.evaluate("""(() => { __store.set('meta/project', { schema: 1, title: 'By Claude', top: 's_main', rev: 1, by: 'claude' });
          __store.set('sheets/s_main', { schema: 1, name: 'MAIN', parts: [{ ref: 'R1', type: 'R', x: 0, y: 0, value: '1k' }], rev: 1, by: 'claude' }); __notify(); })()""")
        await pg.wait_for_timeout(2200)
        st = await state(pg)
        check('a project created by Claude opens and closes the welcome dialog', st['cur'] == 's_main' and await pg.locator('#md[hidden]').count() == 1)
        net = await pg.evaluate("__get('netlist/main')")
        check('the page writes the netlist for a project that Claude created', net and net['ok'] and 'R1 N1 N2 1k' in net['text'])
        await ctx.close()

        # ---------- browser-only mode ----------
        errs3 = []
        ctx, pg = await setup(b, errs3, mock=False)
        st = await state(pg)
        check('browser-only mode loads the sample', st['mode'] == 'local' and st['cur'] == 's_main')
        check('browser-only status', 'Browser storage only' in await pg.locator('#stMode').inner_text())
        await fixed_view(pg)
        await pg.keyboard.press('l')
        await click_world(pg, 40, 30)
        await pg.keyboard.press('Escape')
        await save(pg)
        await pg.reload()
        await pg.wait_for_timeout(3500)
        st = await state(pg)
        check('browser-only mode keeps the circuit after a reload', any(q['type'] == 'L' for q in st['work']['sheets']['s_main']['parts']))
        check('no page errors (browser-only mode)', not errs3, errs3)
        await ctx.close()
        await b.close()

    n = sum(r for _, r in results)
    print(f'{n}/{len(results)} passed')
    return 0 if n == len(results) else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
