const $ = (id) => document.getElementById(id);

function escapeHtml(text) {
  const div = document.createElement('div');
  div.textContent = text;
  return div.innerHTML;
}

async function load() {
  const res = await fetch('/api/notices');
  const data = await res.json();
  $('pod').textContent = `Served by pod: ${data.servedBy}`;
  $('count').textContent = `(${data.notices.length})`;
  $('list').innerHTML = data.notices.map((n) => `
    <li>
      <h3>${escapeHtml(n.title)} <span class="tag">${escapeHtml(n.category)}</span></h3>
      <p>${escapeHtml(n.body)}</p>
      <div class="meta">
        <span>#${n.id} · saved by ${escapeHtml(n.served_by)} · ${new Date(n.created_at).toLocaleString()}</span>
        <button class="del" data-id="${n.id}">Delete</button>
      </div>
    </li>`).join('') || '<li>No notices yet.</li>';
}

$('form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const res = await fetch('/api/notices', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title: $('title').value, body: $('body').value, category: $('category').value }),
  });
  const saved = await res.json();
  $('msg').textContent = res.ok ? `Saved as notice #${saved.id} by pod ${saved.served_by}` : saved.error;
  if (res.ok) { e.target.reset(); load(); }
});

$('list').addEventListener('click', async (e) => {
  if (!e.target.matches('.del')) return;
  await fetch(`/api/notices/${e.target.dataset.id}`, { method: 'DELETE' });
  load();
});

load();
