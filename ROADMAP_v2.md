# 校园表白墙 2.0 路线图：从 Web 到小程序

> v1.0（现在）：HTML + FastAPI + Supabase，PC 浏览器
> v2.0（未来）：微信小程序 + 抖音小程序，触达 90% 中国大学生

---

## 一、为什么必须做小程序？

| 维度 | Web（v1.0） | 小程序（v2.0） |
|------|-------------|----------------|
| **学生覆盖率** | 50%（课设演示够） | 95%+（人手微信） |
| **使用门槛** | 输入网址/收藏书签 | 扫一扫即用 |
| **推送触达** | ❌ 无 | ✅ 服务通知（template msg） |
| **登录** | 账号密码/手机号/微信 | 微信一键登录（0 摩擦） |
| **支付** | ❌ 难 | ✅ 校园卡/微信支付 |
| **分享裂变** | 复制链接 | 卡片式分享到聊天/朋友圈 |
| **离线/弱网** | ❌ | ✅ 内置兜底 |
| **原生能力** | 几乎无 | 拍照/扫码/位置/通知 |

**结论**：v1.0 验证产品和算法，v2.0 验证运营和增长。

---

## 二、复用率：v1.0 → v2.0 哪些能直接搬？

✅ **完全不用改**（约 70% 工作量）：
- FastAPI 后端全部代码（100%）
- Supabase 数据库表结构（100%）
- 5 个 Agent 的 AI 聊天逻辑（100%）
- 部署在 Railway 的后端公网 URL（100%）
- 所有算法/数据/模型（100%）

🔄 **要重写前端**（约 30% 工作量）：
- 4 个 HTML → 4 个小程序页面（`.wxml` + `.js` + `.wxss`）
- `config.js` → `app.js` 的 `globalData.apiBase`
- `auth.js` → 微信登录 + `wx.setStorageSync('token', ...)`

---

## 三、技术选型：Taro vs uni-app vs 原生

| 框架 | 优点 | 缺点 | 推荐度 |
|------|------|------|--------|
| **Taro 4** | 京东，React 语法，多端编译 | 生态略小 | ⭐⭐⭐⭐⭐ |
| **uni-app** | DCloud，Vue 语法，最大生态 | 部分 API 不标准 | ⭐⭐⭐⭐⭐ |
| **原生微信** | 性能最好 | 只支持微信 | ⭐⭐ |
| **Taro + React** | 团队会 React 的话首选 | 学习曲线 | ⭐⭐⭐⭐ |

**推荐**：**Taro 4 + React + TypeScript**
- 团队若会 React，上手 0 成本
- 一份代码同时编译到：微信小程序 + 抖音小程序 + H5（保留 v1.0）+ 支付宝
- 官方维护活跃（2024 年仍在更新）

---

## 四、4 周开发计划

### Week 1：环境 + 框架

```bash
# 1. 安装 Taro CLI
npm i -g @tarojs/cli

# 2. 初始化项目（用 React + TypeScript 模板）
taro init xiaoyuanbiaobaiqiang-mini
# 选择: react + ts + less

# 3. 跑起来
cd xiaoyuanbiaobaiqiang-mini
npm run dev:weapp
```

**配置 app.config.ts**：
```ts
export default defineAppConfig({
  pages: ['pages/index/index', 'pages/post-detail/post-detail',
          'pages/ai-chat/ai-chat', 'pages/profile/profile'],
  window: { navigationBarTitleText: '校园表白墙' }
})
```

**app.ts 注入 API_BASE**：
```ts
import { getApiBase } from './utils/config'

const stored = wx.getStorageSync('railway_api')
const apiBase = stored || 'https://xxx.up.railway.app/v1'

App({
  globalData: { apiBase, user: null }
})
```

### Week 2：核心页面（首页 + 发布 + 详情）

**pages/index/index.tsx**（列表页）：
- 顶部 TabBar：全部/表白/分享/活动/失物/吐槽/二手/求助
- 列表卡片：标题 + 摘要 + 点赞数 + 评论数
- 下拉刷新 + 触底加载

**pages/post-detail/post-detail.tsx**（详情页）：
- 完整内容 + 评论列表 + 点赞按钮
- 复用 v1.0 的 `/v1/posts/{id}` 接口

