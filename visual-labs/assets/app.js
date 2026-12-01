// Renders the home page (subject list) or a subject page (lab list) from subjects.json.
(async () => {
  const root = document.body.dataset.root || ".";
  const code = document.body.dataset.subject;
  const $ = id => document.getElementById(id);
  const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
  const pad = n => String(n).padStart(2, "0");
  const el = $("content");
  let data;
  try { data = await (await fetch(`${root}/assets/subjects.json`)).json(); }
  catch { el.innerHTML = `<p class="msg">Couldn't load the subject list. Refresh the page to try again.</p>`; return; }

  const row = (href, id, title, meta) => `<li><a class="row" href="${href}">
    <span class="id">${esc(id)}</span><span class="t">${esc(title)}${meta ? `<small>${esc(meta)}</small>` : ""}</span><span class="go" aria-hidden="true">→</span></a></li>`;
  const section = (i, title, count, rows) => `<section><h2><span class="n">${pad(i)}</span>${esc(title)}<span class="c">${count} ${count === 1 ? "lab" : "labs"}</span></h2><ol class="rows">${rows}</ol></section>`;

  if (!code) {
    const total = data.subjects.reduce((a, s) => a + s.labs.length, 0);
    $("count").innerHTML = `<b>${pad(total)}</b>Labs across ${data.subjects.length} ${data.subjects.length === 1 ? "subject" : "subjects"}`;
    const bySem = {};
    data.subjects.forEach(s => (bySem[s.semester || "Subjects"] ||= []).push(s));
    el.innerHTML = Object.entries(bySem).map(([sem, list], i) => section(i + 1, sem, list.reduce((a, s) => a + s.labs.length, 0),
      list.map(s => row(`${root}/${encodeURIComponent(s.code.toLowerCase())}/`, s.code, s.name, `${s.labs.length} interactive labs`)).join(""))).join("");
    return;
  }

  const s = data.subjects.find(x => x.code === code);
  if (!s) { el.innerHTML = `<p class="msg">Subject not found. <a href="${root}/">See all subjects</a>.</p>`; return; }
  document.title = `${s.code} · Visual Labs`;
  $("kicker").textContent = `${s.code}${s.semester ? " · " + s.semester : ""}`;
  $("h1").textContent = s.name;
  $("count").innerHTML = `<b>${pad(s.labs.length)}</b>Labs`;
  const byId = Object.fromEntries(s.labs.map(l => [l.id, l]));
  const groups = s.groups?.length ? s.groups : [{ title: "Labs", labs: s.labs.map(l => l.id) }];
  el.innerHTML = groups.map((g, i) => {
    const labs = g.labs.map(id => byId[id]).filter(Boolean);
    return section(i + 1, g.title, labs.length, labs.map(l => row(encodeURI(l.file), l.id, l.title)).join(""));
  }).join("");
})();
