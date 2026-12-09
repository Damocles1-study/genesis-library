/* ---------- 第二十一章：容器 ---------- */
dev('#dockerFig', fig => {
  const {w, mac, lab} = p3World({key: true, labProj: true, hardened: true});
  const DF = "printf 'FROM python:3.12-slim\\nWORKDIR /app\\nCOPY . .\\nEXPOSE 8000\\nCMD [\"python3\", \"-m\", \"carpath\", \"serve\", \"grid.txt\", \"--host\", \"0.0.0.0\", \"--port\", \"8000\"]\\n' > Dockerfile";
  const up = () => lab.docker ? lab.docker.ps.filter(c => c.up) : [];
  term($('.tbox', fig), {world: w, shell: mac,
    ex: [['ssh lab', 'ssh lab'], ['sudo apt install -y docker.io', 'sudo apt install -y docker.io'], ['lab-pass', 'lab-pass'], ['docker ps', 'docker ps'], ['usermod -aG docker', 'sudo usermod -aG docker $USER'], ['exit', 'exit'], ['cd carpath', 'cd carpath'], ['写 Dockerfile', DF], ['cat Dockerfile', 'cat Dockerfile'], ['docker build -t carpath .', 'docker build -t carpath .'], ['docker images', 'docker images'], ['docker run -d --name web -p 8080:8000 carpath', 'docker run -d --name web -p 8080:8000 carpath'], ['sudo ufw status', 'sudo ufw status'], ['curl 192.168.64.5:8080/health', 'curl http://192.168.64.5:8080/health'], ['docker rm -f web', 'docker rm -f web'], ['-p 127.0.0.1:8080:8000', 'docker run -d --name web -p 127.0.0.1:8080:8000 carpath'], ['curl 127.0.0.1:8080/health', 'curl http://127.0.0.1:8080/health'], ['docker logs web', 'docker logs web']],
    tasks: [
      {t: '<code>ssh lab</code>，<code>sudo apt install -y docker.io</code>；不加 sudo 试 <code>docker ps</code>：permission denied', ok: (s, l, o) => /docker ps/.test(l) && /permission denied/.test(o)},
      {t: '<code>sudo usermod -aG docker $USER</code>，<code>exit</code> 再 <code>ssh lab</code>，这回 <code>docker ps</code> 能用了', ok: (s, l, o) => s.h.key === 'lab' && /docker ps/.test(l) && /CONTAINER ID/.test(o)},
      {t: '<code>cd carpath</code>，写好 Dockerfile，<code>docker build -t carpath .</code>', ok: () => !!(lab.docker && lab.docker.images['carpath:latest'])},
      {t: '<code>docker run -d --name web -p 8080:8000 carpath</code>', ok: () => up().some(c => c.name === 'web')},
      {t: '<code>exit</code> 回到 Mac，<code>curl http://192.168.64.5:8080/health</code>：ufw 没放行 8080，却能访问', ok: (s, l, o) => s.h.style === 'mac' && /8080/.test(l) && /^ok/m.test(o)},
      {t: '回到 lab，删掉它，改用 <code>-p 127.0.0.1:8080:8000</code> 重跑：lab 自己能访问，Mac 访问不到了', ok: (s, l, o) => s.h.style === 'mac' && /192\.168\.64\.5:8080/.test(l) && /Failed to connect|timed out|refused/.test(o) && up().some(c => c.pub && c.pub.addr === '127.0.0.1')}
    ]});
  miniBrowser($('.tmbr', fig), () => mac, 'http://192.168.64.5:8080/');
});
