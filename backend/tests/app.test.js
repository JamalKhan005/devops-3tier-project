const request = require('supertest');
const bcrypt = require('bcryptjs');
const { createApp } = require('../src/app');

const hash = bcrypt.hashSync('secret123', 4);
// Fake pool: answers queries based on the SQL text.
const pool = {
  query: jest.fn(async (sql, params) => {
    if (sql.startsWith('SELECT 1')) return [[{ 1: 1 }]];
    if (sql.startsWith('UPDATE items') || sql.startsWith('DELETE FROM items')) {
      return [{ affectedRows: params[params.length - 1] === 999 ? 0 : 1 }];
    }
    if (sql.includes('FROM users')) {
      return [params[0] === 'admin' ? [{ id: 1, username: 'admin', password_hash: hash }] : []];
    }
    if (sql.includes('FROM items')) return [[{ id: 1, name: '911', brand: 'Porsche', year: 2022, price: 100, status: 'available' }]];
    if (sql.startsWith('INSERT INTO items')) return [{ insertId: 7 }];
    if (sql.startsWith('INSERT INTO users')) {
      if (params[0] === 'taken') { const e = new Error('dup'); e.code = 'ER_DUP_ENTRY'; throw e; }
      return [{ insertId: 9 }];
    }
    return [[]];
  }),
};
const app = createApp(pool, { jwtSecret: 'test' });

async function token() {
  const res = await request(app).post('/api/login').send({ username: 'admin', password: 'secret123' });
  return res.body.token;
}

test('GET /health returns ok', async () => {
  const res = await request(app).get('/health');
  expect(res.status).toBe(200);
  expect(res.body.status).toBe('ok');
});

test('login succeeds with valid credentials and returns a token', async () => {
  const res = await request(app).post('/api/login').send({ username: 'admin', password: 'secret123' });
  expect(res.status).toBe(200);
  expect(res.body.token).toBeDefined();
});

test('login fails with wrong password', async () => {
  const res = await request(app).post('/api/login').send({ username: 'admin', password: 'nope' });
  expect(res.status).toBe(401);
});

test('login requires username and password', async () => {
  const res = await request(app).post('/api/login').send({});
  expect(res.status).toBe(400);
});

test('items require a token', async () => {
  expect((await request(app).get('/api/items')).status).toBe(401);
});

test('list items with a valid token', async () => {
  const res = await request(app).get('/api/items').set('Authorization', `Bearer ${await token()}`);
  expect(res.status).toBe(200);
  expect(res.body).toHaveLength(1);
});

test('create item validates input', async () => {
  const t = await token();
  const bad = await request(app).post('/api/items').set('Authorization', `Bearer ${t}`).send({ name: 'X' });
  expect(bad.status).toBe(400);
  const badYear = await request(app).post('/api/items').set('Authorization', `Bearer ${t}`)
    .send({ name: 'X', brand: 'Y', year: 1200, price: 5 });
  expect(badYear.status).toBe(400);
});

test('create item succeeds', async () => {
  const res = await request(app).post('/api/items').set('Authorization', `Bearer ${await token()}`)
    .send({ name: 'Supra', brand: 'Toyota', year: 2021, price: 55000, status: 'available' });
  expect(res.status).toBe(201);
  expect(res.body.id).toBe(7);
});

test('/metrics exposes prometheus counters', async () => {
  await request(app).get('/health');
  const res = await request(app).get('/metrics');
  expect(res.text).toContain('http_requests_total');
  expect(res.text).toContain('http_request_duration_seconds');
});

test('register creates a user and returns a token', async () => {
  const res = await request(app).post('/api/register').send({ username: 'newuser', password: 'longenough1' });
  expect(res.status).toBe(201);
  expect(res.body.token).toBeDefined();
});

test('register rejects short passwords and bad usernames', async () => {
  expect((await request(app).post('/api/register').send({ username: 'newuser', password: 'short' })).status).toBe(400);
  expect((await request(app).post('/api/register').send({ username: 'a b', password: 'longenough1' })).status).toBe(400);
});

test('register returns 409 for a duplicate username', async () => {
  const res = await request(app).post('/api/register').send({ username: 'taken', password: 'longenough1' });
  expect(res.status).toBe(409);
});

const body = { name: 'M3', brand: 'BMW', year: 2022, price: 70000, status: 'sold' };

test('update a car', async () => {
  const res = await request(app).put('/api/items/3').set('Authorization', `Bearer ${await token()}`).send(body);
  expect(res.status).toBe(200);
  expect(res.body.status).toBe('sold');
});

test('update validates input and returns 404 for unknown id', async () => {
  const t = await token();
  expect((await request(app).put('/api/items/3').set('Authorization', `Bearer ${t}`).send({ name: 'x' })).status).toBe(400);
  expect((await request(app).put('/api/items/abc').set('Authorization', `Bearer ${t}`).send(body)).status).toBe(400);
  expect((await request(app).put('/api/items/999').set('Authorization', `Bearer ${t}`).send(body)).status).toBe(404);
});

test('delete a car, 404 when missing, 401 without token', async () => {
  const t = await token();
  expect((await request(app).delete('/api/items/3').set('Authorization', `Bearer ${t}`)).status).toBe(204);
  expect((await request(app).delete('/api/items/999').set('Authorization', `Bearer ${t}`)).status).toBe(404);
  expect((await request(app).delete('/api/items/3')).status).toBe(401);
});