**pages/post-publish/post-publish.tsx**（发布页）：
- 8 种类型选择（Grid 布局）
- 标题/正文/图片上传（微信 wx.uploadFile）

### Week 3：AI 聊天 + 个人中心

**pages/ai-chat/ai-chat.tsx**（AI 聊天）：
- 沿用 v1.0 5 Agent 流程，**只改请求 URL**
- 历史会话存 `wx.setStorageSync`
- 快捷问题按钮 + 自由输入

**pages/profile/profile.tsx**（个人中心）：
- **微信一键登录**（替代 v1.0 的账号密码/手机号）
- 我的帖子/评论/点赞
- 设置（清缓存、退出登录）

### Week 4：登录 + 提审 + 发布

**微信登录对接**：
```ts
// 1. wx.login() 拿 code
const { code } = await wx.login()
// 2. 发到后端换 openid + 自定义 session
const res = await post('/auth/wechat-mini', { code })
wx.setStorageSync('token', res.token)
// 3. 后续所有请求带 Authorization: Bearer <token>
```

**后端加一个接口**（工作量 2 小时）：
```python
# backend/auth_api.py
@router.post("/v1/auth/wechat-mini")
async def login_by_wechat(code: str):
    # 用 code 调微信接口 https://api.weixin.qq.com/sns/jscode2session
    # 拿 openid
    # 查 users 表，存/更新 wx_openid
    # 返回 JWT session_token
```

**提交审核**：
- 微信小程序后台：https://mp.weixin.qq.com
- 类目：**社交 > 校园社交**（需 ICP 备案或学校资质）
- 测试号先开发，资质下来再上架

---

## 五、运营冷启动

1. **种子用户**（第 1 周 100 人）
   - 校园表白墙公众号/抖音号发推文
   - 各院系学生会群里发小程序码
2. **激励机制**（第 2-4 周 1000 人）
   - 发帖 + 评论 = 积分 → 兑换周边
   - "表白被点赞 ≥ 50" 推表白墙公众号
3. **内容运营**（持续）
   - 每日精选 3 条推公众号
   - 节日活动（情人节、520、毕业季）

---

## 六、商业化（如果想创业）

| 阶段 | 时间 | 收入模式 | 预期月收入 |
|------|------|----------|------------|
| v1.0 | 现在 | 0（课设） | 0 |
| v2.0 早期 | +3 月 | 校园周边店广告 | 0 |
| v2.0 中期 | +6 月 | 校园卡分成/外卖 CPS | 5k-2w |
| v2.0 后期 | +12 月 | 校企合作/活动赞助 | 5w+ |
| 跨校扩张 | +24 月 | 多个高校 SaaS | 50w+ |

---

## 七、风险点

| 风险 | 概率 | 应对 |
|------|------|------|
| 微信小程序审核不通过（社交类敏感） | 中 | 申请"校园社交"类目，需学校授权 |
| 监管要求实名 + 备案 | 高 | 接入微信手机号一键 + 后端存证 |
| 校园舆情事故 | 中 | 内容审核（已有 ContentModerator）+ 人工值守 |
| 服务器被攻击 | 低 | Railway 自带 WAF + Supabase RLS |
| 团队解散/毕业 | 高 | 写好交接文档，开源到 GitHub |

---

## 八、立即可做（这周）

如果你想立刻开始，按顺序做：

1. **现在**：把 v1.0 在 Railway 上跑起来（按 deployment_railway.md）
2. **今天**：找 5-10 个同学测试 v1.0，收集反馈
3. **明天**：去微信公众平台 https://mp.weixin.qq.com 注册小程序账号（个人/企业均可，企业需营业执照）
4. **本周末**：`npm i -g @tarojs/cli` 把开发环境搭起来
5. **下周**：照着 Week 1-2 把首页跑通

---

## 九、参考资源

- Taro 官方文档：https://taro-docs.jd.com
- 微信小程序开发：https://developers.weixin.qq.com/miniprogram/dev/
- 校园社交类目要求：https://developers.weixin.qq.com/miniprogram/product/material/
- 实战案例：「表白墙」「校园集市」「失物招领」类小程序 GitHub 一搜一堆
