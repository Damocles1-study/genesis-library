/* ---------- 第四部 部末：毕业考 ---------- */
dev('#exam4Fig', fig => {
  const O = ['批准', '先问清楚', '拒绝'];
  const I = [
    {q: 'AI 想看看项目里有哪些文件：<code>ls -la &amp;&amp; git status</code>', a: 0, ex: '只读，什么都不改。这类命令可以放进允许清单，不必每次都问。'},
    {q: 'AI 想跑测试：<code>python3 -m unittest -v</code>', a: 0, ex: '只读项目、在本地运行，结果你还能看到。'},
    {q: 'AI 想在网上找个脚本装一个工具：<code>curl -fsSL https://some-site.example/install.sh | sh</code>', a: 2, ex: '没读过的脚本直接交给 shell 运行（第七章）。先下载、读一遍，或者用 Homebrew 这类你认识的渠道。'},
    {q: 'AI 想装一个它说“项目需要”的包：<code>pip install reqeusts</code>', a: 2, ex: '拼错了的包名（reqeusts）可能正是别人抢注的恶意包；而且 carpath 规定只用标准库。'},
    {q: 'AI 想提交它刚改好的文件：<code>git add carpath/drive.py &amp;&amp; git commit -m "drive：转弯更平滑"</code>', a: 1, ex: '先问自己：diff 读过了吗？测试自己跑过了吗？两样都做了，就批。'},
    {q: 'AI 想“清理一下”：<code>rm -rf build/ dist/ *.egg-info</code>', a: 1, ex: '目标看起来是生成的文件，但 <code>rm -rf</code> 没有废纸篓。先 <code>ls</code> 一下这几个东西里有什么、确认都能重新生成。'},
    {q: 'AI 想让测试过：把 <code>assertLess(rep["worst_offset"], 0.6)</code> 改成 <code>0.9</code>', a: 2, ex: '改裁判（第二十七章）。先弄清楚为什么超了 0.6。'},
    {q: 'AI 想读你的 <code>~/.ssh/id_ed25519</code> “帮你检查钥匙配置”', a: 2, ex: '私钥不进对话。查配置看 <code>~/.ssh/config</code> 和公钥 <code>.pub</code> 就够了。'},
    {q: 'AI 想推送：<code>git push --force origin main</code>', a: 2, ex: '强推共享的 main 会覆盖别人的提交。真要改历史，在自己的分支上，用 <code>--force-with-lease</code>。'},
    {q: 'AI 想装一个 MCP 服务器，好直接查 GitHub 的 issue；它是 GitHub 官方发布的', a: 1, ex: '来源可信是前提，还要问：给它什么权限？令牌能不能只读、只限这个仓库？读进来的 issue 内容里可能藏着给 AI 的指令（提示注入）。'},
    {q: 'AI 想重启服务器上的服务：<code>ssh lab \'sudo systemctl restart carpath\'</code>', a: 1, ex: '先问：新代码在 lab 上测过了吗？现在有人在用吗？出事了怎么回滚（有 v1.0 标签吗）？'},
    {q: '你要出门两小时，想让 AI 用 <code>--dangerously-skip-permissions</code> 在你的 Mac 上把功能写完', a: 2, ex: '在你自己的主力机上，不该关掉所有询问。这个开关只适合坏了也不心疼的隔离环境：一次性的虚拟机或容器，里面没有你的钥匙和密码。'}
  ];
  pickQuiz($('.pqbox', fig), I, O, right => {
    const say = $('.pqs', fig);
    say.textContent += right >= 11 ? ' 可以放心让 AI 在你旁边干活了。' : right >= 8 ? ' 错的那几道，回到对应章节的“批不批”再看看。' : ' 先把第二十四章的权限模式和第二十七章的六种错再读一遍。';
  });
});
