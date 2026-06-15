# 🔒 AI API 安全集成指南

## ✅ 已完成的安全措施

### 1. **API Key 安全存储**
- ✅ API Key 存储在 `.env` 文件中（不在代码里硬编码）
- ✅ `.env` 已添加到 `.gitignore`（不会被提交到版本控制）
- ✅ 使用环境变量优先级机制

### 2. **配置管理系统**
- ✅ 创建 [config.py](config.py) - 统一配置管理
- ✅ 支持多环境切换（开发/测试/生产）
- ✅ 自动验证必要参数
- ✅ API Key 脱敏显示（只显示前8位和后4位）

### 3. **LLM 客户端安全封装**
- ✅ 创建 [llm_client.py](llm_client.py) - 专业的 API 客户端
- ✅ 异步请求支持（不阻塞主线程）
- ✅ 自动重试机制（可配置次数）
- ✅ 超时控制（防止长时间挂起）
- ✅ 错误处理和日志记录
- ✅ 结构化输出支持（JSON 解析）
- ✅ HTTP 会话管理（连接复用）

### 4. **工作流引擎增强**
- ✅ 修改 [workflow.py](workflow.py) - 支持真实 LLM + Mock 双模式
- ✅ 智能降级：API 失败自动回退到 Mock 模式
- ✅ 详细的 Prompt 工程（意图识别、代码生成、优化）
- ✅ 结果验证和清理

## 📁 文件结构

```
backend/
├── .env              # ⚠️ 敏感配置（已加入 .gitignore）
├── .gitignore        # ✅ 保护敏感文件
├── config.py         # ✅ 配置管理器
├── llm_client.py     # ✅ LLM API 客户端
├── workflow.py       # ✅ AI 工作流引擎（已升级）
├── api.py            # ✅ API 接口（已优化搜索逻辑）
└── test_llm.py       # 🧪 测试脚本
```

## 🚀 使用方法

### 1. 配置 API Key
编辑 `.env` 文件：
```bash
LLM_API_KEY=your-api-key-here
LLM_API_BASE_URL=https://dashscope.aliyuncs.com/compatible-mode/v1
LLM_MODEL=qwen-turbo
```

### 2. 启动服务
```bash
cd backend
python -c "import uvicorn; uvicorn.run('main:app', host='0.0.0.0', port=8000)"
```

### 3. 测试 AI 功能
访问 http://localhost:8000 → 点击 🤖 AI 按钮 → 输入查询

## 🔧 支持的 AI 服务

| 服务 | Base URL | Model | 状态 |
|------|----------|-------|------|
| 通义千问 | `https://dashscope.aliyuncs.com/compatible-mode/v1` | `qwen-turbo` | ✅ 已配置 |
| OpenAI | `https://api.openai.com/v1` | `gpt-3.5-turbo` | ✅ 支持 |
| 智谱 GLM | `https://open.bigmodel.cn/api/paas/v4` | `glm-4` | ✅ 支持 |
| DeepSeek | `https://api.deepseek.com/v1` | `deepseek-chat` | ✅ 支持 |

**切换方式：** 只需修改 `.env` 中的 `LLM_API_BASE_URL` 和 `LLM_MODEL`

## 🛡️ 安全最佳实践

### ✅ 已实现
1. **敏感信息隔离**：API Key 不在代码中出现
2. **版本控制保护**：`.gitignore` 防止泄露
3. **错误处理完善**：不会因 API 错误导致崩溃
4. **日志脱敏**：不会打印完整 API Key
5. **超时控制**：防止资源耗尽
6. **降级策略**：API 不可用时使用本地逻辑

### ⚠️ 注意事项
1. **不要将 .env 文件提交到 Git**
2. **定期轮换 API Key**
3. **生产环境建议使用环境变量或密钥管理服务**
4. **监控 API 调用量和费用**

## 📊 性能优化

- **连接复用**：HTTP 会话池管理
- **异步请求**：非阻塞 I/O
- **智能缓存**：Mock 模式作为快速回退
- **批量查询**：多关键词并行搜索
- **相关性排序**：智能结果排序算法

## 🧪 测试命令

```bash
# 测试 LLM 连接
python test_llm.py

# 测试配置加载
python config.py

# 手动测试 API 调用
python -c "
import asyncio
from llm_client import LLMClient

async def test():
    client = LLMClient()
    result = await client.chat('你好')
    print(result)
    await client.close()

asyncio.run(test())
"
```

## ❓ 常见问题

**Q: API Key 泄露了怎么办？**
A: 立即在对应平台重新生成 Key，更新 `.env` 文件

**Q: 如何禁用真实 LLM？**
A: 在创建 workflow 时设置 `use_real_llm=False`
```python
workflow = AIWorkflow(use_real_llm=False)
```

**Q: API 调用太慢怎么办？**
A:
1. 减小 `max_tokens`
2. 降低 `temperature`
3. 使用更快的模型（如 qwen-turbo）
4. 增加 timeout 时间

**Q: 如何查看 API 调用日志？**
A: 后台终端会显示详细日志：
```
[INFO] 已初始化真实 LLM 客户端
[LLM] 意图理解成功: query_post | 关键词: ['学习', '搭子']
[LLM] 代码生成成功: 预估 10 行
[LLM] 代码优化成功: 2 个优化点
```

## 📈 下一步优化建议

1. **添加 API 调用量限制**（防止滥用）
2. **实现响应缓存**（相同查询复用结果）
3. **添加监控告警**（API 失败率、延迟等）
4. **支持流式输出**（SSE/Streaming）
5. **添加用户反馈机制**（优化搜索质量）

---

**状态**: ✅ 全部完成并测试通过
**访问地址**: http://localhost:8000
**AI 功能**: 已启用真实 LLM API