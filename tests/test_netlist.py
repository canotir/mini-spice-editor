"""Netlist tests: the page (JavaScript, run in Node) and skill/mini-spice/scripts/netlist.py must give the expected text.

Run: python3 tests/test_netlist.py            (needs Node.js)
     python3 tests/test_netlist.py --update   (write new expected files; examine the diff before you commit)
"""
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIX = os.path.join(HERE, 'fixtures')
EXP = os.path.join(FIX, 'expected')
sys.dont_write_bytecode = True  # keep the skill folder free of __pycache__ (see tests/test_package.py)
sys.path.insert(0, os.path.join(ROOT, 'skill', 'mini-spice', 'scripts'))
import netlist as N  # noqa: E402


def python_results():
    out = {'nets': {}, 'values': []}
    for f in sorted(x for x in os.listdir(FIX) if x.endswith('.json') and x != 'values.json'):
        with open(os.path.join(FIX, f), encoding='utf-8') as fh:
            r = N.make_netlist(json.load(fh))
        out['nets'][f] = {'ok': r['ok'], 'text': r['text'], 'errors': [e['msg'] for e in r['errors']]}
    with open(os.path.join(FIX, 'values.json'), encoding='utf-8') as fh:
        for v in json.load(fh):
            out['values'].append([v, N.norm_value(v), N.parse_spec(v).get('text') if isinstance(v, str) else None])
    return out


def js_results():
    p = subprocess.run(['node', os.path.join(HERE, 'netlist_js.js'), os.path.join(ROOT, 'skill', 'mini-spice', 'assets', 'index.html'), FIX],
                       capture_output=True, text=True, check=True)
    return json.loads(p.stdout)


def main():
    py, js = python_results(), js_results()
    if '--update' in sys.argv:
        os.makedirs(EXP, exist_ok=True)
        for f, r in py['nets'].items():
            with open(os.path.join(EXP, f), 'w', encoding='utf-8') as fh:
                json.dump(r, fh, indent=1, ensure_ascii=False)
                fh.write('\n')
        with open(os.path.join(EXP, 'values.json'), 'w', encoding='utf-8') as fh:
            json.dump(py['values'], fh, indent=0, ensure_ascii=False)
            fh.write('\n')
        print('expected files written')
    fails = 0
    for f in sorted(py['nets']):
        with open(os.path.join(EXP, f), encoding='utf-8') as fh:
            exp = json.load(fh)
        for who, got in (('python', py['nets'][f]), ('page', js['nets'][f])):
            ok = got['ok'] == exp['ok'] and got['text'] == exp['text'] and sorted(got['errors']) == sorted(exp['errors'])
            fails += not ok
            print(('PASS ' if ok else 'FAIL ') + f + ' (' + who + ')')
    with open(os.path.join(EXP, 'values.json'), encoding='utf-8') as fh:
        expv = json.load(fh)
    for who, got in (('python', py['values']), ('page', js['values'])):
        bad = [g for g, e in zip(got, expv) if g != e]
        fails += bool(bad) or len(got) != len(expv)
        print(('PASS ' if not bad else 'FAIL ') + f'{len(got)} value vectors ({who})' + (f'  {bad[:3]}' if bad else ''))
    print('all netlist tests passed' if not fails else f'{fails} netlist tests failed')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
