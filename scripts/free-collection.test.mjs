import test from 'node:test';
import assert from 'node:assert/strict';
import worker from '../app/worker.js';

const origin = 'https://workbench.example';
const env = { MONID_KEY: 'offline-test' };

function start(provider, endpoint, purpose) {
  return worker.fetch(new Request(origin + '/api/start', {
    method: 'POST', headers: { origin },
    body: JSON.stringify({ provider, endpoint, purpose, input: { body: { query: 'demo' } } }),
  }), env);
}

test('收费采集、未知来源和误发的模型请求在本地拒绝', async t => {
  const network = t.mock.method(globalThis, 'fetch', () => assert.fail('unexpected request'));
  for (const [provider, endpoint] of [
    ['twitterdata.io', '/users/tweets'], ['anyapi', '/rednote.search'],
    ['tikhub', '/api/v1/douyin/search/fetch_general_search_v2'],
    ['sft', '/other'], ['mrscraper', '/gemini/ask'],
  ]) {
    assert.equal((await start(provider, endpoint)).status, 403);
  }
  assert.equal(network.mock.callCount(), 0);
});

test('逐次检查服务商、接口、币种与零单价', async t => {
  let value = 0;
  let override = {};
  const paths = [];
  t.mock.method(globalThis, 'fetch', async (url, opts) => {
    const path = new URL(url).pathname;
    paths.push(path);
    if (path === '/v1/inspect') {
      return Response.json({ ...JSON.parse(opts.body),
        price: { type: 'PER_CALL', amount: { currency: 'USD', value } }, ...override });
    }
    return Response.json({ status: 'ok' });
  });
  for (value of [0.01, null, '0', false]) {
    assert.equal((await start('sft', '/free/x/search')).status, 409);
  }
  value = 0;
  for (override of [{ provider: 'another' }, { endpoint: '/other' }, { price: {} },
    { price: { type: 'PER_CALL', amount: { currency: 'EUR', value: 0 } } }]) {
    assert.equal((await start('sft', '/free/x/search')).status, 409);
  }
  assert(!paths.includes('/v1/run'));
  override = {};
  for (const name of ['youtube/search', 'tiktok/search', 'reddit/search', 'x/search',
    'youtube/channel-videos', 'reddit/subreddit-posts', 'youtube/comments', 'tiktok/transcript']) {
    assert.equal((await start('sft', '/free/' + name)).status, 200);
    assert.deepEqual(paths.slice(-2), ['/v1/inspect', '/v1/run']);
  }
});

test('浏览器同源 GET 可以轮询，缺少来源的请求被拒绝', async t => {
  t.mock.method(globalThis, 'fetch', async () => Response.json({ status: 'COMPLETED' }));
  const url = origin + '/api/runs/abc123';
  const headers = { referer: origin + '/', 'sec-fetch-site': 'same-origin' };
  assert.equal((await worker.fetch(new Request(url, { headers }), env)).status, 200);
  assert.equal((await worker.fetch(new Request(url), env)).status, 403);
});
