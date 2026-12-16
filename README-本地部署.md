# 爆款选题工作台 · 本地电脑部署说明

站点：https://topic.lyyhome.cv/ ，Cloudflare Worker 名：`viral-topic-workbench`。
上游仓库：https://github.com/lonely-dance-lab/viral-topic-distill （MIT）。

## 目录
- `app/public/index.html` 页面（苹果玻璃简约风，按站长参考图版式）
- `app/public/sample.json` 示例数据，`app/public/og.png` 分享图
- `app/worker.js` Worker：静态资源 + `/api/*` 转发 Monid（接口白名单、同源校验、单 IP 限速）
- `wrangler.jsonc` 本地部署配置（已绑 topic.lyyhome.cv）
- `scripts/deploy.py` 是云端 Muse 那边用的部署脚本，本地不用管

## 本地改完怎么上线
1. 装 Node.js，然后在项目目录：`npx wrangler login`（登站长的 Cloudflare 账号）
2. Monid Key 已经存在 Worker 密钥 `MONID_KEY` 里，重新部署不会丢，不用再填。换 Key 时：`npx wrangler secret put MONID_KEY`
3. 部署：`npx wrangler deploy`

注意：密钥不要写进代码、不要发聊天。`/api/*` 非站内页面请求返回 403 是防滥用设计，首页正常。
