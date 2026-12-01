// Renders the home page (subject list) or a subject page (lab list) from subjects.json.
(async () => {
  const root = document.body.dataset.root || ".";
  const code = document.body.dataset.subject;
  const el = document.getElementById("content");
  const esc = s => String(s).replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  let data;
  try { data = await (await fetch(`${root}/assets/subjects.json`)).json(); }
  catch { el.innerHTML = "<p>Could not load the subject list. Refresh to try again.</p>"; return; }

  if (!code) {
    el.innerHTML = `<div class="grid">${data.subjects.map(s => `
      <a class="card" href="${root}/${esc(s.code.toLowerCase())}/">
        <span class="id">${esc(s.code)}</span>
        <span class="title">${esc(s.name)}<span class="meta">${esc(s.semester || "")} · ${s.labs.length} labs</span></span>
      </a>`).join("")}</div>`;
    return;
  }

  const s = data.subjects.find(x => x.code === code);
  if (!s) { el.innerHTML = "<p>Subject not found.</p>"; return; }
  document.title = `${s.code} · Visual Labs`;
  document.getElementById("h1").textContent = s.code;
  document.getElementById("sub").textContent = `${s.name} · ${s.labs.length} labs`;
  const byId = Object.fromEntries(s.labs.map(l => [l.id, l]));
  const groups = s.groups?.length ? s.groups : [{ title: "Labs", labs: s.labs.map(l => l.id) }];
  const card = l => `<a class="card" href="${encodeURI(l.file)}"><span class="id">${esc(l.id)}</span><span class="title">${esc(l.title)}</span></a>`;
  el.innerHTML = groups.map(g => `<h2>${esc(g.title)}</h2><div class="grid">${g.labs.map(id => byId[id]).filter(Boolean).map(card).join("")}</div>`).join("");
})();
