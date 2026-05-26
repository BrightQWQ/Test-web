const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });

  // 登录
  await page.goto('http://localhost:5174/login');
  await page.fill('input[type="email"]', 'admin@example.com');
  await page.fill('input[type="password"]', 'admin123');
  await page.click('button[type="submit"]');
  await page.waitForURL('**/admin/**', { timeout: 10000 });
  await page.waitForTimeout(1500);

  // 截图 - 默认蓝色主题
  await page.screenshot({ path: '/tmp/admin-theme-blue.png' });
  console.log('Blue theme saved to /tmp/admin-theme-blue.png');

  // 点击绿色主题
  const greenBtn = await page.locator('button[title="翠绿"]').first();
  await greenBtn.click();
  await page.waitForTimeout(800);
  await page.screenshot({ path: '/tmp/admin-theme-green.png' });
  console.log('Green theme saved to /tmp/admin-theme-green.png');

  // 点击紫色主题
  const purpleBtn = await page.locator('button[title="紫罗兰"]').first();
  await purpleBtn.click();
  await page.waitForTimeout(800);
  await page.screenshot({ path: '/tmp/admin-theme-purple.png' });
  console.log('Purple theme saved to /tmp/admin-theme-purple.png');

  // 点击橙色主题
  const orangeBtn = await page.locator('button[title="暖橙"]').first();
  await orangeBtn.click();
  await page.waitForTimeout(800);
  await page.screenshot({ path: '/tmp/admin-theme-orange.png' });
  console.log('Orange theme saved to /tmp/admin-theme-orange.png');

  await browser.close();
})();
