# TTS 辅助背诵工具

将 HuggingFace Space TTS 服务转换为便捷的桌面辅助工具，专为背诵学习设计

## 项目架构

```
tts-helper-project/
├── cf-worker/           # Cloudflare Worker API 代理
│   ├── index.js        # Worker 主代码
│   ├── wrangler.toml   # 部署配置
│   └── README.md       # 部署说明
│
└── windows-client/      # Windows 桌面客户端
    ├── tts_client.py   # 主程序
    ├── requirements.txt # Python 依赖
    ├── build_exe.bat   # 打包脚本
    └── README.md       # 使用说明
```

## 快速开始

### 1. 部署 Cloudflare Worker

```bash
cd cf-worker
npm install -g wrangler
wrangler login
npx wrangler deploy
```

记下部署后的 Worker URL（如 `https://tts-api-proxy.your-name.workers.dev`）

### 2. 安装 Windows 客户端

```bash
cd windows-client
pip install -r requirements.txt
```

### 3. 配置和运行

1. **以管理员身份运行**：
```bash
python tts_client.py
```

2. 在界面中设置你的 Worker API 地址

3. 选择音色：**ash**（默认，您喜欢的音色）

## 核心功能

### 📝 文本选择朗读
- 鼠标选中任意文本
- 按住 Ctrl 键
- 点击悬浮按钮即可朗读

### 🔊 多音色支持
支持 13 种音色：
- **ash** ⭐（推荐）
- alloy, echo, fable, onyx, nova, shimmer
- coral, verse, ballad, sage, amuch, dan

### 🔁 复读机模式
- 开启复读模式
- 设置重复次数（1-10次）
- 适合背诵记忆

### ⌨️ 全局快捷键
- Ctrl+Shift+S：快速朗读剪贴板文本

## 使用场景

### 背诵英语句子
```
1. 阅读材料，标记难点
2. 选中句子 + Ctrl 触发
3. 开启复读模式（5次）
4. 跟读练习
```

### 记忆专业术语
```
1. 选中术语定义
2. Ctrl 触发朗读
3. 反复播放加深记忆
```

### 口语练习
```
1. 选择标准句型
2. ash 音色朗读
3. 模仿语音语调
```

## 技术栈

**后端（Cloudflare Worker）:**
- JavaScript
- Gradio API 封装
- Server-Sent Events 处理

**前端（Windows 客户端）:**
- Python 3.8+
- PyQt5（GUI）
- keyboard（全局热键）
- requests（API调用）

## API 参数说明

### 请求格式

```json
{
  "text": "要朗读的文本",
  "voice": "ash",
  "emotion": "neutral"
}
```

### 音色列表

| 音色 | 特点 |
|------|------|
| ash | 清晰自然，适合学习 ⭐ |
| alloy | 温和中性 |
| echo | 圆润柔和 |
| fable | 富有表现力 |
| onyx | 低沉有力 |
| nova | 明快活泼 |
| shimmer | 轻快愉悦 |

## 常见问题

### Q: 为什么需要管理员权限？
A: 全局热键监听（keyboard 库）需要管理员权限。

### Q: 音频保存在哪里？
A: 临时文件夹（`%TEMP%/tts_*.mp3`），程序关闭后自动清理。

### Q: 可以离线使用吗？
A: 不可以，需要网络连接到 Cloudflare Worker 和 HuggingFace。

### Q: 复读次数建议？
A:
- 简单句子：3次
- 中等难度：5次
- 难点内容：8-10次

## 许可证

MIT License

## 致谢

- HuggingFace Space: [NihalGazi/Text-To-Speech-Unlimited](https://huggingface.co/spaces/NihalGazi/Text-To-Speech-Unlimited)
- Cloudflare Workers
