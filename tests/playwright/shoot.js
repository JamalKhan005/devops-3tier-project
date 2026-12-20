// Takes dashboard screenshots for the report. Credentials come from env vars (never printed).
const { chromium } = require('@playwright/test');
const E = process.env, OUT = '/shots/';
const ALERT = E.PHASE === 'alert';
const [APP, CI, MON] = [E.APP_IP, E.CI_IP, E.MON_IP];
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1600, height: 900 } });
  const p = await ctx.newPage();
  const shot = async (n) => { await p.waitForTimeout(2500); await p.screenshot({ path: OUT + n + '.png' }); console.log('saved', n); };

  if (E.PHASE === 'main') {
  // App login + inventory (EC2)
  await p.goto(`http://${APP}/`); await shot('app-login');
  await p.fill('#username', 'admin'); await p.fill('#password', E.APP_PW); await p.click('#login-btn');
  await p.waitForSelector('#item-list .item'); await shot('app-inventory');

  // Jenkins
  await p.goto(`http://${CI}:8080/login`);
  await p.fill('#j_username', 'admin'); await p.fill('#j_password', E.JENKINS_PW); await p.click('button[name=Submit]');
  await p.waitForLoadState('networkidle');
  await p.goto(`http://${CI}:8080/job/carvault/`); await shot('m5-jenkins-job');
  await p.goto(`http://${CI}:8080/job/carvault/1/console`); await shot('m5-jenkins-console');

  // SonarQube
  await p.goto(`http://${CI}:9000/sessions/new`);
  await p.fill('input[name=login]', 'admin'); await p.fill('input[name=password]', E.SONAR_PW); await p.click('button[type=submit]');
  await p.waitForTimeout(4000);
  await p.goto(`http://${CI}:9000/dashboard?id=carvault`); await p.waitForTimeout(3000); await shot('m8-sonarqube-dashboard');

  await p.goto(`http://${MON}:9090/targets`); await shot('m7-prometheus-targets');
  }
  if (ALERT) { await p.goto(`http://${MON}:9090/alerts`); await shot('m7-prometheus-alerts'); }

  // Grafana: log in through the API (session cookie), then open the dashboard
  const gctx = await b.newContext({ viewport: { width: 1600, height: 900 }, locale: 'en-US', timezoneId: 'UTC' });
  const lr = await gctx.request.post(`http://${MON}:3000/login`, { data: { user: 'admin', password: E.GRAFANA_PW } });
  console.log('grafana login status', lr.status());
  const g = await gctx.newPage();
  await g.goto(`http://${MON}:3000/d/carvault/carvault-overview?orgId=1&from=now-15m&to=now&kiosk`, { waitUntil: 'networkidle', timeout: 90000 });
  await g.waitForTimeout(8000);
  await g.screenshot({ path: OUT + (ALERT ? 'm7-grafana-alert' : 'm7-grafana-dashboard') + '.png' }); console.log('saved grafana');
  await b.close();
})().catch((e) => { console.error('FAILED', e.message); process.exit(1); });
