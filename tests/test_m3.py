"""Browser tests for milestone M3: comments on parts, nets and points.

Run: python3 tests/test_m3.py   (needs Playwright for Python and Chrome, as tests/test_page.py)
"""
import asyncio
import sys

import test_page as T
import test_m2 as M

results = []


def check(name, cond, info=''):
    results.append((name, bool(cond)))
    print(('PASS ' if cond else 'FAIL ') + name + (f'  [{info}]' if info and not cond else ''))


CM_JS = """
window.__comments = () => [...__store.entries()].filter(([k]) => k.startsWith('comments/')).map(([k, v]) => ({ id: k.slice(9), ...v })).sort((a, b) => a.n - b.n);
window.__cm = n => __comments().find(c => c.n === n);
window.__cmset = (id, v) => { __store.set('comments/' + id, v); __notify(); };
window.__cmupd = (n, f) => { const c = __cm(n); const v = { ...__store.get('comments/' + c.id) }; f(v); __store.set('comments/' + c.id, v); __notify(); };
"""


async def compose(pg, text, kind=None, prio=None):
    await pg.wait_for_timeout(150)
    await pg.fill('#cboxIn', text)
    if kind:
        await pg.select_option('#cboxKind', kind)
    if prio:
        await pg.select_option('#cboxPrio', prio)
    await pg.locator('#cboxSave').click()
    await pg.wait_for_timeout(300)


async def open_panel(pg):
    if await pg.locator('#cpanel[hidden]').count():
        await pg.locator('#btnComments').click()
    await pg.wait_for_timeout(250)


async def card(pg, n):
    return pg.locator(f'#clist .ccard:has(.chead b:text-is("#{n}"))')


