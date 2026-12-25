import { chromium } from 'playwright';
import { readFileSync } from 'node:fs';
const password = /ADMIN_PASSWORD=(.*)/.exec(readFileSync('.env', 'utf8'))[1];
const browser = await chromium.launch();
const context = await browser.newContext({ viewport: { width: 1440, height: 1130 }, deviceScaleFactor: 1.5 });
await context.request.post('http://localhost:3000/login', { data: { user: 'admin', password } });
const page = await context.newPage();
for (const uid of ['sensors', 'machines']) {
  await page.goto(`http://localhost:3000/d/${uid}?kiosk&theme=dark&from=now-10m`, { waitUntil: 'domcontentloaded' });
  await page.waitForTimeout(12000);
  await page.screenshot({ path: `${uid}.png` });
}
await browser.close();
