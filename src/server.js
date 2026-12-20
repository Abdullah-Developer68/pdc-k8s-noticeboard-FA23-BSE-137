// Campus Notice Board: a small web app that stores notices in PostgreSQL.
// Every response says which pod served it, so the load balancing done by
// the Kubernetes Service can be seen in the browser.
const express = require('express');
const os = require('os');
const path = require('path');
const db = require('./db');

const app = express();
const PORT = process.env.PORT || 3000;
const POD = process.env.POD_NAME || os.hostname();
const CATEGORIES = ['General', 'Exam', 'Event', 'Holiday', 'Sports'];

app.use(express.json());
app.use(express.static(path.join(__dirname, '..', 'public')));

app.get('/api/info', (req, res) => {
  res.json({
    pod: POD,
    node: process.env.NODE_NAME || 'unknown',
    podIp: process.env.POD_IP || 'unknown',
    memoryMiB: Math.round(process.memoryUsage().rss / 1048576),
    heldMiB: held.length,
  });
});

app.get('/api/notices', async (req, res, next) => {
  try {
    res.json({ servedBy: POD, notices: await db.listNotices() });
  } catch (err) { next(err); }
});

app.post('/api/notices', async (req, res, next) => {
  const title = String(req.body.title || '').trim();
  const body = String(req.body.body || '').trim();
  const category = CATEGORIES.includes(req.body.category) ? req.body.category : 'General';
  if (!title || title.length > 120 || !body) {
    return res.status(400).json({ error: 'Title (max 120 characters) and body are required' });
  }
  try {
    res.status(201).json(await db.addNotice({ title, body, category }, POD));
  } catch (err) { next(err); }
});

app.delete('/api/notices/:id', async (req, res, next) => {
  const id = Number.parseInt(req.params.id, 10);
  if (!Number.isInteger(id)) return res.status(400).json({ error: 'Invalid id' });
  try {
    const removed = await db.deleteNotice(id);
    res.status(removed ? 204 : 404).end();
  } catch (err) { next(err); }
});

// Memory load generator for the HPA demo: the pod that receives the request
// holds `mb` MiB of memory for `seconds` seconds and then releases it.
const held = [];
app.post('/api/load', (req, res) => {
  const mb = Math.min(Number.parseInt(req.query.mb, 10) || 50, 200);
  const seconds = Math.min(Number.parseInt(req.query.seconds, 10) || 180, 900);
  for (let i = 0; i < mb; i++) held.push(Buffer.alloc(1048576, 1));
  setTimeout(() => {
    held.splice(0, mb);
    if (global.gc) global.gc();   // return the memory now (node --expose-gc)
  }, seconds * 1000);
  res.json({ pod: POD, allocatedMiB: mb, releaseAfterSeconds: seconds,
             rssMiB: Math.round(process.memoryUsage().rss / 1048576) });
});

app.get('/health', async (req, res) => {
  try {
    const notices = await db.ping();
    res.json({ status: 'ok', pod: POD, database: 'connected', notices });
  } catch (err) {
    res.status(503).json({ status: 'error', pod: POD, database: err.message });
  }
});

app.use((err, req, res, _next) => {
  console.error(err);
  res.status(500).json({ error: 'Internal server error' });
});

db.init()
  .then(() => app.listen(PORT, () => console.log(`Notice board on port ${PORT} (pod ${POD})`)))
  .catch((err) => { console.error(err.message); process.exit(1); });
