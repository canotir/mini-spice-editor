// Run the netlist core of skill/mini-spice/assets/index.html (the <script id="ms-core"> block) on JSON input.
// Usage: node netlist_js.js INDEX_HTML FIXTURE_DIR  -> JSON results on stdout.
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const html = fs.readFileSync(process.argv[2], 'utf8');
const m = /<script id="ms-core">([\s\S]*?)<\/script>/.exec(html);
if (!m) { console.error('ms-core script not found'); process.exit(2); }
const ctx = { module: { exports: null } };
vm.runInNewContext(m[1], ctx);
const C = ctx.module.exports;
const dir = process.argv[3];
const out = { nets: {}, values: [] };
for (const f of fs.readdirSync(dir).filter(f => f.endsWith('.json') && f !== 'values.json').sort()) {
  const r = C.makeNetlist(JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8')));
  out.nets[f] = { ok: r.ok, text: r.text, errors: r.errors.map(e => e.msg) };
}
for (const v of JSON.parse(fs.readFileSync(path.join(dir, 'values.json'), 'utf8')))
  out.values.push([v, C.normValue(v), typeof v === 'string' ? (C.parseSpec(v).text || null) : null]);
process.stdout.write(JSON.stringify(out));
