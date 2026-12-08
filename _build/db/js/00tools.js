/* ---------- 《表》公用件：方格岛的数据、网页里的小 SQL 引擎、画表 ----------
   规则和主线 ku.py 的第 4、5 步一样：三值逻辑、聚合不管 NULL、相关子查询、LEFT JOIN、约束整条语句一起撤销。
   用法：const db = islandDB(); const r = sqlRun(db, 'SELECT …'); r = {cols, rows} 或 {msg, n}；出错抛 SqlErr。 */
const ISLE_PLAYERS = [[1, '小格', 20, '2026-01-03'], [2, '豆子', 18, '2026-01-05'], [3, '舅舅', 20, '2026-01-03'], [4, '阿木', 16, '2026-02-11'], [5, '米粒', 20, '2026-02-14']];
const ISLE_ITEMS = [[1, '木头', '材料', 64], [2, '石头', '材料', 64], [3, '煤', '材料', 64], [4, '木棍', '材料', 64], [5, '火把', '方块', 64], [6, '木镐', '工具', 1], [7, '石镐', '工具', 1], [8, '苹果', '食物', 64], [9, '面包', '食物', 64], [10, '沙子', '材料', 64]];
const ISLE_INV = [[1, 1, 12], [1, 4, 6], [1, 6, 1], [1, 8, 3], [2, 1, 30], [2, 2, 9], [2, 3, 4], [3, 2, 40], [3, 3, 16], [3, 5, 8], [3, 7, 1], [4, 8, 5], [4, 10, 20], [5, 1, 2], [5, 9, 2]];
const ISLE_RECIPES = [[4, 1, 1], [5, 4, 1], [5, 3, 1], [6, 1, 3], [6, 4, 2], [7, 2, 3], [7, 4, 2]];
const ISLE_GAMES = [[1, 1, 1, 12, 40], [2, 2, 1, 7, 55], [3, 1, 2, 15, 38], [4, 3, 2, 21, 30], [5, 2, 3, 9, 61], [6, 4, 3, 5, 70], [7, 1, 4, 18, 35], [8, 3, 4, 19, 33], [9, 5, 5, 11, 44], [10, 2, 5, 14, 50], [11, 1, 6, 22, 31], [12, 4, 6, 8, 66]];
const ISLE_KIND = {'~': '水', '.': '草', '#': '石', 'T': '树', ':': '沙', '@': '草'};
const ISLE_SCHEMA = [
  "CREATE TABLE players (id INT PRIMARY KEY, name TEXT NOT NULL UNIQUE, hp INT DEFAULT 20 CHECK (hp >= 0 AND hp <= 20), joined TEXT)",
  "CREATE TABLE items (id INT PRIMARY KEY, name TEXT NOT NULL UNIQUE, kind TEXT NOT NULL, stack INT DEFAULT 64)",
  "CREATE TABLE inv (player INT REFERENCES players(id) ON DELETE CASCADE, item INT REFERENCES items(id), qty INT NOT NULL CHECK (qty > 0), PRIMARY KEY (player, item))",
  "CREATE TABLE recipes (product INT REFERENCES items(id), part INT REFERENCES items(id), qty INT, PRIMARY KEY (product, part))",
  "CREATE TABLE games (id INT PRIMARY KEY, player INT REFERENCES players(id) ON DELETE CASCADE, day INT, score INT, steps INT)",
  "CREATE TABLE tiles (x INT, y INT, kind TEXT, PRIMARY KEY (x, y))"
];
class SqlErr extends Error {}
const SQL_KW = new Set('SELECT DISTINCT FROM WHERE AS AND OR NOT IS NULL LIKE IN BETWEEN ORDER BY ASC DESC LIMIT GROUP HAVING JOIN ON LEFT INNER EXISTS COUNT SUM AVG MIN MAX CREATE TABLE PRIMARY KEY REFERENCES UNIQUE INSERT INTO VALUES UPDATE SET DELETE VIEW CHECK DROP CASCADE DEFAULT UNION EXCEPT INTERSECT ALL CASE WHEN THEN ELSE END INDEX EXPLAIN BEGIN COMMIT ROLLBACK'.split(' '));
const SQL_AGG = ['COUNT', 'SUM', 'AVG', 'MIN', 'MAX'];
function sqlTokens(sql){
  const rx = /\s*(?:(--[^\n]*)|(\d+\.\d+|\d+)|('(?:[^']|'')*')|([A-Za-z_一-鿿][\w一-鿿]*)|(<>|!=|<=|>=|\|\||[(),.*=<>+\-/%;?]))/y;
  const out = []; let i = 0;
  while (i < sql.length) {
    rx.lastIndex = i; const m = rx.exec(sql);
    if (!m || rx.lastIndex === i) { if (!sql.slice(i).trim()) break; throw new SqlErr('看不懂第 ' + (i + 1) + ' 个字附近：“' + sql.slice(i, i + 8) + '”'); }
    i = rx.lastIndex;
    if (m[1]) continue;
    if (m[2]) out.push(['num', m[2].includes('.') ? parseFloat(m[2]) : parseInt(m[2], 10)]);
    else if (m[3]) out.push(['str', m[3].slice(1, -1).replace(/''/g, "'")]);
    else if (m[4]) out.push(SQL_KW.has(m[4].toUpperCase()) ? ['kw', m[4].toUpperCase()] : ['name', m[4]]);
    else if (m[5]) out.push(['op', m[5] === '!=' ? '<>' : m[5]]);
  }
  out.push(['end', null]);
  return out;
}
function SqlParser(sql, params){
  const t = sqlTokens(sql); let i = 0, np = 0; params = params || [];
  const peek = k => t[i + (k || 0)], take = () => t[i++];
  const at = (k, v) => peek()[0] === k && (v === undefined || peek()[1] === v);
  const kw = (...w) => at('kw') && w.includes(peek()[1]) ? take()[1] : null;
  const expect = (k, v) => { if (!at(k, v)) { const g = peek(); throw new SqlErr('这里要 ' + (v || ({name: '名字', num: '数'}[k] || k)) + '，看到的是 ' + (g[1] === null ? '结尾' : g[1])); } return take(); };
  const name = () => expect('name')[1];
  const is = (a, b) => a[0] === b[0] && a[1] === b[1];
  function select(){
    expect('kw', 'SELECT');
    const q = {distinct: !!kw('DISTINCT'), cols: [], from: [], where: null, group: [], having: null, order: [], limit: null, setop: null};
    for (;;) {
      if (at('op', '*')) { take(); q.cols.push([['star', null], null]); }
      else if (at('name') && is(peek(1), ['op', '.']) && is(peek(2), ['op', '*'])) { const tn = name(); take(); take(); q.cols.push([['star', tn], null]); }
      else { const e = expr(); const al = kw('AS') ? name() : (at('name') ? name() : null); q.cols.push([e, al]); }
      if (!at('op', ',')) break; take();
    }
    if (kw('FROM')) { q.from.push(fromItem()); while (at('op', ',')) { take(); q.from.push(fromItem()); } }
    if (kw('WHERE')) q.where = expr();
    if (kw('GROUP')) { expect('kw', 'BY'); q.group.push(expr()); while (at('op', ',')) { take(); q.group.push(expr()); } if (kw('HAVING')) q.having = expr(); }
    let op = kw('UNION', 'EXCEPT', 'INTERSECT');
    if (op) { if (op === 'UNION' && kw('ALL')) op = 'UNION ALL'; q.setop = [op, select()]; return q; }
    if (kw('ORDER')) { expect('kw', 'BY'); for (;;) { const e = expr(); const d = kw('ASC', 'DESC') === 'DESC'; q.order.push([e, d]); if (!at('op', ',')) break; take(); } }
    if (kw('LIMIT')) q.limit = expect('num')[1];
    return q;
  }
  function fromItem(){
    let left = tableRef();
    for (;;) {
      let kind = 'INNER';
      if (kw('LEFT')) kind = 'LEFT'; else if (!kw('INNER') && !at('kw', 'JOIN')) return left;
      expect('kw', 'JOIN'); const right = tableRef(); expect('kw', 'ON');
      left = ['join', kind, left, right, expr()];
    }
  }
  function tableRef(){
    if (at('op', '(')) { take(); const sub = select(); expect('op', ')'); kw('AS'); return ['derived', sub, name()]; }
    const tn = name(); const a = kw('AS') ? name() : (at('name') ? name() : tn);
    return ['table', tn, a];
  }
  function expr(){ let e = and_(); while (kw('OR')) e = ['bin', 'OR', e, and_()]; return e; }
  function and_(){ let e = not_(); while (kw('AND')) e = ['bin', 'AND', e, not_()]; return e; }
  function not_(){
    if (at('kw', 'NOT') && is(peek(1), ['kw', 'EXISTS'])) { take(); const e = atom(); return ['exists', e[1], true]; }
    if (kw('NOT')) return ['not', not_()];
    return cmp();
  }
  function cmp(){
    const e = add();
    if (at('op') && ['=', '<>', '<', '>', '<=', '>='].includes(peek()[1])) return ['bin', take()[1], e, add()];
    if (kw('IS')) { const neg = !!kw('NOT'); expect('kw', 'NULL'); return ['isnull', e, neg]; }
    const neg = !!kw('NOT');
    if (kw('LIKE')) return ['like', e, add(), neg];
    if (kw('BETWEEN')) { const lo = add(); expect('kw', 'AND'); const hi = add(); const r = ['bin', 'AND', ['bin', '>=', e, lo], ['bin', '<=', e, hi]]; return neg ? ['not', r] : r; }
    if (kw('IN')) {
      expect('op', '(');
      if (at('kw', 'SELECT')) { const sub = select(); expect('op', ')'); return ['insub', e, sub, neg]; }
      const vals = [expr()]; while (at('op', ',')) { take(); vals.push(expr()); } expect('op', ')');
      return ['in', e, vals, neg];
    }
    if (neg) throw new SqlErr('NOT 后面要跟 LIKE、BETWEEN 或 IN');
    return e;
  }
  function add(){ let e = mul(); while (at('op') && ['+', '-', '||'].includes(peek()[1])) e = ['bin', take()[1], e, mul()]; return e; }
  function mul(){ let e = unary(); while (at('op') && ['*', '/', '%'].includes(peek()[1])) e = ['bin', take()[1], e, unary()]; return e; }
  function unary(){ if (at('op', '-')) { take(); return ['bin', '-', ['val', 0], unary()]; } return atom(); }
  function atom(){
    const tok = peek();
    if (tok[0] === 'kw' && SQL_AGG.includes(tok[1]) && is(peek(1), ['op', '('])) {
      const f = take()[1]; take(); const dist = !!kw('DISTINCT'); let arg = null;
      if (at('op', '*')) take(); else arg = expr();
      expect('op', ')'); return ['agg', f, arg, dist];
    }
    if (kw('EXISTS')) { expect('op', '('); const sub = select(); expect('op', ')'); return ['exists', sub, false]; }
    if (at('op', '(') && is(peek(1), ['kw', 'SELECT'])) { take(); const sub = select(); expect('op', ')'); return ['sub', sub]; }
    if (kw('CASE')) { const arms = []; while (kw('WHEN')) { const c = expr(); expect('kw', 'THEN'); arms.push([c, expr()]); } const other = kw('ELSE') ? expr() : ['val', null]; expect('kw', 'END'); return ['case', arms, other]; }
    if (at('op', '?')) { take(); if (np >= params.length) throw new SqlErr('问号比给的参数多'); return ['val', params[np++]]; }
    if (tok[0] === 'num' || tok[0] === 'str') { take(); return ['val', tok[1]]; }
    if (kw('NULL')) return ['val', null];
    if (at('op', '(')) { take(); const e = expr(); expect('op', ')'); return e; }
    if (tok[0] === 'name') { let n = name(); if (at('op', '.')) { take(); n += '.' + name(); } return ['col', n]; }
    throw new SqlErr('这里要一个值或者列名，看到的是 ' + (tok[1] === null ? '结尾' : tok[1]));
  }
  function names(){ expect('op', '('); const o = [name()]; while (at('op', ',')) { take(); o.push(name()); } expect('op', ')'); return o; }
  function action(){ if (at('kw', 'ON')) { take(); expect('kw', 'DELETE'); if (kw('CASCADE')) return 'CASCADE'; expect('kw', 'SET'); expect('kw', 'NULL'); return 'SET NULL'; } return 'RESTRICT'; }
  function statement(){
    if (at('kw', 'SELECT')) return ['select', select()];
    if (kw('CREATE')) {
      if (kw('VIEW')) { const n = name(); expect('kw', 'AS'); return ['view', n, select()]; }
      expect('kw', 'TABLE'); const n = name(); expect('op', '(');
      const cols = [], fks = [], checks = []; let key = [];
      for (;;) {
        if (at('name') && peek()[1].toUpperCase() === 'FOREIGN') { take(); expect('kw', 'KEY'); const mine = names(); expect('kw', 'REFERENCES'); const tn = name(); fks.push([mine, tn, names(), action()]); }
        else if (kw('PRIMARY')) { expect('kw', 'KEY'); key = names(); }
        else if (kw('CHECK')) { expect('op', '('); checks.push(expr()); expect('op', ')'); }
        else {
          const c = {name: name(), typ: String(take()[1]).toUpperCase(), notnull: false, unique: false, def: null, check: null};
          for (;;) {
            if (kw('PRIMARY')) { expect('kw', 'KEY'); key = [c.name]; }
            else if (kw('NOT')) { expect('kw', 'NULL'); c.notnull = true; }
            else if (kw('UNIQUE')) c.unique = true;
            else if (kw('DEFAULT')) c.def = atom()[1];
            else if (kw('CHECK')) { expect('op', '('); c.check = expr(); expect('op', ')'); }
            else if (kw('REFERENCES')) { const tn = name(); fks.push([[c.name], tn, names(), action()]); }
            else break;
          }
          cols.push(c);
        }
        if (!at('op', ',')) break; take();
      }
      expect('op', ')');
      return ['create', n, cols, key.length ? key : [cols[0].name], checks, fks];
    }
    if (kw('INSERT')) {
      expect('kw', 'INTO'); const tn = name(); let cols = null;
      if (at('op', '(')) cols = names();
      if (at('kw', 'SELECT')) return ['insert', tn, cols, null, select()];
      expect('kw', 'VALUES'); const rows = [];
      for (;;) { expect('op', '('); const r = [expr()]; while (at('op', ',')) { take(); r.push(expr()); } expect('op', ')'); rows.push(r); if (!at('op', ',')) break; take(); }
      return ['insert', tn, cols, rows, null];
    }
    if (kw('UPDATE')) { const tn = name(); expect('kw', 'SET'); const sets = []; for (;;) { const c = name(); expect('op', '='); sets.push([c, expr()]); if (!at('op', ',')) break; take(); } return ['update', tn, sets, kw('WHERE') ? expr() : null]; }
    if (kw('DELETE')) { expect('kw', 'FROM'); const tn = name(); return ['delete', tn, kw('WHERE') ? expr() : null]; }
    if (kw('DROP')) { kw('TABLE', 'VIEW'); return ['drop', name()]; }
    throw new SqlErr('不认识的语句开头：' + peek()[1]);
  }
  const st = statement();
  if (at('op', ';')) take();
  if (!at('end')) throw new SqlErr('多出来的：' + peek()[1]);
  return st;
}
/* 表达式写回成字 */
function sqlText(e){
  const k = e[0];
  if (k === 'val') return e[1] === null ? 'NULL' : typeof e[1] === 'string' ? "'" + e[1] + "'" : String(e[1]);
  if (k === 'col') return e[1];
  if (k === 'not') return 'NOT ' + sqlText(e[1]);
  if (k === 'isnull') return sqlText(e[1]) + (e[2] ? ' IS NOT NULL' : ' IS NULL');
  if (k === 'like') return sqlText(e[1]) + (e[3] ? ' NOT' : '') + ' LIKE ' + sqlText(e[2]);
  if (k === 'in') return sqlText(e[1]) + (e[3] ? ' NOT' : '') + ' IN (' + e[2].map(sqlText).join(', ') + ')';
  if (k === 'bin') return ['AND', 'OR'].includes(e[1]) ? '(' + sqlText(e[2]) + ' ' + e[1] + ' ' + sqlText(e[3]) + ')' : sqlText(e[2]) + ' ' + e[1] + ' ' + sqlText(e[3]);
  if (k === 'agg') return e[1] + '(' + (e[3] ? 'DISTINCT ' : '') + (e[2] === null ? '*' : sqlText(e[2])) + ')';
  if (k === 'case') return 'CASE…END';
  if (k === 'sub') return '(子查询)';
  return '?';
}
/* 去哪儿找列：先找自己这一行，再找外层查询的那一行 */
function SqlEnv(cols, row, outer, db, group){ this.cols = cols; this.row = row; this.outer = outer || null; this.db = db; this.group = group || null; }
SqlEnv.prototype.get = function(c){
  let i = this.cols.indexOf(c);
  if (i >= 0) return this.row[i];
  if (!c.includes('.')) {
    const hit = []; this.cols.forEach((x, j) => { if (x.split('.').pop() === c) hit.push(j); });
    if (hit.length === 1) return this.row[hit[0]];
    if (hit.length > 1) throw new SqlErr('说不清是哪张表的：' + c);
  }
  if (this.outer) return this.outer.get(c);
  throw new SqlErr('没有这一列：' + c);
};
const sqlLike = (s, p) => new RegExp('^' + [...p].map(c => c === '%' ? '.*' : c === '_' ? '.' : c.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('') + '$', 'si').test(s);
/* 三值逻辑：true / false / null（不知道） */
function sqlEv(e, env){
  const k = e[0];
  if (k === 'val') return e[1];
  if (k === 'col') return env.get(e[1]);
  if (k === 'not') { const v = sqlEv(e[1], env); return v === null ? null : !v; }
  if (k === 'isnull') { const v = sqlEv(e[1], env) === null; return e[2] ? !v : v; }
  if (k === 'like') { const s = sqlEv(e[1], env), p = sqlEv(e[2], env); if (s === null || p === null) return null; return sqlLike(String(s), String(p)) !== e[3]; }
  if (k === 'in' || k === 'insub') {
    const v = sqlEv(e[1], env);
    const vals = k === 'in' ? e[2].map(x => sqlEv(x, env)) : sqlSelect(env.db, e[2], env).rows.map(r => r[0]);
    if (v === null) return k === 'insub' && !vals.length ? e[3] : null;
    const hit = vals.some(x => x !== null && x === v);
    const r = hit ? true : (vals.includes(null) ? null : false);
    return e[3] ? (r === null ? null : !r) : r;
  }
  if (k === 'agg') {
    if (!env.group) throw new SqlErr(e[1] + '(…) 只能写在 SELECT、HAVING 或 ORDER BY 里');
    if (e[2] === null) return env.group.length;
    let vals = env.group.map(g => sqlEv(e[2], g)).filter(v => v !== null);
    if (e[3]) vals = [...new Set(vals)];
    if (e[1] === 'COUNT') return vals.length;
    if (!vals.length) return null;
    if (e[1] === 'SUM') return vals.reduce((a, b) => a + b, 0);
    if (e[1] === 'AVG') return vals.reduce((a, b) => a + b, 0) / vals.length;
    return vals.reduce((a, b) => (e[1] === 'MIN' ? (b < a ? b : a) : (b > a ? b : a)));
  }
  if (k === 'sub') { const r = sqlSelect(env.db, e[1], env); return r.rows.length ? r.rows[0][0] : null; }
  if (k === 'exists') return (sqlSelect(env.db, e[1], env).rows.length > 0) !== e[2];
  if (k === 'case') { for (const [c, v] of e[1]) if (sqlEv(c, env) === true) return sqlEv(v, env); return sqlEv(e[2], env); }
  if (k === 'bin') {
    const op = e[1];
    if (op === 'AND') { const a = sqlEv(e[2], env); if (a === false) return false; const b = sqlEv(e[3], env); if (b === false) return false; return a === null || b === null ? null : true; }
    if (op === 'OR') { const a = sqlEv(e[2], env); if (a === true) return true; const b = sqlEv(e[3], env); if (b === true) return true; return a === null || b === null ? null : false; }
    const a = sqlEv(e[2], env), b = sqlEv(e[3], env);
    if (a === null || b === null) return null;
    switch (op) {
      case '+': return a + b; case '-': return a - b; case '*': return a * b;
      case '/': if (b === 0) return null; return Number.isInteger(a) && Number.isInteger(b) ? Math.trunc(a / b) : a / b;
      case '%': return b === 0 ? null : a % b;
      case '||': return String(a) + String(b);
      case '=': return a === b; case '<>': return a !== b; case '<': return a < b; case '>': return a > b; case '<=': return a <= b; case '>=': return a >= b;
    }
  }
  throw new SqlErr('不认识的表达式');
}
function sqlHasAgg(e){
  if (!Array.isArray(e)) return false;
  if (e[0] === 'agg') return true;
  if (e[0] === 'sub' || e[0] === 'exists') return false;
  if (e[0] === 'insub') return sqlHasAgg(e[1]);
  return e.slice(1).some(x => Array.isArray(x) && (typeof x[0] === 'string' ? sqlHasAgg(x) : x.some(y => sqlHasAgg(y))));
}
function sqlTable(db, name){
  const t = db.T[name];
  if (!t) throw new SqlErr('没有这张表：' + name);
  if (t.view) { const r = sqlSelect(db, t.view, null); return {name, cols: r.cols, rows: r.rows}; }
  return t;
}
function sqlFrom(db, item, outer){
  if (item[0] === 'table') { const t = sqlTable(db, item[1]); return [t.cols.map(c => item[2] + '.' + c), t.rows.slice()]; }
  if (item[0] === 'derived') { const r = sqlSelect(db, item[1], outer); return [r.cols.map(c => item[2] + '.' + c), r.rows]; }
  const [, kind, l, r, on] = item;
  const [lc, lr] = sqlFrom(db, l, outer), [rc, rr] = sqlFrom(db, r, outer), cols = lc.concat(rc), out = [];
  lr.forEach(x => { let hit = false; rr.forEach(y => { if (sqlEv(on, new SqlEnv(cols, x.concat(y), outer, db)) === true) { out.push(x.concat(y)); hit = true; } }); if (!hit && kind === 'LEFT') out.push(x.concat(rc.map(() => null))); });
  return [cols, out];
}
const sqlKey = v => v === null ? [0, 0] : typeof v === 'string' ? [2, v] : [1, v];
const sqlCmp = (a, b) => { const x = sqlKey(a), y = sqlKey(b); return x[0] - y[0] || (x[1] < y[1] ? -1 : x[1] > y[1] ? 1 : 0); };
/* opt.trace：记下每一步（给“分组的过程”这类装置用） */
function sqlSelect(db, q, outer, trace){
  let cols = [], rows = [[]];
  q.from.forEach(it => { const [c, r] = sqlFrom(db, it, outer); cols = cols.concat(c); const nr = []; rows.forEach(x => r.forEach(y => nr.push(x.concat(y)))); rows = nr; });
  if (trace) trace.push({k: 'from', cols, rows: rows.map(r => r.slice())});
  let envs = rows.map(r => new SqlEnv(cols, r, outer, db));
  if (q.where) { envs = envs.filter(e => sqlEv(q.where, e) === true); if (trace) trace.push({k: 'where', cols, rows: envs.map(e => e.row)}); }
  const grouped = q.group.length || q.cols.some(([e]) => sqlHasAgg(e)) || q.having;
  if (grouped) {
    const real = cols.map(c => c.split('.').pop()).concat(cols), alias = {};
    q.cols.forEach(([e, a]) => { if (a) alias[a] = e; });
    const gexp = q.group.map(g => g[0] === 'col' && alias[g[1]] && !real.includes(g[1]) ? alias[g[1]] : g);
    const groups = new Map();
    envs.forEach(e => { const k = JSON.stringify(gexp.map(g => sqlEv(g, e))); if (!groups.has(k)) groups.set(k, []); groups.get(k).push(e); });
    if (!groups.size && !q.group.length) groups.set('[]', []);
    envs = [...groups.values()].map(m => { const rep = m[0] || new SqlEnv(cols, cols.map(() => null), outer, db); return new SqlEnv(rep.cols, rep.row, outer, db, m); });
    if (trace) trace.push({k: 'group', cols, groups: envs.map(e => e.group.map(g => g.row))});
    if (q.having) { const all = envs; envs = envs.filter(e => sqlEv(q.having, e) === true); if (trace) trace.push({k: 'having', keep: envs.length, kept: all.map(e => envs.includes(e))}); }
  }
  const oc = [], ex = [];
  q.cols.forEach(([e, a]) => {
    if (e[0] === 'star') cols.forEach(c => { if (e[1] === null || c.split('.')[0] === e[1]) { oc.push(c.split('.').pop()); ex.push(['col', c]); } });
    else { oc.push(a || sqlText(e).split('.').pop()); ex.push(e); }
  });
  let out = envs.map(e => [ex.map(x => sqlEv(x, e)), e]);
  if (q.distinct) { const seen = new Set(); out = out.filter(([r]) => { const k = JSON.stringify(r); if (seen.has(k)) return false; seen.add(k); return true; }); }
  if (q.setop) {
    const [op, q2] = q.setop, r2 = sqlSelect(db, q2, outer).rows, a = out.map(([r]) => r), key = r => JSON.stringify(r);
    const uniq = arr => { const s = new Set(); return arr.filter(r => { const k = key(r); if (s.has(k)) return false; s.add(k); return true; }); };
    const s2 = new Set(r2.map(key));
    const res = op === 'UNION ALL' ? a.concat(r2) : op === 'UNION' ? uniq(a.concat(r2)) : op === 'EXCEPT' ? uniq(a.filter(r => !s2.has(key(r)))) : uniq(a.filter(r => s2.has(key(r))));
    return {cols: oc, rows: res};
  }
  const short = cols.map(c => c.split('.').pop());
  for (let j = q.order.length - 1; j >= 0; j--) {
    const [e, desc] = q.order[j];
    const kf = ([r, env]) => e[0] === 'val' && Number.isInteger(e[1]) ? r[e[1] - 1] : e[0] === 'col' && oc.includes(e[1]) && !short.includes(e[1]) ? r[oc.indexOf(e[1])] : sqlEv(e, env);
    out = out.map((p, i) => [p, kf(p), i]).sort((a, b) => (desc ? -1 : 1) * sqlCmp(a[1], b[1]) || a[2] - b[2]).map(x => x[0]);
  }
  let res = out.map(([r]) => r);
  if (q.limit !== null) res = res.slice(0, q.limit);
  if (trace) trace.push({k: 'out', cols: oc, rows: res});
  return {cols: oc, rows: res};
}
/* 改数据：整条语句先在副本上做，全部约束都过了才换上去 */
function sqlCheckTable(db, t){
  const keys = new Set();
  t.rows.forEach(r => {
    if (r.length !== t.cols.length) throw new SqlErr(t.name + ' 有 ' + t.cols.length + ' 列，这一行给了 ' + r.length + ' 个值');
    const env = new SqlEnv(t.cols.map(c => t.name + '.' + c), r, null, db);
    t.defs.forEach((c, i) => {
      const v = r[i];
      if (v !== null && ((c.typ === 'INT' && !Number.isInteger(v)) || (c.typ === 'TEXT' && typeof v !== 'string') || (c.typ === 'REAL' && typeof v !== 'number'))) throw new SqlErr(t.name + '.' + c.name + ' 要 ' + c.typ + '，给的是 ' + JSON.stringify(v));
      if (c.notnull && v === null) throw new SqlErr(t.name + '.' + c.name + ' 不能是 NULL');
      if (c.check && sqlEv(c.check, env) === false) throw new SqlErr(t.name + '.' + c.name + ' 没通过检查：' + sqlText(c.check));
    });
    const k = t.ki.map(i => r[i]);
    if (k.some(x => x === null)) throw new SqlErr('主键 ' + t.key.join('、') + ' 不能是 NULL');
    const ks = JSON.stringify(k);
    if (keys.has(ks)) throw new SqlErr('主键重复：' + t.name + ' 里 ' + t.key.join('、') + ' = ' + k.join(', '));
    keys.add(ks);
    t.fks.forEach(([mine, other, theirs]) => {
      const v = mine.map(c => r[t.cols.indexOf(c)]); if (v.includes(null)) return;
      const pt = db.T[other], pj = theirs.map(c => pt.cols.indexOf(c));
      if (!pt.rows.some(pr => pj.every((j, x) => pr[j] === v[x]))) throw new SqlErr(t.name + '(' + mine.join(',') + ') = ' + v.join(', ') + '，可是 ' + other + ' 里没有这一行');
    });
    t.checks.forEach(ch => { if (sqlEv(ch, env) === false) throw new SqlErr(t.name + ' 没通过检查：' + sqlText(ch)); });
  });
  t.defs.forEach((c, i) => { if (c.unique) { const v = t.rows.map(r => r[i]).filter(x => x !== null); if (new Set(v).size !== v.length) throw new SqlErr(t.name + '.' + c.name + ' 要求不重复'); } });
}
function sqlRefsTo(db, t){ const out = []; Object.values(db.T).forEach(x => { if (x.view) return; x.fks.forEach(([mine, other, theirs, act]) => { if (other === t.name) out.push([x, mine.map(c => x.cols.indexOf(c)), theirs.map(c => t.cols.indexOf(c)), act]); }); }); return out; }
function sqlOnDelete(db, t, row, log){
  sqlRefsTo(db, t).forEach(([x, mi, ti, act]) => {
    const v = ti.map(i => row[i]), m = r => mi.every((i, j) => r[i] === v[j]);
    const hit = x.rows.filter(m); if (!hit.length) return;
    if (act === 'CASCADE') { x.rows = x.rows.filter(r => !m(r)); if (log) log.push('级联删掉 ' + x.name + ' 里 ' + hit.length + ' 行'); hit.forEach(r => sqlOnDelete(db, x, r, log)); }
    else if (act === 'SET NULL') x.rows = x.rows.map(r => m(r) ? r.map((c, i) => mi.includes(i) ? null : c) : r);
    else throw new SqlErr(x.name + ' 里还有 ' + hit.length + ' 行引用它（' + mi.map(i => x.cols[i]).join(',') + ' = ' + v.join(', ') + '），不能删');
  });
}
function sqlRun(db, sql, params){
  const st = SqlParser(sql, params), kind = st[0];
  if (kind === 'select') return sqlSelect(db, st[1], null);
  if (kind === 'create') {
    const [, name, cols, key, checks, fks] = st;
    if (db.T[name]) throw new SqlErr('已经有 ' + name + ' 了');
    fks.forEach(f => { if (!db.T[f[1]] && f[1] !== name) throw new SqlErr(name + ' 引用的表 ' + f[1] + ' 不存在'); });
    db.T[name] = {name, defs: cols, cols: cols.map(c => c.name), key, ki: key.map(k => cols.findIndex(c => c.name === k)), checks, fks, rows: []};
    return {msg: '建好了表 ' + name, n: 0};
  }
  if (kind === 'view') { db.T[st[1]] = {name: st[1], view: st[2]}; return {msg: '建好了视图 ' + st[1], n: 0}; }
  if (kind === 'drop') {
    if (!db.T[st[1]]) throw new SqlErr('没有 ' + st[1]);
    Object.values(db.T).forEach(t => { if (!t.view && t.name !== st[1] && t.fks.some(f => f[1] === st[1])) throw new SqlErr(t.name + ' 还在引用 ' + st[1] + '，不能删'); });
    delete db.T[st[1]]; return {msg: '删掉了 ' + st[1], n: 0};
  }
  const t = db.T[st[1]];
  if (!t) throw new SqlErr('没有这张表：' + st[1]);
  if (t.view) throw new SqlErr(st[1] + ' 是视图，这本书的视图只能读');
  const snap = {}; Object.values(db.T).forEach(x => { if (!x.view) snap[x.name] = x.rows; x.rows = x.rows && x.rows.slice(); });
  const log = []; let n = 0;
  try {
    const envOf = r => new SqlEnv(t.cols.map(c => st[1] + '.' + c), r, null, db);
    if (kind === 'insert') {
      const [, , cols0, rows0, sub] = st, cols = cols0 || t.cols;
      const rows = rows0 ? rows0.map(r => r.map(e => sqlEv(e, new SqlEnv([], [], null, db)))) : sqlSelect(db, sub, null).rows;
      rows.forEach(r => { if (r.length !== cols.length) throw new SqlErr('给了 ' + cols.length + ' 列的名字、' + r.length + ' 个值'); const m = {}; cols.forEach((c, i) => m[c] = r[i]); t.rows.push(t.defs.map(c => c.name in m ? m[c.name] : c.def)); n++; });
    } else if (kind === 'update') {
      const [, , sets, w] = st;
      t.rows = t.rows.map(r => {
        const env = envOf(r); if (w && sqlEv(w, env) !== true) return r;
        const nr = r.slice(); sets.forEach(([c, e]) => { const i = t.cols.indexOf(c); if (i < 0) throw new SqlErr('没有这一列：' + c); nr[i] = sqlEv(e, env); });
        sqlRefsTo(db, t).forEach(([x, mi, ti]) => { const ov = ti.map(i => r[i]), nv = ti.map(i => nr[i]); if (JSON.stringify(ov) !== JSON.stringify(nv) && x.rows.some(xr => mi.every((i, j) => xr[i] === ov[j]))) throw new SqlErr(x.name + ' 里还有行引用 ' + t.name + ' 的这一行，不能改它被引用的列'); });
        n++; return nr;
      });
    } else if (kind === 'delete') {
      const w = st[2], gone = [];
      t.rows = t.rows.filter(r => { if (!w || sqlEv(w, envOf(r)) === true) { gone.push(r); return false; } return true; });
      n = gone.length; gone.forEach(r => sqlOnDelete(db, t, r, log));
    }
    Object.values(db.T).forEach(x => { if (!x.view) sqlCheckTable(db, x); });
  } catch (err) {
    Object.values(db.T).forEach(x => { if (!x.view) x.rows = snap[x.name]; });
    throw err;
  }
  return {msg: ({insert: '放进了 ', update: '改了 ', delete: '删掉了 '}[kind]) + n + ' 行' + (log.length ? '；' + log.join('；') : ''), n};
}
function islandDB(){
  const db = {T: {}};
  ISLE_SCHEMA.forEach(s => sqlRun(db, s));
  const tiles = []; ISLAND.forEach((line, y) => [...line].forEach((ch, x) => tiles.push([x, y, ISLE_KIND[ch]])));
  [['players', ISLE_PLAYERS], ['items', ISLE_ITEMS], ['inv', ISLE_INV], ['recipes', ISLE_RECIPES], ['games', ISLE_GAMES], ['tiles', tiles]].forEach(([n, rows]) => { db.T[n].rows = rows.map(r => r.slice()); });
  return db;
}
function sqlCopy(db){ const o = {T: {}}; Object.entries(db.T).forEach(([k, t]) => { o.T[k] = Object.assign({}, t, t.rows ? {rows: t.rows.map(r => r.slice())} : {}); }); return o; }
/* 画一张表：opt = {caption, key:[列名], hi(row, i)->'hi'|'bad'|'gone', cell(v, col, row)->类名, limit, numeric} */
function tableHtml(cols, rows, opt){
  opt = opt || {};
  const lim = opt.limit || 60, num = cols.map((c, j) => rows.length > 0 && rows.every(r => r[j] === null || typeof r[j] === 'number'));
  let h = '<table class="dbt">' + (opt.caption ? '<caption>' + opt.caption + '</caption>' : '') + '<tr>' + cols.map(c => '<th' + ((opt.key || []).includes(c) ? ' class="k"' : '') + '>' + esc(c) + '</th>').join('') + '</tr>';
  rows.slice(0, lim).forEach((r, i) => {
    const rc = opt.hi ? opt.hi(r, i) : '';
    h += '<tr' + (rc ? ' class="' + rc + '"' : '') + '>' + r.map((v, j) => { let cl = v === null ? 'null' : num[j] ? 'n' : ''; if (opt.cell) { const x = opt.cell(v, cols[j], r, j); if (x) cl += ' ' + x; } return '<td' + (cl ? ' class="' + cl.trim() + '"' : '') + '>' + (v === null ? 'NULL' : esc(typeof v === 'number' && !Number.isInteger(v) ? +v.toFixed(2) : v)) + '</td>'; }).join('') + '</tr>';
  });
  if (rows.length > lim) h += '<tr><td colspan="' + cols.length + '" class="null">……还有 ' + (rows.length - lim) + ' 行</td></tr>';
  if (!rows.length) h += '<tr><td colspan="' + cols.length + '" class="null">（一行都没有）</td></tr>';
  return h + '</table>';
}
const tblHtml = (db, name, opt) => { const t = sqlTable(db, name); return tableHtml(t.cols, t.rows, Object.assign({caption: '<b>' + name + '</b> · ' + t.rows.length + ' 行', key: t.key}, opt || {})); };
/* 一个 SQL 框：box 里要有 textarea.sql、[data-x="run"]、.sqlout；ex = [[按钮名, SQL]] */
function sqlBox(box, db, opt){
  opt = opt || {};
  const ta = $('textarea.sql', box), out = $('.sqlout', box), exs = $('[data-k="ex"]', box);
  const run = () => {
    const sql = ta.value.trim(); if (!sql) return;
    try {
      const r = sqlRun(opt.db ? opt.db() : db, sql);
      out.innerHTML = r.cols ? tableHtml(r.cols, r.rows, {caption: r.rows.length + ' 行'}) : '<p class="ok">' + esc(r.msg) + '</p>';
      if (opt.after) opt.after(r, sql);
    } catch (err) { out.innerHTML = '<p class="err">出错：' + esc(err instanceof SqlErr ? err.message : '程序出了问题（' + err.message + '）') + '</p>'; if (opt.after) opt.after(null, sql, err); }
  };
  $('[data-x="run"]', box).addEventListener('click', run);
  ta.addEventListener('keydown', e => { if (e.key === 'Enter' && (e.metaKey || e.ctrlKey)) { e.preventDefault(); run(); } });
  if (exs && opt.ex) { exs.innerHTML = opt.ex.map((x, i) => '<button class="btn" data-i="' + i + '">' + x[0] + '</button>').join(''); exs.addEventListener('click', e => { const b = e.target.closest('button'); if (!b) return; ta.value = opt.ex[+b.dataset.i][1]; run(); }); }
  return {run, set: s => { ta.value = s; run(); }};
}
