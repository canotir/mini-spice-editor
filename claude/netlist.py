#!/usr/bin/env python3
"""mini-spice reference netlister, netlist algorithm 1.

This file implements spec section 5 with the Python standard library only.
The page (artifact/index.html, object MSCore) implements the same algorithm.
For the same saved units, both must give the same text, byte for byte.

Usage:
    python3 netlist.py STATE.json            # write the netlist text to stdout
    python3 netlist.py STATE.json --json     # write {algo, ok, text, errors, warnings, sources}
    python3 netlist.py --model KIND FILE     # validate the text of a user model

STATE.json: {"project": {...}, "sheets": {"s_main": {...}}, "models": {"m_x": {...}}}.
These are the records of meta/project, sheets/* and models/* in the project database.

License: MIT. Generated with AI support (Claude, Anthropic). Examine it before use.
"""
import json
import math
import re
import sys

ALGO = 1
COORD_MAX = 10000
MAX_TEXT_CHARS = 200000
MAX_MODEL_CHARS = 50000
MAX_SHEETS = 64
MAX_DEPTH = 8

# Pins are in netlist order: (name, dx, dy) in grid units (spec 4.2).
TYPES = {
    'R': {'letter': 'R', 'prefix': 'R', 'pins': [('1', -2, 0), ('2', 2, 0)], 'value': 'num'},
    'C': {'letter': 'C', 'prefix': 'C', 'pins': [('1', -2, 0), ('2', 2, 0)], 'value': 'num'},
    'L': {'letter': 'L', 'prefix': 'L', 'pins': [('1', -2, 0), ('2', 2, 0)], 'value': 'num'},
    'D': {'letter': 'D', 'prefix': 'D', 'pins': [('A', -2, 0), ('K', 2, 0)], 'model': 'MS_D', 'mtypes': ['D']},
    'LED': {'letter': 'D', 'prefix': 'D', 'pins': [('A', -2, 0), ('K', 2, 0)], 'model': 'MS_LED', 'mtypes': ['D']},
    'NPN': {'letter': 'Q', 'prefix': 'Q', 'pins': [('C', 2, -2), ('B', -2, 0), ('E', 2, 2)], 'model': 'MS_NPN', 'mtypes': ['NPN']},
    'PNP': {'letter': 'Q', 'prefix': 'Q', 'pins': [('C', 2, 2), ('B', -2, 0), ('E', 2, -2)], 'model': 'MS_PNP', 'mtypes': ['PNP']},
    'NMOS': {'letter': 'M', 'prefix': 'M', 'pins': [('D', 2, -2), ('G', -2, 0), ('S', 2, 2)], 'model': 'MS_NMOS', 'mtypes': ['NMOS'], 'bulk': True},
    'PMOS': {'letter': 'M', 'prefix': 'M', 'pins': [('D', 2, 2), ('G', -2, 0), ('S', 2, -2)], 'model': 'MS_PMOS', 'mtypes': ['PMOS'], 'bulk': True},
    'OPAMP': {'letter': 'X', 'prefix': 'U', 'pins': [('INP', -4, -2), ('INN', -4, 2), ('OUT', 4, 0)], 'model': 'MS_OPAMP', 'mtypes': []},
    'V': {'letter': 'V', 'prefix': 'V', 'pins': [('P', 0, -2), ('N', 0, 2)], 'value': 'spec'},
    'I': {'letter': 'I', 'prefix': 'I', 'pins': [('P', 0, -2), ('N', 0, 2)], 'value': 'spec'},
    'SHEET': {'letter': 'X', 'prefix': 'X'},
}
# Own generic models, MIT. Round textbook values, not data of a real part (spec section 6).
BUILTIN = {
    'MS_D': {'kind': 'model', 'mtype': 'D', 'text': '.model MS_D D(IS=1e-14 N=1 RS=0.1 CJO=2p)'},
    'MS_LED': {'kind': 'model', 'mtype': 'D', 'text': '.model MS_LED D(IS=1e-20 N=2 RS=2)'},
    'MS_NPN': {'kind': 'model', 'mtype': 'NPN', 'text': '.model MS_NPN NPN(IS=1e-14 BF=100 VAF=100)'},
    'MS_PNP': {'kind': 'model', 'mtype': 'PNP', 'text': '.model MS_PNP PNP(IS=1e-14 BF=100 VAF=100)'},
    'MS_NMOS': {'kind': 'model', 'mtype': 'NMOS', 'text': '.model MS_NMOS NMOS(LEVEL=1 VTO=2 KP=0.5 LAMBDA=0.01)'},
    'MS_PMOS': {'kind': 'model', 'mtype': 'PMOS', 'text': '.model MS_PMOS PMOS(LEVEL=1 VTO=-2 KP=0.5 LAMBDA=0.01)'},
    'MS_OPAMP': {'kind': 'subckt', 'nodes': 3, 'text': '.subckt MS_OPAMP INP INN OUT\nRIN INP INN 10Meg\nE1 OUT 0 INP INN 100k\n.ends MS_OPAMP'},
}
RE_SID = re.compile(r's_[a-z0-9_]{1,32}')
RE_MID = re.compile(r'm_[a-z0-9_]{1,32}')
RE_SHEET = re.compile(r'[A-Za-z][A-Za-z0-9_]{0,31}')
RE_REF = re.compile(r'[A-Za-z][A-Za-z0-9_]{0,15}')
RE_NET = re.compile(r'(?:[A-Za-z_][A-Za-z0-9_]{0,31}|0)')


