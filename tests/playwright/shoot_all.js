// Takes browser screenshots of every tool for the report. Credentials arrive as env vars (never printed).
// GROUPS=jenkins,sonar,prom,grafana,app,github,hub  (comma list)
const { chromium } = require('@playwright/test');
const E = process.env, OUT = '/shots/';
const G = (E.GROUPS || '').split(',');
const [APP, CI, MON] = [E.APP_IP, E.CI_IP, E.MON_IP];
const J = `http://${CI}:8080`;
(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 1600, height: 900 }, locale: 'en-US', timezoneId: 'UTC' });
  const p = await ctx.newPage();
  const shot = async (n, full = false) => { await p.waitForTimeout(2500); await p.screenshot({ path: OUT + n + '.png', fullPage: full }); console.log('saved', n); };
  const bottom = async () => { await p.evaluate(() => window.scrollTo(0, document.body.scrollHeight)); await p.waitForTimeout(800); };
  const step = async (name, fn) => { try { await fn(); } catch (e) { console.log('SKIP', name, e.message.split('\n')[0]); } };

  if (G.includes('app')) await step('app', async () => {
    await p.goto(`http://${APP}/`); await shot('app-login');
    await p.click('text=Create account'); await shot('app-signup');
    await p.click('text=Sign in').catch(() => {});
    await p.fill('#username', 'admin'); await p.fill('#password', E.APP_PW); await p.click('#login-btn');
    await p.waitForSelector('#item-list .item'); await shot('app-inventory');
  });

  if (G.includes('jenkins')) {
    await p.goto(`${J}/login`);
    await p.fill('#j_username', 'admin'); await p.fill('#j_password', E.JENKINS_PW); await p.click('button[name=Submit]');
    await p.waitForLoadState('networkidle');
    await step('j1', async () => { await p.goto(`${J}/job/carvault/`); await shot('m5-jenkins-multibranch'); });
    await step('j2', async () => { await p.goto(`${J}/job/carvault/job/main/`); await shot('m5-jenkins-main-run'); });
    await step('j3', async () => { await p.goto(`${J}/job/carvault/job/main/lastBuild/console`); await bottom(); await shot('m5-jenkins-main-console'); });
    await step('j4', async () => { await p.goto(`${J}/job/carvault/job/dev/2/`); await shot('m5-jenkins-webhook-cause'); });
    await step('j5', async () => { await p.goto(`${J}/job/carvault/job/PR-12/`); await shot('m5-jenkins-failing-run'); });
    await step('j6', async () => { await p.goto(`${J}/job/carvault/job/PR-12/lastBuild/console`); await bottom(); await shot('m5-jenkins-failing-console'); });
    await step('j7', async () => { await p.goto(`${J}/manage/credentials/`); await shot('m5-jenkins-credentials'); });
  }

  if (G.includes('sonar')) await step('sonar', async () => {
    await p.goto(`http://${CI}:9000/sessions/new`);
    await p.fill('input[name=login]', 'admin'); await p.fill('input[name=password]', E.SONAR_PW); await p.click('button[type=submit]');
    await p.waitForTimeout(4000);
    await p.goto(`http://${CI}:9000/dashboard?id=carvault`); await p.waitForTimeout(3000); await shot('m8-sonarqube-dashboard');
    await p.goto(`http://${CI}:9000/projects`); await p.waitForTimeout(2000); await shot('m8-sonarqube-projects');
  });

  if (G.includes('prom')) {
    await step('prom1', async () => { await p.goto(`http://${MON}:9090/targets`); await shot('m7-prometheus-targets'); });
    await step('prom2', async () => { await p.goto(`http://${MON}:9090/alerts`); await shot('m7-prometheus-alerts-ok'); });
  }

  if (G.includes('grafana')) await step('grafana', async () => {
    const gctx = await b.newContext({ viewport: { width: 1600, height: 900 }, locale: 'en-US', timezoneId: 'UTC' });
    await gctx.request.post(`http://${MON}:3000/login`, { data: { user: 'admin', password: E.GRAFANA_PW } });
    const g = await gctx.newPage();
    await g.goto(`http://${MON}:3000/d/carvault/carvault-overview?orgId=1&from=now-30m&to=now&kiosk`, { waitUntil: 'networkidle', timeout: 90000 });
    await g.waitForTimeout(8000);
    await g.screenshot({ path: OUT + 'm7-grafana-dashboard.png' }); console.log('saved grafana');
    await g.goto(`http://${MON}:3000/connections/datasources`, { waitUntil: 'networkidle' }); await g.waitForTimeout(2000);
    await g.screenshot({ path: OUT + 'm7-grafana-datasource.png' }); console.log('saved grafana ds');
  });

  if (G.includes('github')) {
    const R = 'https://github.com/JamalKhan005/devops-3tier-project';
    const pages = [['m1-github-repo', R], ['m1-github-branches', R + '/branches'],
      ['m1-github-prs', R + '/pulls?q=is%3Apr'], ['m5-github-actions', R + '/actions'],
      ['m5-github-actions-failing-run', E.FAIL_RUN_URL || R + '/actions'], ['m1-github-commits', R + '/commits/main']];
    for (const [n, u] of pages) await step(n, async () => { await p.goto(u, { waitUntil: 'domcontentloaded' }); await shot(n); });
  }

  if (G.includes('hub')) {
    for (const r of ['carvault-backend', 'carvault-frontend'])
      await step(r, async () => { await p.goto(`https://hub.docker.com/r/jk0005/${r}/tags`, { waitUntil: 'domcontentloaded' }); await p.waitForTimeout(6000); await shot('m2-dockerhub-' + r.split('-')[1]); });
  }
  await b.close();
})().catch((e) => { console.error('FAILED', e.message); process.exit(1); });
