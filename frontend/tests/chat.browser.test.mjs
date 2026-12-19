import assert from 'node:assert/strict';
import test from 'node:test';
import { browser, until } from './browser.mjs';

test('storefront chat persists a tab session, handles expiry and links to the catalog', async t => {
  process.env.VITE_AI_CHAT_ENABLED = 'true';
  process.env.VITE_API_BASE_URL = 'http://localhost:8080/api/v1';
  const page = await browser();
  t.after(page.close);
  const { cdp, evaluate } = page;
  const bodies = [];
  const requests = [];
  await cdp.send('Fetch.enable', { patterns: [
    { urlPattern: '*/ai/chat' }, { urlPattern: '*://localhost:8080/*' },
    { urlPattern: '*://fonts.googleapis.com/*' }, { urlPattern: '*://fonts.gstatic.com/*' },
  ] });
  const reply = (id, status, data) => cdp.send('Fetch.fulfillRequest', {
    requestId: id, responseCode: status,
    responseHeaders: [{ name: 'Content-Type', value: 'application/json' },
      { name: 'Access-Control-Allow-Origin', value: 'http://127.0.0.1:5179' },
      { name: 'Access-Control-Allow-Headers', value: 'Content-Type' },
      { name: 'Access-Control-Allow-Methods', value: 'POST, OPTIONS, GET' },
      { name: 'Access-Control-Allow-Credentials', value: 'true' }],
    body: Buffer.from(JSON.stringify(data)).toString('base64'),
  });
  cdp.on('Fetch.requestPaused', ({ requestId, request }) => {
    if (request.method === 'OPTIONS') return reply(requestId, 200, {});
    if (new URL(request.url).pathname === '/api/v1/ai/chat') {
      bodies.push(JSON.parse(request.postData));
      requests.push(requestId);
    } else {
      reply(requestId, 200, request.url.includes('/products') ? { content: [], totalPages: 0 } : []);
    }
  });
  const clickOpen = async () => {
    await until(() => evaluate('!!document.querySelector(".store-chat-launcher")'), 'chat launcher');
    await evaluate('document.querySelector(".store-chat-launcher").click()');
  };
  const send = async (message, count) => {
    await evaluate(`(() => {
      const input = document.querySelector('.store-chat input');
      Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, 'value').set.call(input, ${JSON.stringify(message)});
      input.dispatchEvent(new Event('input', { bubbles: true }));
    })()`);
    await evaluate(`(() => { const form = document.querySelector('.store-chat form'); form.requestSubmit(); form.requestSubmit(); })()`);
    await until(() => requests.length >= count, 'chat request');
    assert.equal(requests.length, count);
  };
  await page.navigate('/');
  await clickOpen();
  await cdp.send('Emulation.setDeviceMetricsOverride', { width: 320, height: 568, deviceScaleFactor: 1, mobile: false });
  assert.equal(await evaluate('document.querySelector(".store-chat-panel").getBoundingClientRect().left >= 0'), true);
  await send('Tìm giày bóng chuyền', 1);
  assert.deepEqual(bodies[0], { message: 'Tìm giày bóng chuyền' });
  assert.match(await evaluate('document.querySelector(".store-chat-log").textContent'), /XOÀI đang trả lời/);
  const answer = { session_id: 'fixture-token', reply: '<img src=x> Giày bóng chuyền trong danh mục', products: [
    { id: 12, name: 'Sky Elite FF MT3', price: 1250000, url: 'https://example.invalid/product' },
  ], links: [
    { path: '/cart', label: 'Mở giỏ hàng' }, { path: '//example.invalid', label: 'Không hiển thị' },
  ] };
  await reply(requests[0], 200, answer);
  await until(() => evaluate('!!document.querySelector(".store-chat a")'), 'product link');
  assert.equal(await evaluate('document.querySelector(".store-chat a").getAttribute("href")'), '/product/12');
  assert.deepEqual(await evaluate('[...document.querySelectorAll(".store-chat a")].map(a => a.getAttribute("href"))'), ['/product/12', '/cart']);
  assert.equal(await evaluate('document.querySelectorAll(".store-chat img").length'), 0);
  await page.navigate('/');
  await clickOpen();
  assert.equal(await evaluate('document.querySelectorAll(".store-chat-turn").length'), 1);
  await send('Còn size nào?', 2);
  assert.equal(bodies[1].session_id, answer.session_id);
  await reply(requests[1], 410, {});
  await until(() => evaluate('!!document.querySelector(".store-chat-error")'), 'expired session');
  assert.equal(await evaluate('document.querySelector(".store-chat input").value'), 'Còn size nào?');
  await send('Còn size nào?', 3);
  assert.deepEqual(bodies[2], { message: 'Còn size nào?' });
  await reply(requests[2], 200, { ...answer, session_id: 'new-token' });
  await until(() => evaluate('!!document.querySelector(".store-chat a")'), 'new chat');
  assert.equal(requests.length, 3);
});