def is_str(v):
    return isinstance(v, str)


def is_num(v):
    """True for a JSON number (JavaScript typeof 'number'), not for a boolean."""
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def is_integer(v):
    """JavaScript Number.isInteger."""
    if isinstance(v, bool):
        return False
    if isinstance(v, int):
        return True
    return isinstance(v, float) and math.isfinite(v) and v.is_integer()


def is_int(v):
    return is_integer(v) and abs(v) <= COORD_MAX


def is_ground_name(n):
    return n.upper() in ('0', 'GND')


def valid_sheet_name(n):
    return is_str(n) and RE_SHEET.fullmatch(n) is not None and not n.upper().startswith('MS_')


def valid_ref(n):
    return is_str(n) and RE_REF.fullmatch(n) is not None


def valid_net(n):
    return is_str(n) and RE_NET.fullmatch(n) is not None


def ord_key(s):
    return s


def geom_ok(p):
    """A part with a known type, a correct ref and a correct position. Only these parts have pins."""
    return (isinstance(p, dict) and is_str(p.get('type')) and p['type'] in TYPES and valid_ref(p.get('ref'))
            and is_int(p.get('x')) and is_int(p.get('y'))
            and ('rot' not in p or (is_integer(p['rot']) and p['rot'] in (0, 1, 2, 3)))
            and ('mirror' not in p or isinstance(p['mirror'], bool)))


def clean_state(state, errors=None):
    st = state if isinstance(state, dict) else {}

    def pick(src, rx, what):
        out = {}
        if not isinstance(src, dict):
            return out
        for k, v in src.items():
            if not (is_str(k) and rx.fullmatch(k)) or not isinstance(v, dict) or not v:
                if errors is not None:
                    errors.append({'msg': 'the ' + what + ' ID "' + str(k)[:40] + '" is not correct'})
                continue
            out[k] = v
        return out
    project = st.get('project') if isinstance(st.get('project'), dict) else {}
    return {'project': project, 'sheets': pick(st.get('sheets'), RE_SID, 'sheet'), 'models': pick(st.get('models'), RE_MID, 'model')}


# ---------- values (spec 5.4) ----------
PREFIX = {'f': -15, 'p': -12, 'n': -9, 'u': -6, 'µ': -6, 'μ': -6, 'm': -3, 'k': 3, 'K': 3, 'M': 6,
          'meg': 6, 'Meg': 6, 'MEG': 6, 'G': 9, 'T': 12}
RE_RKM = re.compile('([0-9]+)(R|f|p|n|u|µ|μ|m|k|K|M|G|T)([0-9]+)')
RE_VAL = re.compile('([+-]?(?:[0-9]+\\.?[0-9]*|\\.[0-9]+))([eE][+-]?[0-9]+)?(meg|Meg|MEG|f|p|n|u|µ|μ|m|k|K|M|G|T)?(Ω|ohm|Ohm|Hz|F|H|V|A|s)?')


def _finite(v):
    return v if math.isfinite(v) else None


def _to_float(s):
    try:
        return _finite(float(s))
    except (ValueError, OverflowError):
        return None


def parse_value(t):
    if is_num(t):
        try:
            v = float(t)
        except OverflowError:
            return None
        return _finite(v)
    if not is_str(t):
        return None
    s = re.sub(r'\s+', '', t)
    if not s or len(s) > 40:
        return None
    m = RE_RKM.fullmatch(s)
    if m:
        e = 0 if m.group(2) == 'R' else PREFIX[m.group(2)]
        return _to_float(m.group(1) + '.' + m.group(3) + 'e' + str(e))
    m = RE_VAL.fullmatch(s)
    if not m:
        return None
    if m.group(2) and m.group(3):
        return None
    if m.group(3):
        return _to_float(m.group(1) + 'e' + str(PREFIX[m.group(3)]))
    return _to_float(m.group(1) + (m.group(2) or ''))


def _sci_digits(a):
    """Shortest round-trip digits of a positive double: (d, E) with value = d[0].d[1:] x 10^E."""
    s = repr(float(a))
    if 'e' in s or 'E' in s:
        mant, ex = re.split('[eE]', s)
        exp = int(ex)
    else:
        mant, exp = s, 0
    ip, _, fp = mant.partition('.')
    allx = ip + fp
    stripped = allx.lstrip('0')
    lz = len(allx) - len(stripped)
    d = stripped.rstrip('0') or '0'
    return d, len(ip) - 1 - lz + exp


