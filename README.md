# 爆款选题工作台（topic.lyyhome.cv）

## 2026-12-16 免费采集更新

- YouTube、TikTok、Reddit 和 X 从 Monid 的 sft 接口采集。Worker 每次提交前检查零美元单价。X 使用公开索引，按 @账号 搜索时过滤作者，结果可能不完整。
- 展开「导入公开作品」可粘贴小红书和抖音的标题与链接，或多选本地技能生成的 `*-free-*.json` 和本站导出文件。单个文件最大 4 MB。仅导入时在浏览器内处理，生成选题时会将摘要发送给模型服务。
- 采集接口和模型生成分别管理。站长密钥保存在 Worker 的 `MONID_KEY`。点击生成选题、封面仍会使用站长的模型服务额度。
- 云端内嵌发布和 Wrangler 部署共用 `app/worker.js`。仓库的 `app/public/og.png` 沿用原站分享图。更新后可用 `node --test scripts/free-collection.test.mjs` 检查采集白名单和零报价限制。

## 初版部署记录

2026-12-16 按 Songyu 要求部署，同日晚改版。来源：github.com/lonely-dance-lab/viral-topic-distill（MIT，LICENSE 在本目录）。

- 线上：https://topic.lyyhome.cv/ ，Cloudflare Worker `viral-topic-workbench`，根域名 lyyhome.cv 未动。
- 部署：`python3 scripts/deploy.py`（静态资源内嵌进 Worker，/api/* 转发 api.monid.ai；metadata 带 keep_bindings secret_text，不会清掉密钥）。
- Key：站长的 Monid Key 存在 Worker 密钥 `MONID_KEY` 里（Cloudflare secrets API 设置，不进代码、不进界面、访客看不到）。换 Key 用 secrets API 覆盖同名密钥即可，不要写进任何文件。
- 公开使用（站长定）：谁打开都能用，不用注册不用填 Key。防滥用：/api/start 只放行页面实际用的 provider+endpoint 组合、同源请求才行、单 IP 限速（10 分钟总 90 次、付费 16 次、出封面 3 次）、余额接口不对外。免费额度全站共享（每小时 50 次、每天 200 次）；付费对标/出选题/出封面花的是站长余额，余额 2026-12-16 晚约 $0.91。
- 界面：2026-12-16 晚先按「突出＋动感」重做（深色渐变左栏、橙粉紫渐变），站长不喜欢，改定苹果官网玻璃简约风；同日晚站长发参考图定版式：顶栏导航＋居中大标题（第二行淡彩渐变）＋宽玻璃表单卡（平台标签、两列输入、底部开关与按钮）＋三步卡，付费对标收进表单卡折叠区，功能与原版一致：搜集 YouTube/TikTok/Reddit、X/小红书/抖音付费对标、出 10 个选题、出封面、示例数据、复制 Markdown、下载数据。界面不显示价格和余额。
- 改动记录：删原作者 Analytics 行；canonical/OG 换本站；删 Key 输入区与查余额；左栏底部加站长 X @ailyy888。
- 同仓 skill 在 ~/workspace/custom-skills/viral-topic-distill/；Monid CLI 0.2.0 已装并存好同一把 Key（label main），聊天里说「用爆款选题蒸馏拆 XX 赛道」可直接跑。
