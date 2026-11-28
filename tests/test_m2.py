"""Browser tests for milestone M2: changesets, Activity, review, undo, history, restore, conflict compare.

Run: python3 tests/test_m2.py   (needs Playwright for Python and Chrome, as tests/test_page.py)
"""
import asyncio
import sys

import test_page as T

results = []


def check(name, cond, info=''):
    results.append((name, bool(cond)))
    print(('PASS ' if cond else 'FAIL ') + name + (f'  [{info}]' if info and not cond else ''))


# Claude writes a changeset record (spec section 8.2).
CS_JS = """
window.__cs = (id, v) => { __store.set('changesets/' + id, Object.assign({ at: new Date().toISOString(), by: 'claude', state: 'applied' }, v)); __notify(); };
window.__cdel = path => { const cur = __store.get(path); const hid = path.split('/')[1];
  __store.set('history/' + hid + '@' + cur.rev, { unit: path, rev: cur.rev, record: cur }); __store.delete(path); __notify(); return cur.rev; };
window.__ccreate = (path, rec) => { __store.set(path, Object.assign({ rev: 1, by: 'claude', at: new Date().toISOString(), changeset: null }, rec)); __notify(); };
"""


async def open_activity(pg):
    await pg.locator('#btnActivity').click()
    await pg.wait_for_timeout(200)


async def review(pg, cid):
    await pg.locator(f'#alist .acard[data-cs="{cid}"] [data-ra="review"]').click()
    await pg.wait_for_timeout(400)


async def undo_cs(pg, cid):
    await open_activity(pg)
    await review(pg, cid)
    await pg.locator('#mdB button:has-text("Undo this changeset")').click()
    await pg.locator('#mdB button:has-text("Undo")').first.click()
    await pg.wait_for_timeout(600)


async def close_md(pg):
    await pg.keyboard.press('Escape')
    await pg.wait_for_timeout(100)


