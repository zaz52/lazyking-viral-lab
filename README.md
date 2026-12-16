# 懒大王爆款实验室 · lazyking-viral-lab

线上：**https://topic.lyyhome.cv/** —— 打开就能用，不用注册、不用填 Key。
站长：[@ailyy888](https://x.com/ailyy888)

一个把「找对标 → 拆爆款 → 出选题 → 出封面」串成闭环的自媒体工作台。最初基于 [viral-topic-distill](https://github.com/lonely-dance-lab/viral-topic-distill)（MIT）部署，之后按站长需求长成了现在这样，拆解框架借鉴 [social-account-doctor](https://github.com/JuneYaooo/social-account-doctor)（MIT）。

## 能干什么

**搜集**
- 免费搜 YouTube / TikTok / Reddit / X（X 走公开索引），可读 TikTok 开头字幕和 YouTube 热评
- 智能找对标：填定位，自动识别赛道 5 维本质（载体/情绪/审美/结构/反差点），生成 6 个搜索词矩阵并行搜
- 小红书 / 抖音付费抓取：关键词搜，或填博主主页链接直接抓全部作品（自动翻页，最多 300 条）
- 手动导入：粘贴标题+链接，或上传 JSON 采集文件

**分析**（默认模型 gpt-6.1-sol，思考强度 high；也可在「模型设置」里换自己的 OpenAI 兼容接口，Chat / Responses 都行）
- 账号体检：账号阶段、爆款公式、定位风险、对标差距、P0/P1/P2 行动清单、下一条发什么
- 拆解爆款：挑数据最好的 5 条，4 维钩子（视觉/文字/口播/剧情）+综合权重、封面公式、骨架、评论区在聊什么、为什么火、标签组合、仿写初稿
- 出选题：先蒸馏爆款规律（中位数、爆款倍数、垫底对照），再出 10 个选题，每个标注模仿了哪条爆款
- 素材仿写：粘自己的素材，先炼核心事实/独家要素/信息缺口，再出初稿，不编素材
- 带货脚本：粘商品资料，出商品事实卡、流量点/转化点、15/30/60 秒口播、分镜、风险缺口

**出图**
- 选题自动出封面（默认虾蹬 agnes-image-2.5-flash，右下角水印区自动裁掉），也可换自己的出图接口

## 架构

- Cloudflare Worker `viral-topic-workbench`，自定义域名 `topic.lyyhome.cv`
- 数据：Monid（免费接口 + 小红书/抖音付费抓取，站长余额）
- 模型：站长服务器默认（贾维斯 gpt-6.1-sol 出选题/拆解，虾蹬出图）；访客填自己的接口则优先用自己的，Key 只存访客浏览器
- 三把站长 Key 都在 Worker 密钥里（`MONID_KEY` / `JARVIS_KEY` / `XIADENG_KEY`），不进代码、不进界面
- 防滥用：接口白名单、同源校验、单 IP 限速、余额接口不对外
- 界面：苹果官网玻璃简约风

## 本地部署

见 [README-本地部署.md](README-本地部署.md)。云端部署：`python3 scripts/deploy.py`。

## 来源与许可

MIT。初版来自 lonely-dance-lab/viral-topic-distill，拆解/体检/仿写框架借鉴 JuneYaooo/social-account-doctor，LICENSE 在本目录。
