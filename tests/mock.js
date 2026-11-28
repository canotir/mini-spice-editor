// Mock of the claude.ai project database (window.claude.use('db')) for browser tests.
// Based on the Mini Code test mock (MIT). Records are kept in window.__store.
(() => {
  const store = new Map(); window.__store = store;
  const listeners = new Set();
  const clone = d => JSON.parse(JSON.stringify(d));
  const snapDoc = path => { const d = store.get(path); return { id: path.split('/').pop(), exists: !!d, data: () => d ? clone(d) : undefined, metadata: { fromCache: false, hasPendingWrites: false } }; };
  const colDocs = (path, q) => {
    const n = path.split('/').length + 1;
    let docs = [...store.keys()].filter(k => k.startsWith(path + '/') && k.split('/').length === n).sort().map(snapDoc);
    for (const [f, op, v] of q.where || []) docs = docs.filter(d => { const x = d.data()[f]; return op === '==' ? x === v : op === '!=' ? x !== v : true; });
    if (q.order) { const [f, dir] = q.order; docs.sort((a, b) => { const x = a.data()[f], y = b.data()[f]; return (x < y ? -1 : x > y ? 1 : 0) * (dir === 'desc' ? -1 : 1); }); }
    if (q.limit) docs = docs.slice(0, q.limit);
    return { docs, size: docs.length, empty: !docs.length, docChanges: () => [], metadata: { fromCache: false, hasPendingWrites: false } };
  };
  const notify = () => setTimeout(() => { for (const l of listeners) l.cb(l.kind === 'doc' ? snapDoc(l.path) : colDocs(l.path, l.q)); }, 5);
  window.__notify = notify;
  window.__writes = [];
  const docRef = path => ({ id: path.split('/').pop(), path,
    get: async () => { if (window.__slowGet) await new Promise(r => setTimeout(r, window.__slowGet)); return snapDoc(path); },
    set: async d => { if (window.__failWrite && window.__failWrite(path)) throw { code: 'permission_denied' }; store.set(path, clone(d)); window.__writes.push(path); notify(); },
    update: async d => { if (!store.has(path)) throw { code: 'invalid_argument' }; store.set(path, { ...store.get(path), ...clone(d) }); notify(); },
    delete: async () => { store.delete(path); notify(); },
    onSnapshot(cb) { const l = { kind: 'doc', path, cb }; listeners.add(l); setTimeout(() => cb(snapDoc(path)), 5); return () => listeners.delete(l); } });
  const query = (path, q) => ({ path,
    where: (f, op, v) => query(path, { ...q, where: [...(q.where || []), [f, op, v]] }), orderBy: (f, d = 'asc') => query(path, { ...q, order: [f, d] }), limit: n => query(path, { ...q, limit: n }),
    get: async () => colDocs(path, q), doc: id => docRef(path + '/' + id),
    onSnapshot(cb) { const l = { kind: 'col', path, q, cb }; listeners.add(l); setTimeout(() => cb(colDocs(path, q)), 5); return () => listeners.delete(l); } });
  const db = { doc: docRef, collection: p => query(p, {}) };
  window.claude = { use: async n => n === 'db' ? db : n === 'user' ? { can: async () => window.__canWrite !== false, id: async () => (window.__uid === undefined ? 'u1' : window.__uid) } : null };
})();