async def main():
    async with T.async_playwright() as p:
        b = await p.chromium.launch(executable_path=T.CHROME, args=['--no-sandbox'])
        errs = []
        ctx, pg = await T.setup(b, errs, init=CS_JS)
        await pg.locator('#md button:has-text("Load the sample circuit")').click()
        await pg.wait_for_timeout(600)
        await T.fixed_view(pg)

        # ---------- an applied changeset: card, review, show on sheet ----------
        r_amp = await pg.evaluate("__cw('sheets/s_amp', r => { r.parts.find(p => p.ref === 'R2').value = '47k'; }, 'cs1')")
        await pg.evaluate("__ccreate('sheets/s_extra', { schema: 1, name: 'EXTRA', parts: [{ ref: 'R1', type: 'R', x: 0, y: 0, value: '1k' }], changeset: 'cs1' })")
        await pg.evaluate(f"""__cs('cs1', {{ n: 1, summary: 'Change the **gain** to `-4.7`', units: [
            {{ unit: 'sheets/s_amp', op: 'edit', baseRev: 1, newRev: {r_amp} }}, {{ unit: 'sheets/s_extra', op: 'create', baseRev: 0, newRev: 1 }}],
            tests: {{ state: 'passed', command: 'ngspice -b amp.cir', log: 'ok' }}, open: ['Check the load'], untested: ['Real op-amp'], notes: ['Claude note: keep R2 high'] }})""")
        await pg.wait_for_timeout(300)
        check('Activity button shows a dot for a new changeset', await pg.locator('#btnActivity.dot-after').count() == 1)
        await open_activity(pg)
        check('Activity shows one card', await pg.locator('#alist .acard').count() == 1)
        txt = await pg.locator('#alist .acard').inner_text()
        check('card shows summary, tests, open points, not tested', 'gain' in txt and 'passed' in txt and 'Check the load' in txt and 'Real op-amp' in txt, txt[:200])
        check('summary bold and code are rendered', await pg.locator('#alist .ctext b').count() == 1 and await pg.locator('#alist .ctext code').count() == 1)
        check('card lists the two records', 'edit sheet AMP (rev 1 → 2)' in txt and 'create sheet EXTRA' in txt, txt)
        check('opening Activity clears the dot', await pg.locator('#btnActivity.dot-after').count() == 0)
        await review(pg, 'cs1')
        md = await pg.locator('#mdB').inner_text()
        check('review shows the changed value', 'R2: value' in md and '100k' in md and '47k' in md, md[:300])
        check('review shows the created sheet', 'sheet EXTRA: create' in md and 'Part added' in md)
        await pg.locator('#mdB details summary').click()
        net = await pg.locator('#mdB details pre').inner_text()
        check('netlist difference shows the old and the new line', '- R2 N1 OUT 100k' in net and '+ R2 N1 OUT 47k' in net, net[:300])
        await pg.locator('#mdB button:has-text("Show on sheet")').click()
        await pg.wait_for_timeout(300)
        st = await T.state(pg)
        check('show on sheet opens the sheet and outlines the part', st['cur'] == 's_amp' and await pg.locator('#cv .hl').count() == 1)
        await pg.keyboard.press('Escape')
        await pg.wait_for_timeout(100)
        check('Esc removes the outline', await pg.locator('#cv .hl').count() == 0)

        # ---------- undo ----------
        await open_activity(pg)
        await review(pg, 'cs1')
        await pg.locator('#mdB button:has-text("Undo this changeset")').click()
        await pg.locator('#mdB button:has-text("Undo")').first.click()
        await pg.wait_for_timeout(700)
        amp = await pg.evaluate("__get('sheets/s_amp')")
        cs1 = await pg.evaluate("__get('changesets/cs1')")
        check('undo restores the edited sheet as a new revision', [q for q in amp['parts'] if q['ref'] == 'R2'][0]['value'] == '100k' and amp['rev'] == r_amp + 1, amp['rev'])
        check('undo deletes the created sheet and keeps its history', not await pg.evaluate("__get('sheets/s_extra')") and 1 in await pg.evaluate("__hist('sheets/s_extra')"))
        check('changeset state is undone, undo notes are empty', cs1['state'] == 'undone' and cs1.get('undoNotes') == [], cs1.get('undoNotes'))
        check('undo keeps the notes of Claude', cs1.get('notes') == ['Claude note: keep R2 high'], cs1.get('notes'))
        check('result dialog says all records were undone', 'All records were undone' in await pg.locator('#mdB').inner_text())
        await close_md(pg)
        await pg.wait_for_timeout(2000)
        net = await pg.evaluate("__get('netlist/main')")
        check('netlist is current again after the undo', 'R2 N1 OUT 100k' in net['text'] and net['sources']['sheets'].get('s_amp') == amp['rev'])

        # ---------- undo skips a record that changed later ----------
        b0 = (await pg.evaluate("__get('sheets/s_amp')"))['rev']
        n1 = await pg.evaluate("__cw('sheets/s_amp', r => { r.parts.find(p => p.ref === 'R1').value = '22k'; }, 'cs2')")
        await pg.evaluate("__cw('sheets/s_amp', r => { r.parts.find(p => p.ref === 'R1').value = '33k'; })")
        await pg.evaluate(f"__cs('cs2', {{ n: 2, summary: 'R1', units: [{{ unit: 'sheets/s_amp', op: 'edit', baseRev: {b0}, newRev: {n1} }}] }})")
        await pg.wait_for_timeout(300)
        await open_activity(pg)
        await review(pg, 'cs2')
        check('review warns that the sheet changed later', await pg.locator('#mdB .rvnote').count() >= 1)
        await pg.locator('#mdB button:has-text("Undo this changeset")').click()
        await pg.locator('#mdB button:has-text("Undo")').first.click()
        await pg.wait_for_timeout(500)
        cs2 = await pg.evaluate("__get('changesets/cs2')")
        r1 = [q for q in (await pg.evaluate("__get('sheets/s_amp')"))['parts'] if q['ref'] == 'R1'][0]
        check('undo skips the changed record and keeps the state applied', r1['value'] == '33k' and cs2['state'] == 'applied' and 'undoNotes' not in cs2, cs2)
        check('the dialog says that no record was undone', 'No record was undone' in await pg.locator('#mdB').inner_text() and 'changed later' in await pg.locator('#mdB').inner_text())
        await close_md(pg)

        # ---------- undo is refused for a stale state and with local edits ----------
        n2 = await pg.evaluate("__cw('sheets/s_main', r => { r.title = 'x'; }, 'cs3')")
        await pg.evaluate(f"__cs('cs3', {{ n: 3, summary: 'Main', units: [{{ unit: 'sheets/s_main', op: 'edit', baseRev: {n2 - 1}, newRev: {n2} }}] }})")
        await pg.wait_for_timeout(300)
        await open_activity(pg)
        await review(pg, 'cs3')
        await pg.evaluate("(() => { const v = __get('changesets/cs3'); v.state = 'undone'; __store.set('changesets/cs3', v); })()")
        await pg.locator('#mdB button:has-text("Undo this changeset")').click()
        await pg.locator('#mdB button:has-text("Undo")').first.click()
        await pg.wait_for_timeout(400)
        check('undo re-reads the state and refuses', 'not undone' in await pg.locator('#mdT').inner_text())
        await close_md(pg)
        await pg.evaluate("(() => { const v = __get('changesets/cs3'); v.state = 'applied'; __store.set('changesets/cs3', v); __notify(); })()")
        await pg.locator('#sheetList li[data-sid="s_main"]').click()
        await T.fixed_view(pg)
        await pg.keyboard.press('c')
        await T.click_world(pg, 10, 30)
        await pg.keyboard.press('Escape')
        await open_activity(pg)
        await review(pg, 'cs3')
        await pg.locator('#mdB button:has-text("Undo this changeset")').click()
        await pg.locator('#mdB button:has-text("Undo")').first.click()
        await pg.wait_for_timeout(400)
        check('undo is refused while the sheet has unsaved edits', 'Save or discard' in await pg.locator('#mdB').inner_text()
              and (await pg.evaluate("__get('changesets/cs3')"))['state'] == 'applied')
        await close_md(pg)
        await pg.keyboard.press('Control+z')
        await pg.wait_for_timeout(100)

        # ---------- undo of a delete restores the record ----------
        await pg.evaluate("__ccreate('sheets/s_tmp', { schema: 1, name: 'TMP', parts: [] })")
        await pg.wait_for_timeout(200)
        drev = await pg.evaluate("__cdel('sheets/s_tmp')")
        await pg.evaluate(f"__cs('cs4', {{ n: 4, summary: 'Delete TMP', units: [{{ unit: 'sheets/s_tmp', op: 'delete', baseRev: {drev} }}] }})")
        await pg.wait_for_timeout(300)
        await open_activity(pg)
        await review(pg, 'cs4')
        await pg.locator('#mdB button:has-text("Undo this changeset")').click()
        await pg.locator('#mdB button:has-text("Undo")').first.click()
        await pg.wait_for_timeout(500)
        tmp = await pg.evaluate("__get('sheets/s_tmp')")
        check('undo of a delete restores the sheet with the next revision', tmp and tmp['name'] == 'TMP' and tmp['rev'] == drev + 1, tmp)
        await close_md(pg)

        # ---------- a failed write keeps the changeset applied ----------
        b6 = (await pg.evaluate("__get('sheets/s_amp')"))['rev']
        n6 = await pg.evaluate("__cw('sheets/s_amp', r => { r.parts.find(p => p.ref === 'R1').value = '12k'; }, 'cs6')")
        await pg.evaluate(f"__cs('cs6', {{ n: 6, summary: 'R1 12k', units: [{{ unit: 'sheets/s_amp', op: 'edit', baseRev: {b6}, newRev: {n6} }}] }})")
        await pg.wait_for_timeout(300)
        await pg.evaluate("window.__failWrite = p => p === 'sheets/s_amp'")
        await open_activity(pg)
        await review(pg, 'cs6')
        await pg.locator('#mdB button:has-text("Undo this changeset")').click()
        await pg.locator('#mdB button:has-text("Undo")').first.click()
        await pg.wait_for_timeout(500)
        await pg.evaluate("window.__failWrite = null")
        cs6 = await pg.evaluate("__get('changesets/cs6')")
        r1 = [q for q in (await pg.evaluate("__get('sheets/s_amp')"))['parts'] if q['ref'] == 'R1'][0]
        check('a failed undo write keeps the state applied', cs6['state'] == 'applied' and r1['value'] == '12k' and 'not undone' in await pg.locator('#mdT').inner_text(), cs6)
        await close_md(pg)
        await open_activity(pg)
        await review(pg, 'cs6')
        check('after a failed undo the undo button is still there', await pg.locator('#mdB button:has-text("Undo this changeset")').count() == 1)
        await close_md(pg)

        # ---------- several entries for one record go back to the first state ----------
        m0 = await pg.evaluate("__get('sheets/s_main')")
        r3_0 = [q for q in m0['parts'] if q['ref'] == 'R3'][0]['value']
        e1 = await pg.evaluate("__cw('sheets/s_main', r => { r.parts.find(p => p.ref === 'R3').value = '1k'; }, 'cs8')")
        e2 = await pg.evaluate("__cw('sheets/s_main', r => { r.parts.find(p => p.ref === 'R3').value = '2k'; }, 'cs8')")
        await pg.evaluate(f"""__cs('cs8', {{ n: 8, summary: 'R3 twice', units: [{{ unit: 'sheets/s_main', op: 'edit', baseRev: {m0['rev']}, newRev: {e1} }},
            {{ unit: 'sheets/s_main', op: 'edit', baseRev: {e1}, newRev: {e2} }}] }})""")
        await pg.wait_for_timeout(300)
        await open_activity(pg)
        check('two entries for one record show as one chip', await pg.locator('#alist .acard[data-cs="cs8"] .chips .chip').count() == 1)
        await review(pg, 'cs8')
        await pg.locator('#mdB button:has-text("Undo this changeset")').click()
        await pg.locator('#mdB button:has-text("Undo")').first.click()
        await pg.wait_for_timeout(500)
        r3 = [q for q in (await pg.evaluate("__get('sheets/s_main')"))['parts'] if q['ref'] == 'R3'][0]['value']
        check('undo of two entries restores the first state', r3 == r3_0 and (await pg.evaluate("__get('changesets/cs8')"))['state'] == 'undone', (r3, r3_0))
        await close_md(pg)

        # ---------- undo does not restore a sheet whose name is used now ----------
        d7 = await pg.evaluate("__cdel('sheets/s_tmp')")
        await pg.evaluate("__ccreate('sheets/s_tmp2', { schema: 1, name: 'TMP', parts: [] })")
        await pg.evaluate(f"__cs('cs7', {{ n: 7, summary: 'Delete TMP', units: [{{ unit: 'sheets/s_tmp', op: 'delete', baseRev: {d7} }}] }})")
        await pg.wait_for_timeout(300)
        await open_activity(pg)
        await review(pg, 'cs7')
        await pg.locator('#mdB button:has-text("Undo this changeset")').click()
        await pg.locator('#mdB button:has-text("Undo")').first.click()
        await pg.wait_for_timeout(500)
        check('undo is refused before any write if two sheets would get one name', not await pg.evaluate("__get('sheets/s_tmp')") and 'the name TMP' in await pg.locator('#mdB').inner_text()
              and (await pg.evaluate("__get('changesets/cs7')"))['state'] == 'applied')
        await close_md(pg)

        # ---------- rename and new record with the old name: undo restores both ----------
        await pg.evaluate("__ccreate('models/m_qa', { name: 'QA', kind: 'model', text: '.model QA D(IS=1n)', license: 'MIT' })")
        await pg.evaluate("__cw('models/m_qa', r => { r.name = 'QOLD'; r.text = '.model QOLD D(IS=1n)'; }, 'cs12')")
        await pg.evaluate("__ccreate('models/m_qa2', { name: 'QA', kind: 'model', text: '.model QA D(IS=2n)', license: 'MIT', changeset: 'cs12' })")
        await pg.evaluate("__cs('cs12', { n: 12, summary: 'Swap', units: [{ unit: 'models/m_qa', op: 'edit', baseRev: 1, newRev: 2 }, { unit: 'models/m_qa2', op: 'create', baseRev: 0, newRev: 1 }] })")
        await pg.wait_for_timeout(300)
        await undo_cs(pg, 'cs12')
        qa = await pg.evaluate("__get('models/m_qa')")
        check('undo of a rename with a new record of the old name restores both', qa['name'] == 'QA' and not await pg.evaluate("__get('models/m_qa2')")
              and (await pg.evaluate("__get('changesets/cs12')"))['state'] == 'undone', qa)
        await close_md(pg)

        # ---------- partial success, then a second try ----------
        ba, bm = (await pg.evaluate("__get('sheets/s_amp')"))['rev'], (await pg.evaluate("__get('sheets/s_main')"))['rev']
        na = await pg.evaluate("__cw('sheets/s_amp', r => { r.parts.find(p => p.ref === 'R1').value = '18k'; }, 'cs13')")
        nm = await pg.evaluate("__cw('sheets/s_main', r => { r.parts.find(p => p.ref === 'R3').value = '18k'; }, 'cs13')")
        await pg.evaluate(f"__cs('cs13', {{ n: 13, summary: 'Two', units: [{{ unit: 'sheets/s_amp', op: 'edit', baseRev: {ba}, newRev: {na} }}, {{ unit: 'sheets/s_main', op: 'edit', baseRev: {bm}, newRev: {nm} }}] }})")
        await pg.wait_for_timeout(300)
        await pg.evaluate("window.__failWrite = p => p === 'sheets/s_amp'")
        await undo_cs(pg, 'cs13')
        await pg.evaluate("window.__failWrite = null")
        cs13 = await pg.evaluate("__get('changesets/cs13')")
        check('partial success keeps the state applied and records the try', cs13['state'] == 'applied' and 'undoTriedAt' in cs13 and 'partly undone' in await pg.locator('#mdT').inner_text(), cs13)
        await close_md(pg)
        await undo_cs(pg, 'cs13')
        amp, mn = await pg.evaluate("__get('sheets/s_amp')"), await pg.evaluate("__get('sheets/s_main')")
        check('a second try finishes the undo without a second write of the done record',
              (await pg.evaluate("__get('changesets/cs13')"))['state'] == 'undone' and mn['rev'] == nm + 1 and amp['rev'] == na + 1
              and [q for q in amp['parts'] if q['ref'] == 'R1'][0]['value'] != '18k', (amp['rev'], mn['rev']))
        await close_md(pg)

        # ---------- the changeset record cannot be written ----------
        b14 = (await pg.evaluate("__get('sheets/s_amp')"))['rev']
        n14 = await pg.evaluate("__cw('sheets/s_amp', r => { r.parts.find(p => p.ref === 'R1').value = '27k'; }, 'cs14')")
        await pg.evaluate(f"__cs('cs14', {{ n: 14, summary: 'R1', units: [{{ unit: 'sheets/s_amp', op: 'edit', baseRev: {b14}, newRev: {n14} }}] }})")
        await pg.wait_for_timeout(300)
        await pg.evaluate("window.__failWrite = p => p === 'changesets/cs14'")
        await undo_cs(pg, 'cs14')
        await pg.evaluate("window.__failWrite = null")
        check('records undone but state not saved: the dialog says so', 'state not saved' in await pg.locator('#mdT').inner_text()
              and (await pg.evaluate("__get('changesets/cs14')"))['state'] == 'applied')
        await close_md(pg)
        r_before = (await pg.evaluate("__get('sheets/s_amp')"))['rev']
        await undo_cs(pg, 'cs14')
        check('a second try saves the state and writes no record again', (await pg.evaluate("__get('changesets/cs14')"))['state'] == 'undone'
              and (await pg.evaluate("__get('sheets/s_amp')"))['rev'] == r_before)
        await close_md(pg)

        # ---------- entries with a gap are not merged: the edit of the user stays ----------
        g0 = (await pg.evaluate("__get('sheets/s_main')"))['rev']
        g1 = await pg.evaluate("__cw('sheets/s_main', r => { r.parts.find(p => p.ref === 'R3').value = '3k3'; }, 'cs15')")
        g2 = await pg.evaluate("__cw('sheets/s_main', r => { r.labels.push({ name: 'USERNET', x: 40, y: 40, rot: 0 }); })")
        g3 = await pg.evaluate("__cw('sheets/s_main', r => { r.parts.find(p => p.ref === 'R3').value = '6k8'; }, 'cs15')")
        await pg.evaluate(f"""__cs('cs15', {{ n: 15, summary: 'Gap', units: [{{ unit: 'sheets/s_main', op: 'edit', baseRev: {g0}, newRev: {g1} }},
            {{ unit: 'sheets/s_main', op: 'edit', baseRev: {g2}, newRev: {g3} }}] }})""")
        await pg.wait_for_timeout(300)
        await undo_cs(pg, 'cs15')
        mn = await pg.evaluate("__get('sheets/s_main')")
        check('undo across a gap keeps the edit of the user', any(l['name'] == 'USERNET' for l in mn['labels'])
              and [q for q in mn['parts'] if q['ref'] == 'R3'][0]['value'] == '3k3' and 'changed later' in await pg.locator('#mdB').inner_text())
        await close_md(pg)

        # ---------- merge of create + edit and of edit + delete ----------
        await pg.evaluate("__ccreate('sheets/s_new', { schema: 1, name: 'NEW', parts: [], changeset: 'cs16' })")
        await pg.evaluate("__cw('sheets/s_new', r => { r.parts.push({ ref: 'R1', type: 'R', x: 0, y: 0, value: '1k' }); }, 'cs16')")
        await pg.evaluate("__cs('cs16', { n: 16, summary: 'New', units: [{ unit: 'sheets/s_new', op: 'create', baseRev: 0, newRev: 1 }, { unit: 'sheets/s_new', op: 'edit', baseRev: 1, newRev: 2 }] })")
        await pg.wait_for_timeout(300)
        await open_activity(pg)
        txt = await pg.locator('#alist .acard[data-cs="cs16"] .chips').inner_text()
        check('create + edit show as one create', txt.strip() == 'create sheet NEW', txt)
        await close_md(pg)
        await undo_cs(pg, 'cs16')
        check('undo of create + edit deletes the record', not await pg.evaluate("__get('sheets/s_new')"))
        await close_md(pg)
        await pg.evaluate("__ccreate('sheets/s_old', { schema: 1, name: 'OLD', parts: [{ ref: 'R1', type: 'R', x: 0, y: 0, value: '1k' }] })")
        await pg.evaluate("__cw('sheets/s_old', r => { r.parts[0].value = '2k'; }, 'cs17')")
        await pg.evaluate("__cdel('sheets/s_old')")
        await pg.evaluate("__cs('cs17', { n: 17, summary: 'Old', units: [{ unit: 'sheets/s_old', op: 'edit', baseRev: 1, newRev: 2 }, { unit: 'sheets/s_old', op: 'delete', baseRev: 2 }] })")
        await pg.wait_for_timeout(300)
        await undo_cs(pg, 'cs17')
        old = await pg.evaluate("__get('sheets/s_old')")
        check('undo of edit + delete restores the first revision', old and old['parts'][0]['value'] == '1k' and old['rev'] == 3, old)
        await close_md(pg)

        # ---------- review compares the full model text ----------
        t1 = '.model BIG D(IS=1n)\n' + ''.join(f'* comment line {i:04d}\n' for i in range(300))
        t2 = t1.replace('* comment line 0299', '* changed at the end')
        await pg.evaluate("(t => __ccreate('models/m_big', { name: 'BIG', kind: 'model', text: t, license: 'MIT' }))", t1)
        await pg.evaluate("(t => __cw('models/m_big', r => { r.text = t; }, 'cs9'))", t2)
        await pg.evaluate("__cs('cs9', { n: 9, summary: 'Model text', units: [{ unit: 'models/m_big', op: 'edit', baseRev: 1, newRev: 2 }] })")
        await pg.wait_for_timeout(300)
        await open_activity(pg)
        await review(pg, 'cs9')
        md = await pg.locator('#mdB').inner_text()
        check('review shows a model change after character 4000', len(t1) > 4000 and '+ * changed at the end' in md and 'No difference' not in md, md[:200])
        await close_md(pg)

        # ---------- a dialog closed during the undo is not overwritten ----------
        b10 = (await pg.evaluate("__get('sheets/s_amp')"))['rev']
        n10 = await pg.evaluate("__cw('sheets/s_amp', r => { r.parts.find(p => p.ref === 'R1').value = '15k'; }, 'cs10')")
        await pg.evaluate(f"__cs('cs10', {{ n: 10, summary: 'R1 15k', units: [{{ unit: 'sheets/s_amp', op: 'edit', baseRev: {b10}, newRev: {n10} }}] }})")
        await pg.wait_for_timeout(300)
        await open_activity(pg)
        await review(pg, 'cs10')
        await pg.evaluate("window.__slowGet = 300")
        await pg.locator('#mdB button:has-text("Undo this changeset")').click()
        await pg.locator('#mdB button:has-text("Undo")').first.click()
        await pg.keyboard.press('Escape')
        await pg.locator('#btnModels').click()
        await pg.wait_for_timeout(2500)
        await pg.evaluate("window.__slowGet = 0")
        check('the undo result does not replace another dialog', await pg.locator('#mdT').inner_text() == 'User models' and 'Changeset undone' in await pg.locator('#toast').inner_text())
        await close_md(pg)

        # ---------- a changeset with too many records cannot be undone ----------
        await pg.evaluate("__cs('cs11', { n: 11, summary: 'Many', units: Array.from({ length: 201 }, (_, i) => ({ unit: 'sheets/s_x' + i, op: 'edit', baseRev: 1, newRev: 2 })) })")
        await pg.wait_for_timeout(300)
        await open_activity(pg)
        await review(pg, 'cs11')
        check('a changeset with more than 200 records is shown cut and has no undo', 'more than 200 records' in await pg.locator('#mdB').inner_text()
              and await pg.locator('#mdB button:has-text("Undo this changeset")').count() == 0)
        await close_md(pg)

        # ---------- incorrect entries, proposals and hostile text ----------
        await pg.evaluate("""__cs('cs5', { n: 5, state: 'proposed', summary: 'Proposal', units: [{ unit: 'sheets/s_main', op: 'edit', baseRev: 1 },
            { unit: 'sheets/../x', op: 'edit', baseRev: 1 }, { unit: 'constructor', op: 'constructor', baseRev: 0 }] })""")
        await pg.evaluate("""__cs('evil', { n: 9, at: new Date(Date.now() + 5000).toISOString(), summary: '<img src=x onerror="window.__pwn=1"> **<i>x</i>**',
            units: [{ unit: 'sheets/s_main"><img src=x onerror="window.__pwn=1">', op: 'edit', baseRev: 1, newRev: 2 }],
            open: ['<b onmouseover=x>'], tests: { state: '<i>', command: '<script>window.__pwn=1</script>', log: '<img src=x onerror="window.__pwn=1">' } })""")
        await pg.wait_for_timeout(300)
        await open_activity(pg)
        check('incorrect entries are ignored, the record keeps them', await pg.locator('#alist .acard[data-cs="cs5"] .chips .chip').count() == 1
              and len((await pg.evaluate("__get('changesets/cs5')"))['units']) == 3)
        check('proposed state is shown', await pg.locator('#alist .acard[data-cs="cs5"] .st-proposed').count() == 1)
        await review(pg, 'evil')
        check('no script injection from changesets', not await pg.evaluate('window.__pwn') and await pg.locator('img').count() == 0)
        await close_md(pg)
        await open_activity(pg)
        await review(pg, 'cs5')
        check('a proposal has no undo button and a note', await pg.locator('#mdB button:has-text("Undo this changeset")').count() == 0 and 'later version' in await pg.locator('#mdB').inner_text())
        await close_md(pg)

        # ---------- sheet history: compare and restore ----------
        await pg.locator('#sheetList li[data-sid="s_amp"] [data-a="hist"]').click()
        await pg.wait_for_timeout(400)
        rows = await pg.locator('#mdB .hrow').count()
        hist = await pg.evaluate("__hist('sheets/s_amp')")
        shown = await pg.locator('#mdB .hrow').all_inner_texts()
        check('history lists each kept revision, newest first', rows == len(hist) and 1 <= rows <= 5 and all(t.startswith(f'rev {r} ') for t, r in zip(shown, sorted(hist, reverse=True))), (hist, shown))
        hist = sorted(hist)
        await pg.locator(f'#mdB [data-v="cmp:{hist[0]}"]').click()
        await pg.wait_for_timeout(200)
        check('compare shows a table of changes', await pg.locator('#mdB table.dtab tr').count() >= 2 and f'rev {hist[0]}' in await pg.locator('#mdT').inner_text())
        await pg.locator('#mdB button:has-text("Restore this revision")').click()
        await pg.wait_for_timeout(200)
        st = await T.state(pg)
        old = await pg.evaluate(f"__get('history/s_amp@{hist[0]}').record")
        meta = ('rev', 'by', 'at', 'changeset', 'byUser')
        same = {k: v for k, v in st['work']['sheets']['s_amp'].items() if k not in meta} == {k: v for k, v in old.items() if k not in meta}
        check('restore puts the old revision as an unsaved edit', 'sheets/s_amp' in st['dirty'] and same)
        await pg.keyboard.press('Control+z')
        await pg.wait_for_timeout(100)
        check('undo removes the restore', 'sheets/s_amp' not in (await T.state(pg))['dirty'])

        # ---------- restore of a revision whose name is used now ----------
        await pg.evaluate("__ccreate('sheets/s_ren', { schema: 1, name: 'REN', parts: [] })")
        await pg.evaluate("__cw('sheets/s_ren', r => { r.name = 'RENX'; })")
        await pg.evaluate("__ccreate('sheets/s_ren2', { schema: 1, name: 'REN', parts: [] })")
        await pg.wait_for_timeout(300)
        await pg.locator('#sheetList li[data-sid="s_ren"] [data-a="hist"]').click()
        await pg.wait_for_timeout(400)
        await pg.locator('#mdB [data-v="cmp:1"]').click()
        await pg.wait_for_timeout(200)
        await pg.locator('#mdB button:has-text("Restore this revision")').click()
        await pg.wait_for_timeout(200)
        check('restore of a revision with a name in use is refused', 'sheets/s_ren' not in (await T.state(pg))['dirty'] and 'is used by another' in await pg.locator('#toast').inner_text())

        # ---------- restore a deleted sheet ----------
        amp_rev = (await pg.evaluate("__get('sheets/s_amp')"))['rev']
        await pg.locator('#sheetList li[data-sid="s_amp"] button.danger').click()
        await pg.locator('#md button:has-text("Delete")').click()
        await T.save(pg, 500)
        check('sheet deleted in the project', not await pg.evaluate("__get('sheets/s_amp')"))
        await pg.locator('#btnRestoreSheet').click()
        await pg.wait_for_timeout(400)
        check('restore list shows the deleted sheet', await pg.locator('#mdB .hrow:has-text("AMP")').count() == 1)
        await pg.locator('#mdB .hrow:has-text("AMP") button').click()
        await pg.wait_for_timeout(200)
        await T.save(pg, 500)
        rec = await pg.evaluate("__get('sheets/s_amp')")
        check('restored sheet continues the revision numbers', rec and rec['rev'] == amp_rev + 1, rec and rec['rev'])

        # ---------- conflict compare ----------
        await pg.locator('#sheetList li[data-sid="s_main"]').click()
        await T.fixed_view(pg)
        await pg.keyboard.press('c')
        await T.click_world(pg, 14, 30)
        await pg.keyboard.press('Escape')
        await pg.evaluate("__cw('sheets/s_main', r => { r.parts.find(p => p.ref === 'R3').value = '1k'; })")
        await pg.wait_for_timeout(300)
        await pg.locator('#btnCompare').click()
        await pg.wait_for_timeout(200)
        md = await pg.locator('#mdB').inner_text()
        check('conflict compare shows both changes', 'R3: value' in md and 'Part added' in md, md[:300])
        await pg.locator('#mdB button:has-text("Keep mine")').click()
        await pg.wait_for_timeout(200)
        check('keep mine from the compare dialog clears the conflict', await pg.locator('#conflict[hidden]').count() == 1 and await pg.locator('#md[hidden]').count() == 1)
        check('no page errors (database mode)', not errs, errs)
        await ctx.close()

        # ---------- browser-only mode ----------
        errs2 = []
        ctx, pg = await T.setup(b, errs2, mock=False)
        await open_activity(pg)
        check('browser-only: Activity explains the limit', 'needs the project database' in await pg.locator('#mdB').inner_text())
        await close_md(pg)
        check('browser-only: no history and no restore buttons', await pg.locator('#sheetList [data-a="hist"]').count() == 0 and await pg.locator('#btnRestoreSheet').is_hidden())
        check('no page errors (browser-only mode)', not errs2, errs2)
        await ctx.close()
        await b.close()

    n = sum(r for _, r in results)
    print(f'{n}/{len(results)} passed')
    return 0 if n == len(results) else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