def _inc_digits(s):
    a = list(s)
    i = len(a) - 1
    while i >= 0:
        if a[i] == '9':
            a[i] = '0'
            i -= 1
        else:
            a[i] = chr(ord(a[i]) + 1)
            break
    return ('1' if i < 0 else '') + ''.join(a)


SUFFIX = {-15: 'f', -12: 'p', -9: 'n', -6: 'u', -3: 'm', 0: '', 3: 'k', 6: 'Meg', 9: 'G', 12: 'T'}


def format_value(v):
    if not is_num(v) or not math.isfinite(v):
        return None
    if v == 0:
        return '0'
    neg = v < 0
    d, E = _sci_digits(abs(v))
    if len(d) > 6:
        up = d[6] >= '5'
        head = d[:6]
        if up:
            inc = _inc_digits(head)
            if len(inc) > len(head):
                E += 1
                head = inc[:-1]
            else:
                head = inc
        d = head.rstrip('0') or '0'
    e3 = min(12, max(-15, (E // 3) * 3))
    ni = E - e3 + 1
    if ni <= 0:
        m = '0.' + '0' * (-ni) + d
    elif len(d) <= ni:
        m = d + '0' * (ni - len(d))
    else:
        m = d[:ni] + '.' + d[ni:]
    return ('-' if neg else '') + m + SUFFIX[e3]


def norm_value(t):
    v = parse_value(t)
    return None if v is None else format_value(v)


# ---------- source specs (spec 5.4) ----------
FUNCS = {'SIN': (3, 6), 'PULSE': (2, 7), 'EXP': (2, 6), 'PWL': (2, 400)}
RE_SPEC_CHARS = re.compile('[A-Za-z0-9 .,+\\-()Ωµμ\t]*')


def parse_spec(t):
    if not is_str(t) or not t.strip():
        return {'error': 'the source has no value'}
    if len(t) > 2000:
        return {'error': 'the source value is too long'}
    if not RE_SPEC_CHARS.fullmatch(t):
        return {'error': 'the source value has characters that are not allowed'}
    single = parse_value(t)
    if single is not None:
        return {'items': [{'k': 'DC', 'args': [single]}], 'text': 'DC ' + format_value(single)}
    toks = re.sub(r'[(),]', lambda m: ' ' + m.group(0) + ' ', t).split()
    items, seen = [], set()
    i = 0
    fn = False

    def num():
        nonlocal i
        v = parse_value(toks[i]) if i < len(toks) else None
        if v is None:
            return None
        i += 1
        return v
    while i < len(toks):
        k = toks[i].upper()
        i += 1
        if k in ('DC', 'AC'):
            if k in seen:
                return {'error': 'the source has two ' + k + ' items'}
            seen.add(k)
            a = num()
            if a is None:
                return {'error': k + ' needs a number'}
            args = [a]
            if k == 'AC':
                save = i
                p = num()
                if p is not None:
                    args.append(p)
                else:
                    i = save
            items.append({'k': k, 'args': args})
        elif k in FUNCS:
            if fn:
                return {'error': 'the source has two functions'}
            fn = True
            if i >= len(toks) or toks[i] != '(':
                return {'error': k + ' needs parentheses'}
            i += 1
            args = []
            while i < len(toks) and toks[i] != ')':
                if toks[i] == ',':
                    i += 1
                    continue
                v = num()
                if v is None:
                    return {'error': 'a value in ' + k + ' is not correct'}
                args.append(v)
            if i >= len(toks) or toks[i] != ')':
                return {'error': k + ' has no closing parenthesis'}
            i += 1
            lo, hi = FUNCS[k]
            if len(args) < lo or len(args) > hi or (k == 'PWL' and len(args) % 2):
                return {'error': k + ' has the wrong number of values'}
            items.append({'k': k, 'args': args})
        else:
            return {'error': 'unknown item "' + toks[i - 1][:20] + '" in the source value'}
    if not items:
        return {'error': 'the source has no value'}
    items.sort(key=lambda it: 0 if it['k'] == 'DC' else 1 if it['k'] == 'AC' else 2)
    parts = []
    for it in items:
        vals = ' '.join(format_value(a) for a in it['args'])
        parts.append(it['k'] + '(' + vals + ')' if it['k'] in FUNCS else it['k'] + ' ' + vals)
    return {'items': items, 'text': ' '.join(parts)}


# ---------- model text validation (spec 6.2) ----------
ELEMENT_FIRST = 'RCLDQMJEGFHVIXBKSWT'
RE_MODEL_CHARS = re.compile('[\\x20-\\x7E\\t\\r\\n]*')


def validate_model(text, kind):
    errors = []
    out = {'ok': False, 'errors': errors, 'name': None, 'mtype': None, 'nodes': None, 'text': ''}
    if not is_str(text) or not text.strip():
        errors.append('the model text is empty')
        return out
    if len(text) > MAX_MODEL_CHARS:
        errors.append('the model text is longer than 50,000 characters')
        return out
    if not RE_MODEL_CHARS.fullmatch(text):
        errors.append('the model text must be printable ASCII')
        return out
    if kind not in ('model', 'subckt'):
        errors.append('the kind must be "model" or "subckt"')
        return out
    raw = [l.rstrip(' \t') for l in re.sub(r'\r\n?', '\n', text).split('\n')]
    logical = []
    for l in raw:
        s = l.strip()
        if s.startswith('+'):
            if not logical:
                errors.append('a "+" line has no line before it')
                return out
            logical[-1] += ' ' + s[1:].strip()
        else:
            logical.append(s)
    models = subs = 0
    in_sub = ended = False
    first = True
    for s in logical:
        if not s or s.startswith('*'):
            continue
        toks = s.split()
        w = toks[0].lower()
        if ended:
            errors.append('text after .ends is not allowed')
            break
        if w.startswith('.'):
            if w == '.model':
                if kind == 'subckt' and not in_sub:
                    errors.append('.model is only allowed inside the subcircuit')
                    break
                m = re.match(r'\.model\s+([^\s(]+)\s*([A-Za-z]+)', s, re.I)
                if not m:
                    errors.append('a .model line is not correct')
                    break
                models += 1
                if kind == 'model':
                    out['name'] = m.group(1)
                    out['mtype'] = m.group(2).upper()
            elif w == '.subckt':
                if kind != 'subckt':
                    errors.append('.subckt is not allowed in a model of kind "model"')
                    break
                if in_sub or subs:
                    errors.append('only one subcircuit is allowed')
                    break
                if not first:
                    errors.append('.subckt must be the first line')
                    break
                subs += 1
                in_sub = True
                out['name'] = toks[1] if len(toks) > 1 else None
                nodes = []
                for x in toks[2:]:
                    if '=' in x or re.match(r'params:', x, re.I):
                        break
                    nodes.append(x)
                out['nodes'] = len(nodes)
            elif w == '.ends':
                if not in_sub:
                    errors.append('.ends has no .subckt')
                    break
                in_sub = False
                ended = True
            elif w == '.param':
                if not in_sub:
                    errors.append('.param is only allowed inside the subcircuit')
                    break
            else:
                errors.append('the command ' + toks[0][:20] + ' is not allowed')
                break
        else:
            if not in_sub:
                errors.append('only one .model line is allowed' if kind == 'model' else 'element lines are only allowed inside the subcircuit')
                break
            if s[0].upper() not in ELEMENT_FIRST:
                errors.append('the element line "' + s[:20] + '" is not allowed')
                break
        first = False
    if not errors:
        if kind == 'model' and models != 1:
            errors.append('a model of kind "model" needs exactly one .model line')
        if kind == 'subckt' and (subs != 1 or not ended):
            errors.append('a subcircuit needs one .subckt line and one .ends line')
        if out['name'] and (not RE_SHEET.fullmatch(out['name']) or out['name'].upper().startswith('MS_')):
            errors.append('the model name is not correct')
    out['text'] = '\n'.join(raw).strip('\n')
    out['ok'] = not errors
    return out


# ---------- geometry (spec 4.1, 4.4) ----------
def xform(dx, dy, rot, mirror):
    if mirror:
        dx = -dx
    for _ in range(int(rot or 0) & 3):
        dx, dy = -dy, dx
    return dx, dy


def block_shape(child):
    ports = child.get('ports') if isinstance(child, dict) and isinstance(child.get('ports'), list) else []
    nl = nr = 0
    pins = []
    for p in ports:
        name = p['name'] if isinstance(p, dict) and is_str(p.get('name')) else '?'
        if isinstance(p, dict) and p.get('dir') == 'out':
            nr += 1
            pins.append((name, 8, 2 * nr))
        else:
            nl += 1
            pins.append((name, 0, 2 * nl))
    return {'pins': pins, 'w': 8, 'h': 2 * max(nl, nr, 1) + 2}


def part_pins(part, sheets):
    if part['type'] == 'SHEET':
        child = sheets.get(part.get('sheet')) if is_str(part.get('sheet')) else None
        local = block_shape(child)['pins']
    else:
        local = TYPES[part['type']]['pins']
    out = []
    x0, y0 = int(part['x']), int(part['y'])
    for name, dx, dy in local:
        rx, ry = xform(dx, dy, part.get('rot', 0), part.get('mirror') is True)
        out.append((name, x0 + rx, y0 + ry))
    return out


def on_seg(px, py, a, b):
    cross = (b[0] - a[0]) * (py - a[1]) - (b[1] - a[1]) * (px - a[0])
    if cross != 0:
        return False
    return min(a[0], b[0]) <= px <= max(a[0], b[0]) and min(a[1], b[1]) <= py <= max(a[1], b[1])


# ---------- ordering (spec 5.3) ----------
def _runs(s):
    return re.findall(r'[0-9]+|[^0-9]+', s.upper())


def nat_key(s):
    """Sort key equal to the natural order of spec 5.3 (and the page's natCmp)."""
    key = []
    for r in _runs(s):
        if r[0].isdigit():
            st = r.lstrip('0') or '0'
            key.append((0, len(st), st, len(r)))
        else:
            key.append((1, r))
    return key


def nat_cmp_key(s):
    # Digit runs and text runs at the same position compare as text in the page: a digit
    # sorts before a letter in ordinal order, because '0'-'9' < 'A'-'Z' < '_'. Thus (0, ...) < (1, ...)
    # is correct only if the text run starts with a character above '9'. All names are A-Z, 0-9, _.
    return (nat_key(s), s.upper())


# ---------- one sheet: connectivity and net names (spec 5.1, 5.2) ----------
class _Nets:
    def __init__(self):
        self.parent = {}

    def add(self, k):
        if k not in self.parent:
            self.parent[k] = k
        return k

    def find(self, k):
        if k not in self.parent:
            return None
        r = k
        while self.parent[r] != r:
            r = self.parent[r]
        while self.parent[k] != r:
            self.parent[k], k = r, self.parent[k]
        return r

    def union(self, a, b):
        x, y = self.find(self.add(a)), self.find(self.add(b))
        if x != y:
            self.parent[y] = x


GND = ('gnd',)


def sheet_nets(sheet, sheets, is_top, err, warn):
    parts = sheet.get('parts') if isinstance(sheet.get('parts'), list) else []
    wires = sheet.get('wires') if isinstance(sheet.get('wires'), list) else []
    labels = sheet.get('labels') if isinstance(sheet.get('labels'), list) else []
    grounds = sheet.get('grounds') if isinstance(sheet.get('grounds'), list) else []
    ports = sheet.get('ports') if isinstance(sheet.get('ports'), list) else []
    u = _Nets()
    pts = []
    pin_info = []
    for p in parts:
        if not geom_ok(p):
            pin_info.append([])
            continue
        pins = []
        for name, x, y in part_pins(p, sheets):
            pts.append((x, y))
            pins.append((name, u.add((x, y))))
        pin_info.append(pins)
    ok_wires = []
    for w in wires:
        if not (isinstance(w, dict) and isinstance(w.get('a'), list) and isinstance(w.get('b'), list)
                and len(w['a']) >= 2 and len(w['b']) >= 2
                and is_int(w['a'][0]) and is_int(w['a'][1]) and is_int(w['b'][0]) and is_int(w['b'][1])):
            err('a wire has coordinates that are not correct')
            continue
        a = (int(w['a'][0]), int(w['a'][1]))
        b = (int(w['b'][0]), int(w['b'][1]))
        ok_wires.append((a, b))
        pts.append(a)
        pts.append(b)
        u.union(a, b)

    def point_of(o, what):
        if not isinstance(o, dict) or not is_int(o.get('x')) or not is_int(o.get('y')):
            err(what + ' has coordinates that are not correct')
            return None
        k = (int(o['x']), int(o['y']))
        pts.append(k)
        return u.add(k)
    label_keys, ground_keys, port_keys = [], [], []
    for l in labels:
        if not isinstance(l, dict) or not valid_net(l.get('name')):
            err('the net label "' + str(l.get('name') if isinstance(l, dict) else l)[:32] + '" is not a correct name')
            continue
        k = point_of(l, 'the net label ' + l['name'])
        if k:
            label_keys.append((l['name'].upper(), k))
    for g in grounds:
        k = point_of(g, 'a ground symbol')
        if k:
            ground_keys.append(k)
    port_names = set()
    for p in ports:
        if not isinstance(p, dict) or not valid_net(p.get('name')) or is_ground_name(p['name']):
            err('the port "' + str(p.get('name') if isinstance(p, dict) else p)[:32] + '" is not a correct name')
            continue
        un = p['name'].upper()
        if un in port_names:
            err('the port ' + un + ' is on the sheet two times')
            continue
        port_names.add(un)
        k = point_of(p, 'the port ' + un)
        if k:
            (label_keys if is_top else port_keys).append((un, k))
    if is_top and port_names:
        warn('ports on the top sheet act as net labels')
    for a, b in ok_wires:
        for x, y in pts:
            if on_seg(x, y, a, b):
                u.union((x, y), a)
    u.add(GND)
    for k in ground_keys:
        u.union(k, GND)
    by_name = {}
    for name, k in label_keys:
        if is_ground_name(name):
            u.union(k, GND)
        elif name in by_name:
            u.union(k, by_name[name])
        else:
            by_name[name] = k
    info = {}

    def inf(k):
        r = u.find(k)
        if r not in info:
            info[r] = {'pins': 0, 'labels': set(), 'ports': [], 'gnd': False, 'name': None}
        return info[r]
    inf(GND)['gnd'] = True
    for pins in pin_info:
        for _, k in pins:
            inf(k)['pins'] += 1
    for name, k in label_keys:
        if not is_ground_name(name):
            inf(k)['labels'].add(name)
    for name, k in port_keys:
        inf(k)['ports'].append(name)
    used = set(n for n, _ in label_keys) | set(n for n, _ in port_keys)
    for n in info.values():
        if n['gnd']:
            n['name'] = '0'
            if n['ports']:
                err('the port ' + n['ports'][0] + ' is connected to ground')
            continue
        if len(n['ports']) > 1:
            ps = sorted(n['ports'])
            err('the ports ' + ' and '.join(ps) + ' are connected')
            n['name'] = ps[0]
            continue
        if len(n['ports']) == 1:
            n['name'] = n['ports'][0]
            continue
        if n['labels']:
            names = sorted(n['labels'])
            n['name'] = names[0]
            if len(names) > 1:
                warn('a net has two or more names: ' + ', '.join(names) + '. The netlist uses ' + names[0])
    for name, k in label_keys:
        n = inf(k)
        if not n['pins'] and not n['gnd']:
            warn('the net label ' + name + ' touches no pin')
    for name, k in port_keys:
        if not inf(k)['pins']:
            warn('the port ' + name + ' touches no pin')
    return {'u': u, 'info': info, 'pin_info': pin_info, 'used': used}


# ---------- the netlist (spec 5) ----------
def ascii_line(s, mx):
    s = s if is_str(s) else ''
    return re.sub(r'[^\x20-\x7E]', '?', s)[:mx].strip(' ')


def resolver(sheets, models, errors):
    name_owner = {}
    for sid in sorted(sheets):
        s = sheets[sid]
        if not valid_sheet_name(s.get('name')):
            errors.append({'sheet': sid, 'msg': 'the sheet name "' + str(s.get('name'))[:32] + '" is not correct'})
            continue
        un = s['name'].upper()
        if un in name_owner:
            errors.append({'sheet': sid, 'msg': 'the name ' + un + ' is used two times'})
        else:
            name_owner[un] = 'sheet'
    user = {}
    for mid in sorted(models):
        m = models[mid]
        if not is_str(m.get('name')):
            errors.append({'model': mid, 'msg': 'a model record has no name'})
            continue
        v = validate_model(m.get('text'), m.get('kind'))
        un = m['name'].upper()
        if not v['ok']:
            user[un] = {'bad': v['errors'][0]}
            continue
        if not v['name'] or v['name'].upper() != un:
            user[un] = {'bad': 'the name in the text is not ' + un}
            continue
        if un in name_owner or un in BUILTIN:
            errors.append({'model': mid, 'msg': 'the name ' + un + ' is used two times'})
            continue
        name_owner[un] = 'model'
        user[un] = {'name': un, 'kind': m.get('kind'), 'mtype': v['mtype'], 'nodes': v['nodes'], 'text': v['text'], 'license': m.get('license')}

    def resolve(n):
        un = str(n).upper()
        if un in BUILTIN:
            return dict(BUILTIN[un], name=un, builtin=True)
        return user.get(un)
    return resolve


def analyze_sheet(sid, sheets, is_top, resolve, err, warn):
    s = sheets[sid]
    parts = s.get('parts') if isinstance(s.get('parts'), list) else []
    elems = []
    names, refs = set(), set()
    for idx, p in enumerate(parts):
        if not isinstance(p, dict) or not is_str(p.get('type')) or p['type'] not in TYPES:
            err('a part has an unknown type "' + str(p.get('type') if isinstance(p, dict) else p)[:16] + '"')
            continue
        if not valid_ref(p.get('ref')):
            err('the reference "' + str(p.get('ref'))[:16] + '" is not correct')
            continue
        if not geom_ok(p):
            err('the part ' + p['ref'] + ' has a position that is not correct')
            continue
        if p['ref'].upper() in refs:
            err('the reference ' + p['ref'].upper() + ' is used two times')
            continue
        refs.add(p['ref'].upper())
        t = TYPES[p['type']]
        letter, model = t['letter'], None
        if 'model' in t:
            pm = p.get('model')
            if pm is not None and pm != '' and not is_str(pm):
                err('the part ' + p['ref'] + ' has a model name that is not correct')
                continue
            model = resolve(pm or t['model'])
            if not model:
                err('the part ' + p['ref'] + ' uses the unknown model ' + str(pm)[:32])
                continue
            if 'bad' in model:
                err('the model ' + str(pm).upper() + ' is not correct: ' + model['bad'])
                continue
            if model['kind'] == 'subckt':
                letter = 'X'
        ref = p['ref'].upper()
        ename = ref if ref.startswith(letter) else letter + ref
        if ename in names:
            err('the element name ' + ename + ' is used two times')
            continue
        names.add(ename)
        elems.append({'p': p, 'idx': idx, 'ename': ename, 'model': model})
    elems.sort(key=lambda e: nat_cmp_key(e['ename']))
    nets = sheet_nets(s, sheets, is_top, err, warn)
    counter = [0]

    def net_name(key):
        n = nets['info'][nets['u'].find(key)]
        if not n['name']:
            while True:
                counter[0] += 1
                if 'N' + str(counter[0]) not in nets['used']:
                    break
            n['name'] = 'N' + str(counter[0])
        return n['name']
    for e in elems:
        for _, k in nets['pin_info'][e['idx']]:
            net_name(k)
    return s, elems, nets, net_name


def make_netlist(state):
    errors, warnings = [], []
    cs = clean_state(state, errors)
    project, sheets, models = cs['project'], cs['sheets'], cs['models']

    def fail():
        return {'algo': ALGO, 'ok': False, 'text': '', 'errors': errors, 'warnings': warnings}
    sheet_ids = sorted(sheets)
    if len(sheet_ids) > MAX_SHEETS:
        errors.append({'msg': 'the project has more than 64 sheets'})
        return fail()
    resolve = resolver(sheets, models, errors)
    top = project.get('top')
    if not is_str(top) or top not in sheets:
        errors.append({'msg': 'the project has no top sheet'})
        return fail()
    if errors:
        return fail()
    reach = []

    def walk(sid, path):
        if len(path) > MAX_DEPTH:
            errors.append({'sheet': sid, 'msg': 'the hierarchy has more than 8 levels'})
            return
        if sid not in reach:
            reach.append(sid)
        parts = sheets[sid].get('parts') if isinstance(sheets[sid].get('parts'), list) else []
        for p in parts:
            if not isinstance(p, dict) or p.get('type') != 'SHEET':
                continue
            ps = p.get('sheet')
            if not is_str(ps) or ps not in sheets:
                errors.append({'sheet': sid, 'ref': p.get('ref'), 'msg': 'the block ' + str(p.get('ref')) + ' refers to a sheet that does not exist'})
                continue
            if ps in path:
                errors.append({'sheet': sid, 'ref': p.get('ref'), 'msg': 'the sheet ' + str(sheets[ps].get('name')) + ' contains itself'})
                continue
            walk(ps, path + [ps])
    walk(top, [top])
    if errors:
        return fail()
    for sid in sheet_ids:
        if sid not in reach:
            warnings.append({'sheet': sid, 'msg': 'the sheet ' + sheets[sid]['name'] + ' is not used'})
    used_models = set()

    def body(sid):
        is_top = sid == top

        def err(msg):
            errors.append({'sheet': sid, 'msg': msg})

        def warn(msg):
            warnings.append({'sheet': sid, 'msg': msg})
        s, elems, nets, net_name = analyze_sheet(sid, sheets, is_top, resolve, err, warn)
        for e in elems:
            for pname, k in nets['pin_info'][e['idx']]:
                n = nets['info'][nets['u'].find(k)]
                if n['pins'] == 1 and not n['gnd'] and not n['labels'] and not n['ports']:
                    warn('pin ' + e['p']['ref'] + '.' + pname + ' is not connected')
        lines = []
        for e in elems:
            p = e['p']
            t = TYPES[p['type']]
            nodes = [net_name(k) for _, k in nets['pin_info'][e['idx']]]
            if p['type'] == 'SHEET':
                lines.append(' '.join([e['ename']] + nodes + [sheets[p['sheet']]['name'].upper()]))
            elif t.get('value') == 'num':
                v = norm_value(p.get('value'))
                if v is None:
                    err('the part ' + p['ref'] + ' has no correct value')
                    continue
                lines.append(' '.join([e['ename']] + nodes + [v]))
            elif t.get('value') == 'spec':
                sp = parse_spec(p.get('value'))
                if 'error' in sp:
                    err('the source ' + p['ref'] + ': ' + sp['error'])
                    continue
                lines.append(' '.join([e['ename']] + nodes + [sp['text']]))
            else:
                m = e['model']
                if m['kind'] == 'subckt':
                    if m['nodes'] != len(nodes):
                        err('the subcircuit ' + m['name'] + ' needs ' + str(len(nodes)) + ' nodes for ' + p['ref'])
                        continue
                    lines.append(' '.join([e['ename']] + nodes + [m['name']]))
                else:
                    if m['mtype'] not in t['mtypes']:
                        err('the model ' + m['name'] + ' is not a ' + (' or '.join(t['mtypes']) or 'subcircuit') + ' model (' + p['ref'] + ')')
                        continue
                    lines.append(' '.join([e['ename']] + nodes + ([nodes[2]] if t.get('bulk') else []) + [m['name']]))
                used_models.add(m['name'])
        ports = [] if is_top else [p['name'].upper() for p in (s.get('ports') if isinstance(s.get('ports'), list) else [])
                                   if isinstance(p, dict) and valid_net(p.get('name'))]
        return {'lines': lines, 'sname': s['name'].upper(), 'ports': ports}
    top_body = body(top)
    subs = sorted([body(sid) for sid in reach if sid != top], key=lambda b: b['sname'])
    # analysis (spec 5.6)
    analysis = None
    lst = project.get('analyses') if isinstance(project.get('analyses'), list) else []
    act = project.get('active')
    if is_integer(act) and act >= 0:
        a = lst[int(act)] if int(act) < len(lst) else None
        f = norm_value
        if not isinstance(a, dict):
            errors.append({'msg': 'the active analysis does not exist'})
        elif a.get('type') == 'op':
            analysis = '.op'
        elif a.get('type') == 'tran':
            st, sp = f(a.get('step')), f(a.get('stop'))
            s0 = '0' if a.get('start') in (None, '') else f(a.get('start'))
            if not st or not sp or not s0:
                errors.append({'msg': 'the transient analysis has values that are not correct'})
            else:
                analysis = '.tran ' + st + ' ' + sp + (' ' + s0 if s0 != '0' else '')
        elif a.get('type') == 'ac':
            sw = a['sweep'].lower() if is_str(a.get('sweep')) else ''
            n = a.get('points')
            f1, f2 = f(a.get('fstart')), f(a.get('fstop'))
            if sw not in ('dec', 'oct', 'lin') or not is_integer(n) or n < 1 or n > 100000 or not f1 or not f2:
                errors.append({'msg': 'the AC analysis has values that are not correct'})
            else:
                analysis = '.ac ' + sw + ' ' + str(int(n)) + ' ' + f1 + ' ' + f2
        elif a.get('type') == 'dc':
            src = a['source'].upper() if is_str(a.get('source')) else ''
            v1, v2, dv = f(a.get('start')), f(a.get('stop')), f(a.get('step'))
            ok = re.fullmatch(r'[VI][A-Z0-9_]*', src) is not None and any(l.split(' ')[0] == src for l in top_body['lines'])
            if not ok or not v1 or not v2 or not dv:
                errors.append({'msg': 'the DC analysis has values that are not correct'})
            else:
                analysis = '.dc ' + src + ' ' + v1 + ' ' + v2 + ' ' + dv
        else:
            errors.append({'msg': 'the analysis type is not known'})
    if errors:
        return fail()
    blocks = [['* ' + (ascii_line(project.get('title'), 80) or 'mini-spice circuit'), '* mini-spice netlist, algorithm 1',
               '* top sheet: ' + top_body['sname']]]
    for b in subs:
        blocks.append(['.subckt ' + ' '.join([b['sname']] + b['ports'])] + b['lines'] + ['.ends ' + b['sname']])
    blocks.append(['* sheet ' + top_body['sname']] + top_body['lines'])
    ml = []
    for n in sorted(used_models):
        m = resolve(n)
        if not m.get('builtin'):
            ml.append('* user model ' + m['name'] + ', license: ' + (ascii_line(m.get('license'), 80) or 'not given'))
        ml.append(m['text'])
    if ml:
        blocks.append(ml)
    blocks.append(([analysis] if analysis else []) + ['.end'])
    text = '\n\n'.join('\n'.join(b) for b in blocks) + '\n'
    if len(text) > MAX_TEXT_CHARS:
        errors.append({'msg': 'the netlist is longer than 200,000 characters'})
        return fail()
    return {'algo': ALGO, 'ok': True, 'text': text, 'errors': errors, 'warnings': warnings}


def _rev(r):
    v = r.get('rev') if isinstance(r, dict) else None
    return int(v) if is_integer(v) else 0


def sources_of(state):
    st = state if isinstance(state, dict) else {}
    return {'project': _rev(st.get('project')),
            'sheets': {k: _rev(v) for k, v in sorted((st.get('sheets') or {}).items())},
            'models': {k: _rev(v) for k, v in sorted((st.get('models') or {}).items())}}


def main(argv):
    if len(argv) == 4 and argv[1] == '--model':
        with open(argv[3], encoding='utf-8') as fh:
            v = validate_model(fh.read(), argv[2])
        print(json.dumps({k: v[k] for k in ('ok', 'errors', 'name', 'mtype', 'nodes')}, indent=2))
        return 0 if v['ok'] else 1
    if len(argv) not in (2, 3) or (len(argv) == 3 and argv[2] != '--json'):
        print(__doc__, file=sys.stderr)
        return 2
    with open(argv[1], encoding='utf-8') as fh:
        state = json.load(fh)
    r = make_netlist(state)
    if len(argv) == 3:
        r['sources'] = sources_of(state)
        print(json.dumps(r, indent=2))
    else:
        if not r['ok']:
            for e in r['errors']:
                print('error: ' + e['msg'], file=sys.stderr)
            return 1
        sys.stdout.write(r['text'])
    for w in r['warnings']:
        print('warning: ' + w['msg'], file=sys.stderr)
    return 0 if r['ok'] else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
