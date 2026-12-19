import assert from 'node:assert/strict';
import test from 'node:test';
import { postChat } from '../src/components/chat/postChat.js';

test('uses Spring API without credentials or extra headers', async t => {
  const fetch = t.mock.method(globalThis, 'fetch', async () => ({}));
  const signal = new AbortController().signal;
  await postChat('hello', null, signal);
  await postChat('next', 'session', signal, 'https://spring.invalid/api/v1/');
  const [first, second] = fetch.mock.calls.map(call => call.arguments);
  assert.equal(first[0], 'http://localhost:8080/api/v1/ai/chat');
  assert.deepEqual(JSON.parse(first[1].body), { message: 'hello' });
  assert.equal(second[0], 'https://spring.invalid/api/v1/ai/chat');
  assert.deepEqual(second[1], {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message: 'next', session_id: 'session' }),
    credentials: 'omit', redirect: 'error', signal,
  });
});
