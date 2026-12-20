// Entry point: connects to MySQL (with retries), seeds the demo user, starts the API.
const mysql = require('mysql2/promise');
const bcrypt = require('bcryptjs');
const { createApp } = require('./app');

const pool = mysql.createPool({
  host: process.env.DB_HOST || 'db',
  port: Number(process.env.DB_PORT || 3306),
  user: process.env.DB_USER,
  password: process.env.DB_PASSWORD,
  database: process.env.DB_NAME,
  waitForConnections: true,
  connectionLimit: 10,
});

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function init() {
  for (let i = 1; i <= 30; i++) {
    try {
      await pool.query('SELECT 1');
      break;
    } catch (e) {
      console.log(`Waiting for database (${i}/30)...`);
      await sleep(2000);
    }
  }
  // Tables are created here as well so the k8s/compose DB container needs no init mount.
  await pool.query(`CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY, username VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(100) NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)`);
  await pool.query(`CREATE TABLE IF NOT EXISTS items (
    id INT AUTO_INCREMENT PRIMARY KEY, name VARCHAR(100) NOT NULL, brand VARCHAR(60) NOT NULL,
    year INT NOT NULL, price DECIMAL(12,2) NOT NULL, status VARCHAR(20) DEFAULT 'available',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)`);
  // Seed the demo user; password comes from the environment, never from committed files.
  const user = process.env.DEMO_USER || 'admin';
  const pass = process.env.DEMO_PASSWORD;
  if (pass) {
    const hash = await bcrypt.hash(pass, 10);
    await pool.query(
      'INSERT INTO users (username, password_hash) VALUES (?, ?) ON DUPLICATE KEY UPDATE password_hash = VALUES(password_hash)',
      [user, hash]
    );
  }
  const [[{ c }]] = await pool.query('SELECT COUNT(*) AS c FROM items');
  if (c === 0) {
    await pool.query(
      `INSERT INTO items (name, brand, year, price, status) VALUES
       ('911 Carrera', 'Porsche', 2022, 114400, 'available'),
       ('Model S Plaid', 'Tesla', 2023, 89990, 'reserved'),
       ('M4 Competition', 'BMW', 2021, 78500, 'available'),
       ('Civic Type R', 'Honda', 2020, 43000, 'sold')`
    );
  }
}

init()
  .then(() => {
    const port = Number(process.env.PORT || 3000);
    createApp(pool).listen(port, () => console.log(`CarVault API listening on ${port}`));
  })
  .catch((e) => {
    console.error('Startup failed', e);
    process.exit(1);
  });
