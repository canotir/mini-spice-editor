"""Make the README screenshots in docs/screenshots/ (headless Chrome, mock database).

Run: python3 tests/make_screenshots.py   (needs Playwright for Python and Chrome, as the browser tests)
The pictures show the real page with sample data. Examine them before you commit them.
"""
import asyncio
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_page as T  # noqa: E402
import test_m2 as M  # noqa: E402
import test_m3 as C  # noqa: E402

OUT = os.path.join(HERE, '..', 'docs', 'screenshots') + os.sep
VIEWPORT_PX = {'width': 1280, 'height': 760}
LOAD_MS = 400              # the page connects to the mock database
SETTLE_MS = 4000           # save, netlist update (1.5 s) and the end of the "Saved" message
NETLIST_MS = 2500          # the page writes the netlist after a remote change
UI_MS = 200                # a dialog or a selection draws
MOUSE_AWAY = (5, 400)      # a point on the palette, so no hover mark shows on the canvas
BLOCK_X1 = (16, 8)         # grid point inside block X1 of the sample circuit
PART_R3 = (28, 10)         # grid point of R3 of the sample circuit
COMMENTS_VIEW = (-1, 3, 39, 19)  # grid box (x0, y0, x1, y1) of the sample circuit, fitted into the smaller canvas
COMMENTS = [  # (id, n, anchor, kind, priority, by, text, replies, waitingFor)
    ('k1', 1, {'kind':'part','ref':'R3'}, 'question', 'normal', 'you', 'Is **10k** a good load for the op-amp?',
     [{'by':'claude','text':'Yes. The output current is 50 µA at 0.5 V. Do you want a 1k test too?'}], 'you'),
    ('k2', 2, {'kind':'net','net':'VOUT'}, 'bug', 'high', 'you', 'The output clips above 1 V. Check the supply of `U1`.', [], 'claude'),
    ('k3', 3, {'kind':'point','x':16,'y':16}, 'idea', 'low', 'you', 'Add a second stage here later.', [], None)]
GALLERY = [('R1','R',4,4,0,{'value':'10k'}),('C1','C',12,4,0,{'value':'100n'}),('L1','L',20,4,0,{'value':'10u'}),('D1','D',28,4,0,{}),('D2','LED',36,4,0,{}),
 ('Q1','NPN',4,14,0,{}),('Q2','PNP',12,14,0,{}),('M1','NMOS',20,14,0,{}),('M2','PMOS',28,14,0,{}),('U1','OPAMP',38,14,0,{}),
 ('V1','V',4,24,0,{'value':'SIN(0 325 50)'}),('I1','I',16,24,0,{'value':'1m'}),('R2','R',24,24,1,{'value':'4k7'}),('Q3','NPN',31,24,1,{}),('X1','SHEET',38,22,0,{'sheet':'s_sub'})]
async def ctx_page(b, scheme='light'):
    ctx = await b.new_context(viewport=VIEWPORT_PX, color_scheme=scheme)
    await ctx.add_init_script(path=T.MOCK); await ctx.add_init_script(script=T.CLAUDE_JS); await ctx.add_init_script(script=M.CS_JS)
    pg = await ctx.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    await pg.goto(T.URL)
    await pg.wait_for_timeout(LOAD_MS)
    return ctx, pg, errs
