// Express app factory. The DB pool is injected so unit tests can mock it.
const express = require('express');
const cors = require('cors');
const bcrypt = require('bcryptjs');
const jwt = require('jsonwebtoken');
const client = require('prom-client');

function createApp(pool, config = {}) {
  const jwtSecret = config.jwtSecret || process.env.JWT_SECRET || 'dev-only-secret';
  const app = express();
  app.use(cors());
  app.use(express.json());

  // ---------- Prometheus metrics ----------
  const register = new client.Registry();
  client.collectDefaultMetrics({ register });
  const requestCount = new client.Counter({
    name: 'http_requests_total',
    help: 'Total HTTP requests',
    labelNames: ['method', 'route', 'status'],
    registers: [register],
  });
  const duration = new client.Histogram({
    name: 'http_request_duration_seconds',
    help: 'HTTP request latency in seconds',
    labelNames: ['method', 'route', 'status'],
    buckets: [0.005, 0.01, 0.05, 0.1, 0.25, 0.5, 1, 2],
    registers: [register],
  });
  app.use((req, res, next) => {
    const end = duration.startTimer();
    res.on('finish', () => {
      const route = req.route ? req.baseUrl + req.route.path : 'unmatched';
      const labels = { method: req.method, route, status: res.statusCode };
      requestCount.inc(labels);
      end(labels);
    });
    next();
  });

  // ---------- auth middleware ----------
  function auth(req, res, next) {
    const header = req.headers.authorization || '';
    const token = header.startsWith('Bearer ') ? header.slice(7) : null;
    if (!token) return res.status(401).json({ error: 'Missing token' });
    try {
      req.user = jwt.verify(token, jwtSecret);
      next();
    } catch (e) {
      res.status(401).json({ error: 'Invalid token' });
    }
  }

  // ---------- routes ----------
  app.get('/health', async (req, res) => {
    try {
      await pool.query('SELECT 1');
      res.json({ status: 'ok' });
    } catch (e) {
      res.status(503).json({ status: 'db_down' });
    }
  });

  app.get('/metrics', async (req, res) => {
    res.set('Content-Type', register.contentType);
    res.end(await register.metrics());
  });

  app.post('/api/login', async (req, res) => {
    const { username, password } = req.body || {};
    if (!username || !password) return res.status(400).json({ error: 'Username and password required' });
    try {
      const [rows] = await pool.query('SELECT id, username, password_hash FROM users WHERE username = ?', [username]);
      if (!rows.length || !(await bcrypt.compare(password, rows[0].password_hash))) {
        return res.status(401).json({ error: 'Invalid credentials' });
      }
      const token = jwt.sign({ id: rows[0].id, username: rows[0].username }, jwtSecret, { expiresIn: '8h' });
      res.json({ token, username: rows[0].username });
    } catch (e) {
      res.status(500).json({ error: 'Server error' });
    }
  });

  // Self-service sign-up. Validates input, stores a bcrypt hash, returns a token so the user is logged in straight away.
  app.post('/api/register', async (req, res) => {
    const { username, password } = req.body || {};
    if (!username || !password) return res.status(400).json({ error: 'Username and password required' });
    if (!/^[A-Za-z0-9_.-]{3,30}$/.test(username)) {
      return res.status(400).json({ error: 'Username must be 3-30 letters, numbers, . _ -' });
    }
    if (String(password).length < 8 || String(password).length > 72) {
      return res.status(400).json({ error: 'Password must be 8-72 characters' });
    }
    try {
      const hash = await bcrypt.hash(String(password), 10);
      const [result] = await pool.query('INSERT INTO users (username, password_hash) VALUES (?, ?)', [username, hash]);
      const token = jwt.sign({ id: result.insertId, username }, jwtSecret, { expiresIn: '8h' });
      res.status(201).json({ token, username });
    } catch (e) {
      if (e && e.code === 'ER_DUP_ENTRY') return res.status(409).json({ error: 'Username already taken' });
      res.status(500).json({ error: 'Server error' });
    }
  });

  app.get('/api/items', auth, async (req, res) => {
    try {
      const [rows] = await pool.query('SELECT id, name, brand, year, price, status, created_at FROM items ORDER BY id DESC');
      res.json(rows);
    } catch (e) {
      res.status(500).json({ error: 'Server error' });
    }
  });

  app.post('/api/items', auth, async (req, res) => {
    const { name, brand, year, price, status } = req.body || {};
    if (!name || !brand) return res.status(400).json({ error: 'Name and brand required' });
    const y = Number(year);
    const p = Number(price);
    if (!Number.isInteger(y) || y < 1886 || y > 2100) return res.status(400).json({ error: 'Invalid year' });
    if (!Number.isFinite(p) || p < 0) return res.status(400).json({ error: 'Invalid price' });
    const st = ['available', 'reserved', 'sold'].includes(status) ? status : 'available';
    try {
      const [result] = await pool.query(
        'INSERT INTO items (name, brand, year, price, status) VALUES (?, ?, ?, ?, ?)',
        [String(name).slice(0, 100), String(brand).slice(0, 60), y, p, st]
      );
      res.status(201).json({ id: result.insertId, name, brand, year: y, price: p, status: st });
    } catch (e) {
      res.status(500).json({ error: 'Server error' });
    }
  });

  return app;
}

module.exports = { createApp };
