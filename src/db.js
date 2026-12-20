// PostgreSQL access. Connection settings come from the environment
// (PGHOST, PGPORT, PGDATABASE, PGUSER, PGPASSWORD), which Kubernetes
// fills in from the ConfigMap and the Secret.
const { Pool } = require('pg');

const pool = new Pool({ max: 5, connectionTimeoutMillis: 5000 });

// When the database pod restarts, idle connections in the pool are closed by the
// server. Without this handler node-postgres throws and the whole web pod crashes.
pool.on('error', (err) => {
  console.error(`Idle database connection closed: ${err.message}`);
});

const SCHEMA = `
  CREATE TABLE IF NOT EXISTS notices (
    id          SERIAL PRIMARY KEY,
    title       VARCHAR(120) NOT NULL,
    body        TEXT         NOT NULL,
    category    VARCHAR(30)  NOT NULL DEFAULT 'General',
    served_by   VARCHAR(80)  NOT NULL,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
  );`;

// The database pod can start after the web pods, so keep retrying.
async function init(retries = 30) {
  for (let attempt = 1; attempt <= retries; attempt++) {
    try {
      await pool.query(SCHEMA);
      console.log('Database ready');
      return;
    } catch (err) {
      console.log(`Database not ready (attempt ${attempt}/${retries}): ${err.message}`);
      await new Promise((r) => setTimeout(r, 2000));
    }
  }
  throw new Error('Could not connect to the database');
}

async function listNotices() {
  const { rows } = await pool.query(
    'SELECT id, title, body, category, served_by, created_at FROM notices ORDER BY id DESC');
  return rows;
}

async function addNotice({ title, body, category }, servedBy) {
  const { rows } = await pool.query(
    `INSERT INTO notices (title, body, category, served_by)
     VALUES ($1, $2, $3, $4) RETURNING *`,
    [title, body, category, servedBy]);
  return rows[0];
}

async function deleteNotice(id) {
  const { rowCount } = await pool.query('DELETE FROM notices WHERE id = $1', [id]);
  return rowCount > 0;
}

async function ping() {
  const { rows } = await pool.query('SELECT COUNT(*)::int AS count FROM notices');
  return rows[0].count;
}

module.exports = { pool, init, listNotices, addNotice, deleteNotice, ping };