async def main():
    async with T.async_playwright() as p:
        b = await p.chromium.launch(executable_path=T.CHROME, args=['--no-sandbox'])
        # 1 and 2: sample circuit, top sheet and subsheet
        ctx, pg, errs = await ctx_page(b)
        await pg.locator('#md button:has-text("Load the sample circuit")').click(); await pg.wait_for_timeout(SETTLE_MS)
        await T.click_world(pg, *PART_R3)
        await pg.wait_for_timeout(UI_MS)
        await pg.mouse.move(*MOUSE_AWAY)
        await pg.wait_for_timeout(UI_MS)
        await pg.screenshot(path=OUT + 'editor-sample.png')
        await pg.keyboard.press('Escape')
        sx, sy = await pg.evaluate(f'miniSpice.toScreen({BLOCK_X1[0]}, {BLOCK_X1[1]})')
        await pg.mouse.dblclick(sx, sy)
        await pg.wait_for_timeout(UI_MS)
        await pg.mouse.move(*MOUSE_AWAY)
        await pg.wait_for_timeout(UI_MS)
        await pg.screenshot(path=OUT + 'editor-subsheet.png')
        # 4: Activity review
        r = await pg.evaluate("__cw('sheets/s_amp', r => { r.parts.find(p => p.ref === 'R2').value = '47k'; r.parts.push({ref:'C1',type:'C',x:18,y:20,rot:0,mirror:false,value:'10p'}); r.wires.push({a:[16,20],b:[16,16]},{a:[20,20],b:[20,16]}); }, 'c1')")
        await pg.evaluate(f"__cs('c1', {{ n: 1, summary: 'Lower the **gain** to 4.7 and add `C1` across R2 for stability.', units: [{{ unit: 'sheets/s_amp', op: 'edit', baseRev: 1, newRev: {r} }}], tests: {{ state: 'passed', command: 'python3 scripts/netlist.py state.json', log: 'ok' }}, untested: ['Simulation with ngspice'] }})")
        await pg.wait_for_timeout(NETLIST_MS)
        await M.open_activity(pg); await M.review(pg, 'c1'); await pg.locator('#mdB details summary').click()
        await pg.wait_for_timeout(UI_MS)
        await pg.screenshot(path=OUT + 'activity-review.png')
        if errs:
            print('page errors:', errs)
        await ctx.close()
        # 5: comments panel with markers on the sheet
        ctx, pg, errs = await ctx_page(b)
        await pg.locator('#md button:has-text("Load the sample circuit")').click(); await pg.wait_for_timeout(SETTLE_MS)
        cms = [dict(n=n, sheet='s_main', anchor=a, kind=k, priority=pr, by=by, text=t, at='2026-11-27T10:0%d:00Z' % n,
                    status='open', replies=[dict(r, at='2026-11-27T10:30:00Z') for r in rep], waitingFor=w)
               for _, n, a, k, pr, by, t, rep, w in COMMENTS]
        await pg.evaluate(f"(() => {{ const ids = {json.dumps([c[0] for c in COMMENTS])}, cs = {json.dumps(cms)}; ids.forEach((id, i) => __store.set('comments/' + id, cs[i])); __notify(); }})()")
        await pg.wait_for_timeout(UI_MS)
        await C.open_panel(pg)
        # The panel makes the canvas narrower, so fit the circuit again.
        await pg.evaluate(f"""(() => {{ const [x0, y0, x1, y1] = {list(COMMENTS_VIEW)}; const v = miniSpice.state().view;
          const g = (miniSpice.toScreen(1, 0)[0] - miniSpice.toScreen(0, 0)[0]) / v.z; const r = document.querySelector('#stage').getBoundingClientRect();
          const z = Math.min(r.width / ((x1 - x0) * g), r.height / ((y1 - y0) * g));
          miniSpice.setView((r.width - (x1 - x0) * z * g) / 2 - x0 * z * g, (r.height - (y1 - y0) * z * g) / 2 - y0 * z * g, z); }})()""")
        await pg.wait_for_timeout(UI_MS)
        await pg.mouse.move(*MOUSE_AWAY)
        await pg.wait_for_timeout(UI_MS)
        await pg.screenshot(path=OUT + 'comments.png')
        if errs:
            print('page errors:', errs)
        await ctx.close()
        # 3: symbols, dark, with the safety banner
        ctx, pg, errs = await ctx_page(b, 'dark')
        parts = [dict(ref=r, type=t, x=x, y=y, rot=rot, mirror=False, **m) for r,t,x,y,rot,m in GALLERY]
        st = {'meta/project': {'schema':1,'title':'Symbols','top':'s_g','rev':1,'analyses':[{'type':'op'}],'active':0},
              'sheets/s_g': {'schema':1,'name':'SYMBOLS','rev':1,'parts':parts,'wires':[{'a':[6,4],'b':[10,4]},{'a':[14,4],'b':[18,4]}],
                 'labels':[{'name':'VOUT','x':8,'y':4}],'grounds':[{'x':4,'y':26},{'x':16,'y':26}],'ports':[]},
              'sheets/s_sub': {'schema':1,'name':'FILTER','rev':1,'parts':[],'ports':[{'name':'IN','dir':'in','x':0,'y':0},{'name':'REF','dir':'bidir','x':0,'y':2},{'name':'OUT','dir':'out','x':0,'y':4}]}}
        await pg.evaluate(f"(() => {{ const st = {json.dumps(st)}; for (const k in st) __store.set(k, st[k]); __notify(); }})()")
        await pg.wait_for_timeout(NETLIST_MS)
        await pg.mouse.move(*MOUSE_AWAY)
        await pg.wait_for_timeout(UI_MS)
        await pg.screenshot(path=OUT + 'symbols-dark.png')
        if errs:
            print('page errors:', errs)
        await ctx.close()
        await b.close()
    print('screenshots written to', os.path.normpath(OUT))


if __name__ == '__main__':
    asyncio.run(main())
