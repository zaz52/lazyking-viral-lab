// 爆款选题工作台 · Cloudflare Worker（本地 wrangler 部署版）
// 静态页面由 assets 提供（app/public/）；/api/* 转发 api.monid.ai，
// 用 Worker 密钥 MONID_KEY（wrangler secret put MONID_KEY 设置，不进代码、不进界面）。
// 公开站防滥用：接口白名单 + 同源校验 + 单 IP 限速；余额接口不对外。
const API = 'https://api.monid.ai';
const ALLOW = {
  'sft': ['/free/youtube/search','/free/tiktok/search','/free/youtube/channel-videos','/free/reddit/subreddit-posts','/free/reddit/search','/free/x/search','/free/tiktok/transcript','/free/youtube/comments'],
  'anyapi': ['/rednote.search','/douyin.user_posts'],
  'everyinfra': ['/xiaohongshu/user_posts'],
  'tikhub': ['/api/v1/douyin/search/fetch_general_search_v2'],
  'mrscraper': ['/gemini/ask'],
  'cloro': ['/gemini/ask'],
  'openai': ['/v1/image/gpt-image-2.6-sunburst'],
};
const PAID = new Set(['anyapi','tikhub','everyinfra','mrscraper','cloro','openai']);
const hits = new Map();
function rateOk(ip, kind, limit, windowMs) {
  const now = Date.now(), k = ip + '|' + kind;
  let a = (hits.get(k) || []).filter(t => now - t < windowMs);
  if (a.length >= limit) { hits.set(k, a); return false; }
  a.push(now); hits.set(k, a);
  if (hits.size > 5000) hits.clear();
  return true;
}
const json = (obj, status = 200) => new Response(JSON.stringify(obj),
  { status, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' } });
async function forward(method, path, key, body) {
  const r = await fetch(API + path, { method,
    headers: { authorization: `Bearer ${key}`, 'content-type': 'application/json', 'user-agent': 'viral-topic-workbench/1.0' },
    body: body ? JSON.stringify(body) : undefined });
  return new Response(await r.text(),
    { status: r.status, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' } });
}
async function zeroPrice(endpoint, key) {
  try {
    const response = await forward('POST', '/v1/inspect', key, { provider: 'sft', endpoint });
    if (!response.ok) return false;
    const meta = await response.json();
    const price = meta?.price;
    return meta?.provider === 'sft' && meta.endpoint === endpoint &&
      price?.type === 'PER_CALL' && price.amount?.currency === 'USD' && price.amount.value === 0;
  } catch {
    return false;
  }
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (!url.pathname.startsWith('/api/')) return env.ASSETS.fetch(req);
    // 浏览器同源 GET 通常省略 Origin，轮询使用同源页面地址和 Fetch Metadata。
    const origin = req.headers.get('origin');
    let sameOrigin = origin === url.origin;
    if (!origin && req.method === 'GET' && req.headers.get('sec-fetch-site') === 'same-origin') {
      try { sameOrigin = new URL(req.headers.get('referer')).origin === url.origin; } catch {}
    }
    if (!sameOrigin) return json({ error: 'forbidden' }, 403);
    const key = (env && env.MONID_KEY || '').trim();
    if (!key) return json({ error: '服务未配置' }, 503);
    const ip = req.headers.get('cf-connecting-ip') || 'unknown';
    if (url.pathname === '/api/start' && req.method === 'POST') {
      const raw = await req.text();
      if (raw.length > 120000) return json({ error: '请求太大' }, 413);
      let b; try { b = JSON.parse(raw); } catch { return json({ error: 'bad json' }, 400); }
      if (typeof b?.provider !== 'string' || typeof b?.endpoint !== 'string') return json({ error: 'bad request' }, 400);
      if (!Object.hasOwn(ALLOW, b.provider) || !ALLOW[b.provider].includes(b.endpoint)) return json({ error: 'forbidden' }, 403);
      const wantPurpose = (b.provider === 'anyapi' || b.provider === 'tikhub' || b.provider === 'everyinfra') ? 'collect'
        : b.provider === 'openai' ? 'cover' : 'topics';
      if (PAID.has(b.provider) && b.purpose !== wantPurpose)
        return json({ error: '请从页面入口发起请求' }, 403);
      if (!rateOk(ip, 'all', 90, 10 * 60 * 1000)) return json({ error: '用的人多，稍等几分钟再试' }, 429);
      if (PAID.has(b.provider) && !rateOk(ip, 'paid', 40, 10 * 60 * 1000)) return json({ error: '生成次数较多，请稍后再试' }, 429);
      if (b.provider === 'openai' && !rateOk(ip, 'cover', 3, 10 * 60 * 1000)) return json({ error: '封面生成太勤，稍等几分钟' }, 429);
      const body = { provider: b.provider, endpoint: b.endpoint };
      if (b.provider === 'sft' && !(await zeroPrice(b.endpoint, key)))
        return json({ error: '未能确认接口免费，已跳过本次采集' }, 409);
      if (b.input) body.input = b.input;
      return forward('POST', '/v1/run', key, body);
    }
    const m = url.pathname.match(/^\/api\/runs\/([A-Za-z0-9_-]{6,64})$/);
    if (m && req.method === 'GET') {
      if (!rateOk(ip, 'poll', 600, 10 * 60 * 1000)) return json({ error: 'too many' }, 429);
      return forward('GET', `/v1/runs/${m[1]}`, key);
    }
    if (url.pathname === '/api/file' && req.method === 'GET') {
      let u; try { u = new URL(url.searchParams.get('u') || ''); } catch { return json({ error: 'bad url' }, 400); }
      const h = u.hostname;
      if (u.protocol !== 'https:' || !(h === 'sfs.monid.ai' || (h.startsWith('sfs.') && h.endsWith('.monid.ai'))))
        return json({ error: 'forbidden' }, 403);
      const r = await fetch(u.toString());
      return new Response(r.body, { status: r.status,
        headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' } });
    }
    return json({ error: 'not found' }, 404);
  },
};