async def main():
    async with T.async_playwright() as p:
        b = await p.chromium.launch(executable_path=T.CHROME, args=['--no-sandbox'])
        errs = []
        ctx, pg = await T.setup(b, errs, init=M.CS_JS + CM_JS)
        await pg.locator('#md button:has-text("Load the sample circuit")').click()
        await pg.wait_for_timeout(600)
        await T.fixed_view(pg)

        # ---------- write comments: part (inspector), net label, wire, free point ----------
        await T.click_world(pg, 28, 10)                        # R3
        await pg.locator('#insp [data-a="comment"]').click()
        check('the composer names the part', 'R3' in await pg.locator('#mdT').inner_text())
        await compose(pg, 'Is **10k** right for the load?', 'question', 'high')
        c1 = await pg.evaluate('__cm(1)')
        check('a part comment is stored with all fields', c1 and c1['sheet'] == 's_main' and c1['anchor'] == {'kind': 'part', 'ref': 'R3'}
              and c1['kind'] == 'question' and c1['priority'] == 'high' and c1['waitingFor'] == 'claude' and c1['by'] == 'you'
              and c1['status'] == 'open' and c1['replies'] == [] and c1['unsaved'] is False, c1)
        check('the toast tells the number', '#1' in await pg.locator('#toast').inner_text())
        await pg.keyboard.press('k')
        await T.click_world(pg, 24, 8)                         # label VOUT
        check('the comment tool on a label anchors to the net', 'net VOUT' in await pg.locator('#mdT').inner_text())
        await compose(pg, 'Check the output swing.')
        await pg.keyboard.press('k')
        await T.click_world(pg, 9, 8)                          # wire of the net VIN
        check('the comment tool on a wire of a named net anchors to the net', 'net VIN' in await pg.locator('#mdT').inner_text())
        await compose(pg, 'Input level?', 'todo', 'low')
        await pg.keyboard.press('k')
        await T.click_world(pg, 20, 22)                        # free place
        check('the comment tool on a free place anchors to the point', 'point (20,22)' in await pg.locator('#mdT').inner_text())
        await compose(pg, 'Add a supply here later.', 'idea')
        cms = await pg.evaluate('__comments()')
        check('four comments with numbers 1 to 4', [c['n'] for c in cms] == [1, 2, 3, 4], [c['n'] for c in cms])
        check('anchors are net, net, point', [c['anchor'] for c in cms[1:]] == [{'kind': 'net', 'net': 'VOUT'}, {'kind': 'net', 'net': 'VIN'}, {'kind': 'point', 'x': 20, 'y': 22}])
        check('after a comment the tool is Select again', await pg.locator('#palette button.on').get_attribute('data-tool') == 'select')

        # ---------- markers and the counter ----------
        check('a marker shows for each open comment of the sheet', await pg.locator('#cv .cmark').count() == 4)
        check('the button counts the open comments', await pg.locator('#btnComments .cnt').inner_text() == '4')
        await pg.locator('#cv .cmark[data-cmk]').first.click()
        await pg.wait_for_timeout(300)
        check('a click on a marker opens the panel', await pg.locator('#cpanel:not([hidden])').count() == 1)

        # ---------- panel: filters and sort ----------
        await open_panel(pg)
        check('the panel shows four cards', await pg.locator('#clist .ccard').count() == 4)
        c1card = await card(pg, 1)
        t1 = await c1card.inner_text()
        check('the card shows place, kind, priority and waiting state', 'R3' in t1 and 'Question' in t1 and 'High priority' in t1 and 'Waiting for Claude' in t1, t1)
        check('bold in the text is rendered', await c1card.locator('.ctext b').count() == 1)
        await pg.select_option('#cKind', 'todo')
        check('the kind filter', await pg.locator('#clist .ccard').count() == 1)
        await pg.select_option('#cKind', 'all')
        await pg.select_option('#cSort', 'prio')
        first = await pg.locator('#clist .ccard .chead b').first.inner_text()
        check('sort by priority puts high first', first == '#1', first)
        await pg.select_option('#cSort', 'new')
        first = await pg.locator('#clist .ccard .chead b').first.inner_text()
        check('newest first', first == '#4', first)
        await pg.select_option('#cSort', 'pos')
        check('by sheet shows a sheet heading', await pg.locator('#clist .csheet').count() == 1)

        # ---------- Claude replies and asks; the user replies, edits, resolves, reopens ----------
        await pg.evaluate("__cmupd(1, v => { v.replies = [{ by: 'claude', text: 'Which load current?', at: new Date().toISOString() }]; v.waitingFor = 'you'; })")
        await pg.wait_for_timeout(400)
        check('waiting for you shows on the card and the button', 'Waiting for you' in await (await card(pg, 1)).inner_text()
              and await pg.locator('#btnComments.you').count() == 1)
        check('the marker shows the waiting state', await pg.locator('#cv .cmark.you').count() == 1)
        await pg.select_option('#cKind', 'you')
        check('the waiting-for-you filter', await pg.locator('#clist .ccard').count() == 1)
        await pg.select_option('#cKind', 'all')
        await (await card(pg, 1)).locator('[data-act="reply"]').click()
        await pg.locator('#clist textarea[data-kind="reply"]').fill('About 1 mA.')
        await pg.evaluate("__cmupd(2, v => { v.text = 'Check the output swing (changed).'; })")    # a snapshot while the user types
        await pg.wait_for_timeout(300)
        check('typed text stays when other comments change', await pg.locator('#clist textarea[data-kind="reply"]').input_value() == 'About 1 mA.')
        # Claude replies at the same time; the page has not seen it yet (no notify).
        await pg.evaluate("(() => { const c = __cm(1); const v = { ...__store.get('comments/' + c.id) }; v.replies = [...v.replies, { by: 'claude', text: 'Also 2 mA?', at: 'x' }]; __store.set('comments/' + c.id, v); })()")
        await pg.locator('#clist [data-act="saveReply"]').click()
        await pg.wait_for_timeout(300)
        c1 = await pg.evaluate('__cm(1)')
        check('a reply is added and waits for Claude', len(c1['replies']) == 3 and c1['replies'][2]['by'] == 'you' and c1['waitingFor'] == 'claude', c1)
        check('a reply keeps a reply of Claude that came in meanwhile', c1['replies'][1]['text'] == 'Also 2 mA?', c1)
        await (await card(pg, 2)).locator('[data-act="edit"]').click()
        await pg.locator('#clist [data-ks="kind"]').select_option('bug')
        await pg.locator('#clist textarea[data-kind="edit"]').fill('The output clips.')
        await pg.locator('#clist [data-act="saveEdit"]').click()
        await pg.wait_for_timeout(300)
        c2 = await pg.evaluate('__cm(2)')
        check('edit changes text and kind', c2['text'] == 'The output clips.' and c2['kind'] == 'bug' and 'edited' in c2)
        await (await card(pg, 3)).locator('[data-act="resolve"]').click()
        await pg.wait_for_timeout(300)
        c3 = await pg.evaluate('__cm(3)')
        check('resolve sets the state and clears waiting', c3['status'] == 'resolved' and c3['resolvedBy'] == 'you' and c3['waitingFor'] is None)
        check('a resolved comment has no marker and leaves the open list', await pg.locator('#cv .cmark').count() == 3 and await pg.locator('#clist .ccard').count() == 3)
        await pg.locator('#cpanel .cfilter button[data-f="resolved"]').click()
        await (await card(pg, 3)).locator('[data-act="reopen"]').click()
        await pg.wait_for_timeout(300)
        check('reopen waits for Claude again', (await pg.evaluate('__cm(3)'))['status'] == 'open' and (await pg.evaluate('__cm(3)'))['waitingFor'] == 'claude')
        c3 = await pg.evaluate('__cm(3)')
        check('reopen clears who resolved it and when', c3.get('resolvedBy') is None and c3.get('resolvedAt') is None, c3)
        await pg.locator('#cpanel .cfilter button[data-f="open"]').click()
        await (await card(pg, 3)).locator('[data-act="resolve"]').click()
        await pg.wait_for_timeout(300)
        await pg.locator('#cpanel .cfilter button[data-f="resolved"]').click()
        await (await card(pg, 3)).locator('[data-act="reply"]').click()
        await pg.locator('#clist textarea[data-kind="reply"]').fill('One more point.')
        await pg.locator('#clist [data-act="saveReply"]').click()
        await pg.wait_for_timeout(300)
        c3 = await pg.evaluate('__cm(3)')
        check('a reply opens a resolved comment again', c3['status'] == 'open' and c3['waitingFor'] == 'claude' and c3.get('resolvedBy') is None, c3)
        await pg.locator('#cpanel .cfilter button[data-f="open"]').click()
        await pg.evaluate("""__cmset('kclaude1', { n: 5, sheet: 's_amp', anchor: { kind: 'part', ref: 'R2' }, text: 'R2 sets the gain.', at: new Date().toISOString(),
            by: 'claude', status: 'open', replies: [], waitingFor: 'you' })""")
        await pg.wait_for_timeout(300)
        c5 = await card(pg, 5)
        check('a comment of Claude shows and cannot be edited', await c5.count() == 1 and await c5.locator('[data-act="edit"]').count() == 0)

        # ---------- jump to the place, also in a subsheet ----------
        await c5.locator('.chead').click()
        await pg.wait_for_timeout(300)
        st = await T.state(pg)
        r2 = [i for i, q in enumerate(st['work']['sheets']['s_amp']['parts']) if q['ref'] == 'R2'][0]
        check('a click on the card opens the sheet and selects the part', st['cur'] == 's_amp' and st['sel'] == [f'p:{r2}'], (st['cur'], st['sel']))
        await pg.locator('#sheetList li[data-sid="s_main"]').click()
        await T.fixed_view(pg)

        # ---------- outdated and deleted anchors ----------
        await pg.evaluate("__cw('sheets/s_main', r => { r.parts = r.parts.filter(p => p.ref !== 'R3'); })")
        await pg.wait_for_timeout(400)
        t1 = await (await card(pg, 1)).inner_text()
        check('a comment on a removed part is outdated', 'Outdated' in t1 and 'R3' in t1, t1)
        check('an outdated comment has no marker', await pg.locator('#cv .cmark').count() == 3)
        await pg.evaluate("""__cmset('kgone', { n: 6, sheet: 's_gone', anchor: { kind: 'point', x: 0, y: 0 }, text: 'Old sheet', at: new Date().toISOString(), by: 'you', status: 'open', replies: [] })""")
        await pg.wait_for_timeout(300)
        check('a comment on a deleted sheet says so', 'Sheet deleted' in await (await card(pg, 6)).inner_text())

        # ---------- copy, delete, changeset reference ----------
        check('copy button names the reference', await (await card(pg, 2)).locator('[data-act="copy"]').inner_text() == 'Copy #2')
        await (await card(pg, 6)).locator('[data-act="delete"]').click()
        await pg.locator('#md button:has-text("Delete")').click()
        await pg.wait_for_timeout(400)
        check('delete removes the record', not await pg.evaluate('__cm(6)'))
        await pg.evaluate("__cs('cc1', { n: 1, summary: 'Fix the load', units: [], comments: [1, 2] })")
        await pg.wait_for_timeout(300)
        await M.open_activity(pg)
        check('Activity shows the comments of a changeset', 'Comments: #1, #2' in await pg.locator('#alist').inner_text())
        await M.close_md(pg)

        # ---------- numbering continues; incorrect and hostile records ----------
        await pg.evaluate("""(() => {
          __cmset('bad1', { n: 'x', sheet: 's_main', anchor: { kind: 'point', x: 0, y: 0 }, text: 'no number' });
          __cmset('bad2', { n: 50, sheet: 's_main', anchor: { kind: 'evil' }, text: 'bad anchor' });
          __cmset('bad3', { n: 51, sheet: '../x', anchor: { kind: 'point', x: 0, y: 0 }, text: 'bad sheet' });
          __cmset('evil', { n: 7, sheet: 's_main', anchor: { kind: 'point', x: 4, y: 4 }, text: '<img src=x onerror="window.__pwn=1"> **<i>x</i>**', at: '<b>', by: 'claude', status: 'open',
            replies: [{ by: 'claude', text: '<script>window.__pwn=1</script>', at: 'x' }], kind: 'constructor', priority: '__proto__', waitingFor: 'you' });
        })()""")
        await pg.wait_for_timeout(400)
        check('incorrect records are ignored', await pg.locator('#clist .ccard').count() == 6 and await pg.locator('#clist .ccard:has(.chead b:text-is("#50"))').count() == 0)
        check('no script injection from comments', not await pg.evaluate('window.__pwn') and await pg.locator('img').count() == 0)
        check('unknown kind and priority show as normal', 'constructor' not in await (await card(pg, 7)).inner_text())
        await pg.keyboard.press('k')
        await T.click_world(pg, 30, 30)
        await compose(pg, 'Next number')
        # Ignored records keep their numbers (50, 51), so the new number is 52.
        check('the next number is above all numbers, also of ignored records', await pg.evaluate("__comments().some(c => c.n === 52 && c.text === 'Next number')"))
        check('meta/comments keeps the highest number', await pg.evaluate("(__store.get('meta/comments') || {}).lastN === 52"))
        await pg.evaluate("__store.delete('comments/' + __cm(52).id); __notify()")
        await pg.wait_for_timeout(200)
        await pg.keyboard.press('k')
        await T.click_world(pg, 2, 30)
        await compose(pg, 'After a delete')
        check('a deleted number is not given again', await pg.evaluate("__comments().some(c => c.n === 53 && c.text === 'After a delete')"))

        # ---------- a comment on unsaved edits ----------
        await pg.keyboard.press('Escape')
        await pg.keyboard.press('r')
        await T.click_world(pg, 36, 30)
        await pg.keyboard.press('Escape')
        await T.click_world(pg, 36, 30)
        await pg.locator('#insp [data-a="comment"]').click()
        await compose(pg, 'New part')
        c9 = await pg.evaluate('__cm(54)')
        check('a comment on unsaved edits is marked', c9['unsaved'] is True and 'On unsaved edits' in await (await card(pg, 54)).inner_text())
        await pg.keyboard.press('Control+z')

        # ---------- long text, markers and other tools ----------
        await pg.evaluate("__cmset('klong', { n: 60, sheet: 's_main', anchor: { kind: 'point', x: 20, y: 22 }, text: 'a'.repeat(5990) + ' END', at: 'x', by: 'claude', status: 'open', replies: [] })")
        await pg.wait_for_timeout(400)
        check('a long comment is shown in full', (await (await card(pg, 60)).inner_text()).find('END') > 0)
        await pg.keyboard.press('Escape')
        await pg.keyboard.press('w')
        wires0 = await pg.evaluate("miniSpice.state().work.sheets[miniSpice.state().cur].wires.length")
        await T.click_world(pg, 20, 22)
        await T.click_world(pg, 20, 26)
        await pg.keyboard.press('Escape')
        wires1 = await pg.evaluate("miniSpice.state().work.sheets[miniSpice.state().cur].wires.length")
        check('a marker does not block the wire tool', wires1 > wires0, (wires0, wires1))
        check('no page errors (database mode)', not errs, errs)
        await ctx.close()

        # ---------- read only and browser-only ----------
        errs2 = []
        ctx, pg = await T.setup(b, errs2, init='window.__canWrite = false;' + CM_JS)
        await pg.evaluate("""(() => { __store.set('meta/project', { schema: 1, title: 'RO', top: 's_main', rev: 1 });
          __store.set('sheets/s_main', { schema: 1, name: 'MAIN', parts: [{ ref: 'R1', type: 'R', x: 0, y: 0, value: '1k' }], rev: 1 });
          __store.set('comments/k1', { n: 1, sheet: 's_main', anchor: { kind: 'part', ref: 'R1' }, text: 'Read me', at: new Date().toISOString(), by: 'you', status: 'open', replies: [] }); __notify(); })()""")
        await pg.wait_for_timeout(400)
        await open_panel(pg)
        crd = await card(pg, 1)
        check('read only: comments show without write buttons', await crd.count() == 1 and await crd.locator('[data-act="reply"],[data-act="resolve"],[data-act="delete"]').count() == 0)
        await T.fixed_view(pg)
        await pg.keyboard.press('k')
        check('read only: the comment tool is off', await pg.locator('#palette button.on').get_attribute('data-tool') == 'select')
        await ctx.close()
        errs3 = []
        ctx, pg = await T.setup(b, errs3, mock=False)
        await open_panel(pg)
        check('browser-only: the panel explains the limit', 'need the project database' in await pg.locator('#clist').inner_text())
        await pg.keyboard.press('k')
        check('browser-only: the comment tool says why it is off', 'project database' in await pg.locator('#toast').inner_text())
        check('no page errors (read only, browser-only)', not errs2 and not errs3, errs2 + errs3)
        await ctx.close()
        await b.close()

    n = sum(r for _, r in results)
    print(f'{n}/{len(results)} passed')
    return 0 if n == len(results) else 1


if __name__ == '__main__':
    sys.exit(asyncio.run(main()))
