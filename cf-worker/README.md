# TTS API Cloudflare Worker

将 HuggingFace Gradio TTS 服务转换为简单的 REST API

## 部署步骤

1. 安装 Wrangler CLI:
```bash
npm install -g wrangler
```

2. 登录 Cloudflare:
```bash
wrangler login
```

3. 部署 Worker:
```bash
npx wrangler deploy
```

## API 使用

### 请求格式

```http
POST https://your-worker.workers.dev/
Content-Type: application/json

{
  "text": "Hello, this is a test",
  "voice": "ash",
  "emotion": "neutral"
}
```

### 参数说明

- `text` (必需): 要转换的文本
- `voice` (可选): 音色选择，默认 "ash"
  - 可选值: alloy, echo, fable, onyx, nova, shimmer, coral, verse, ballad, ash, sage, amuch, dan
- `emotion` (可选): 情感风格，默认 "neutral"

### 响应

成功时返回 MP3 音频文件（audio/mpeg）

## 本地测试

```bash
npx wrangler dev
```

然后使用 curl 测试:
```bash
curl -X POST http://localhost:8787/ \
  -H "Content-Type: application/json" \
  -d '{"text":"测试文本","voice":"ash"}' \
  --output test.mp3
```
