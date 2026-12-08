/* ---------- 第零章 · 表 ---------- */
const FLAT = ISLE_INV.map(([p, i, q]) => { const pl = ISLE_PLAYERS.find(r => r[0] === p), it = ISLE_ITEMS.find(r => r[0] === i); return [pl[1], pl[2], it[1], it[2], q]; });
const flatLine = r => r.join(',');

dev('#fourFig', box => {
  const file = $('[data-k="file"]', box), note = $('[data-k="note"]', box);
  const put = (lines, cls) => { file.innerHTML = lines.map((l, i) => '<span class="' + (cls[i] || '') + '">' + esc(l) + '</span>').join('\n'); };
  const acts = [
    () => {
      let n = 0; const lines = FLAT.map(r => { if (r[0] === '豆子') { n++; if (n < 3) return flatLine(['小豆'].concat(r.slice(1))); } return flatLine(r); });
      put(lines, lines.map(l => l.startsWith('小豆') ? 'hi' : l.startsWith('豆子') ? 'bad' : ''));
      note.innerHTML = '<p><b>麻烦一：一件事记了好几遍。</b></p><p>“豆子, 18”写了 3 遍。豆子改名叫“小豆”，粗心的程序只改了前两行。现在文件里有“小豆”也有“豆子”，谁也说不清是不是同一个人。</p>';
    },
    () => {
      const at = FLAT.findIndex(r => r[2] === '石镐');
      put(FLAT.map(flatLine), FLAT.map((r, i) => i < at ? 'dim' : i === at ? 'hi' : ''));
      note.innerHTML = '<p><b>麻烦二：找东西要从头翻。</b></p><p>想知道谁有石镐，只能从第一行开始读，读到第 ' + (at + 1) + ' 行才找到。而且找到了也不能停：后面会不会还有人有石镐？要读完全部 ' + FLAT.length + ' 行才敢说。一百万行就要读一百万行。</p>';
    },
    () => {
      const a = FLAT.map(flatLine).concat(['小格,20,火把,方块,4']), b = FLAT.map(flatLine).concat(['阿木,16,面包,食物,2']);
      put(b, b.map((l, i) => i === b.length - 1 ? 'hi' : ''));
      note.innerHTML = '<p><b>麻烦三：两个人一起改会丢。</b></p><ol class="plain"><li>甲、乙两个程序同时把文件读进来，各有一份 ' + FLAT.length + ' 行的拷贝。</li><li>甲在自己那份后面加一行“小格,20,火把,方块,4”，写回文件。</li><li>乙在自己那份后面加一行“阿木,16,面包,食物,2”，也写回文件。</li></ol><p>乙的那份里根本没有火把那一行，于是甲加的火把被整个盖掉了（左边只剩乙的面包）。</p>';
    },
    () => {
      const all = FLAT.map(flatLine).join('\n'), cut = Math.floor(all.length * 2 / 3), lines = all.slice(0, cut).split('\n');
      put(lines, lines.map((l, i) => i === lines.length - 1 ? 'bad' : ''));
      note.innerHTML = '<p><b>麻烦四：写到一半断电。</b></p><p>程序正在把文件从头写一遍，写到三分之二时停电了。文件只剩 ' + lines.length + ' 行，最后一行只有半截：“' + esc(lines[lines.length - 1]) + '”。后面那几行，连同舅舅的石镐，全没了。</p>';
    },
  ];
  btnRow($('[data-k="btns"]', box), ['麻烦一：记了好几遍', '麻烦二：从头翻', '麻烦三：一起改', '麻烦四：断电'], 0, i => acts[i]());
  acts[0]();
});

dev('#c0tables', box => {
  const db = islandDB();
  box.innerHTML = ['players', 'items', 'inv'].map(n => tblHtml(db, n)).join('');
});

dev('#indepFig', box => {
  let way = 0, n = 15;
  const ways = ['一个大文件', '按人分成小文件', '另外做一份目录'];
  const cost = [
    n => n,                                  // 从头读到尾
    n => n,                                  // 每个人的文件都要打开看一遍
    n => Math.ceil(Math.log2(n + 1)) + 1,    // 目录按东西排好，对半找，再读一行
  ];
  const draw = () => {
    const vals = cost.map(f => f(n)), mx = Math.max(...vals);
    $('[data-k="bars"]', box).innerHTML = ways.map((w, i) => '<div><span>' + (i === way ? '<b style="font-family:inherit;font-weight:700">' + w + '</b>' : w) + '</span><i class="' + (i === 2 ? 't' : '') + '" style="width:' + Math.max(0.3, vals[i] / mx * 100) + '%"></i><b>' + vals[i].toLocaleString() + '</b></div>').join('');
    $('.say', box).innerHTML = [
      '一个大文件：要读完全部 ' + n.toLocaleString() + ' 行，才知道还有没有别人有石镐。',
      '按人分成小文件：问的是“谁有石镐”，不是“小格有什么”，所以每个人的文件都得打开，加起来还是 ' + n.toLocaleString() + ' 行。放法要配合问法。',
      '另外做一份目录：目录按东西的名字排好了序，像查字典一样对半翻，' + vals[2] + ' 步就找到。行数翻了十倍，步数只多三四步。这份“目录”就是第二部的索引。',
    ][way] + '三种放法，问的那句 SQL 一个字都没改。';
  };
  btnRow($('[data-k="ways"]', box), ways, 0, i => { way = i; draw(); });
  slider('indepN', v => (n = 15 * Math.pow(10, v - 1)).toLocaleString() + ' 行', () => draw());
});
