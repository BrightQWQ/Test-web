const { chromium } = require('playwright');

(async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });

  // 登录
  await page.goto('http://localhost:5173/login');
  await page.fill('input[type="email"]', 'admin@example.com');
  await page.fill('input[type="password"]', 'admin123');
  await page.click('button[type="submit"]');
  await page.waitForURL('**/admin/**', { timeout: 10000 });
  await page.waitForTimeout(1500);

  // 点击测试者管理
  await page.click('text=测试者管理');
  await page.waitForTimeout(1500);

  // 截图 - 用户列表页
  await page.screenshot({ path: '/tmp/admin-users-list.png' });
  console.log('Users list saved to /tmp/admin-users-list.png');

  // 点击新增测试者
  await page.click('text=+ 新增测试者');
  await page.waitForTimeout(500);

  // 填写表单
  await page.fill('input[type="text"]', '新测试员');
  await page.fill('input[type="email"]', 'newtester@example.com');
  await page.fill('input[type="password"]', 'tester123');

  // 截图 - 新增表单
  await page.screenshot({ path: '/tmp/admin-users-form.png' });
  console.log('Users form saved to /tmp/admin-users-form.png');

  // 提交表单
  await page.click('button[type="submit"]');
  await page.waitForTimeout(2000);

  // 截图 - 创建成功后的列表
  await page.screenshot({ path: '/tmp/admin-users-after-create.png' });
  console.log('Users after create saved to /tmp/admin-users-after-create.png');

  await browser.close();
})();
