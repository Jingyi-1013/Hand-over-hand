// Added to the test page: every 2 seconds, ask the server for the agent's latest
// choice; when it changes, apply it to the page and show the agent's reason.
(function () {
  const box = document.createElement('div');
  box.style.cssText = 'max-width:1240px;margin:0 auto 12px;padding:12px 16px;border:1px solid #c9b98f;' +
    'border-radius:6px;background:#f6f0e1;color:#2a2418;font:15px/1.6 system-ui,sans-serif';
  box.textContent = 'Waiting for the agent to choose rules…';
  document.body.insertBefore(box, document.body.firstChild);

  let last = '';
  async function check() {
    try {
      const c = await (await fetch('/choice')).json();
      if (!c.at || c.at === last) return;
      last = c.at;
      if (c.left) window.__side('A', c.left.person, c.left.task);
      if (c.right) window.__side('B', c.right.person, c.right.task);
      const s = { pace: 'heart', per: 4, width: 'real', length: 'real', wobble: 'none', tone: 'real', order: 'nn' };
      for (const [k, v] of Object.entries(c.settings || {})) {
        if (k === 'perBeat') s.per = Number(v); else s[k] = v;
      }
      window.__set(s);
      box.innerHTML = '<b>Agent (AI) chose:</b> ' +
        Object.entries(c.settings || {}).map(([k, v]) => k + ' = ' + v).join(', ') +
        '<br><b>Reason:</b> ' + String(c.reason).replace(/</g, '&lt;');
    } catch (e) { /* server not reachable yet */ }
  }
  setInterval(check, 2000);
  check();
})();
