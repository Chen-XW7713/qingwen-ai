# 清文 Qingwen

中文 AI 文本特征检测与参考改写工作台，面向学术写作和通用写作。

支持在浏览器内运行检测和轻量改写模型，并提供可选 Python 检测后台及兼容 Chat Completions 的改写 API。

![清文工作台界面](docs/screenshot.png)

## 功能

- 学术写作、通用写作两种模式。
- 分段检测、风险片段定位及分类分数展示。
- AI 辅助参考改写、原文与改写对比、数字变化提示。
- 改写后复检及 JSON 检测报告导出。
- 浏览器本地推理，无需 API 密钥；支持取消任务和下载进度显示。
- 可选本机 Python 检测和服务端 API 改写。

## 快速开始

需要 Python 3.10 或更新版本。

Windows PowerShell：

```powershell
.\start.ps1
```

或手动启动（Windows）：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-web.txt
.\.venv\Scripts\python.exe -m uvicorn server:app --host 127.0.0.1 --port 8765
```

macOS / Linux：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-web.txt
.venv/bin/python -m uvicorn server:app --host 127.0.0.1 --port 8765
```

打开 <http://127.0.0.1:8765>。默认浏览器模式无需安装 PyTorch。

首次检测会从 Hugging Face 下载约百兆量化模型，首次改写会下载更大的 Qwen 0.5B 模型。模型保存在当前浏览器的 Cache Storage 中；缓存被回收或更换浏览器后，可能需要重新下载。网络受限时会显示错误。改写使用 CPU/WASM，性能取决于设备，轻量模型质量有限。

## 可选：本机 Python 检测

在虚拟环境安装 `requirements.txt`，重启后台，在网页运行设置中选择“本机 Python 服务”。首次检测下载原始检测模型到项目 `models/` 缓存；已有 `models/detector/` 权重时优先使用。模型权重不随仓库分发。

## 可选：API 改写

复制 `.env.example` 为 `.env`，在服务端填写：

```dotenv
LLM_API_KEY=your_api_key
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-flash
```

重启后台，在网页运行设置中选择“服务端 API”。使用其他兼容服务时修改地址和模型名。密钥留在服务端；`.env` 已被 Git 忽略。未配置时返回明确错误。

## 检测结果如何理解

- 检测覆盖完整输入，按约280字符分段，末尾短片段合并；单段最多512 tokens。
- 实验阈值：AI 类别分数达到0.80为高风险，达到0.50为需关注。
- 高风险片段占比 = 高风险片段的非空白字符数 / 纳入检测的非空白字符数。
- 片段高亮继承片段级判断，不是对每个字符单独识别。
- 阈值尚未经过目标用户语料校准。分数不代表真实 AI 创作比例，不等同于知网等平台报告，不用于认定学术不端。
- 不保证改写后分数下降。采用改写前，请核对事实、数字、单位、引用及结论强度。

## 模型与技术

| 用途 | 模型 / 实现 |
| --- | --- |
| 中文检测原始模型 | `yuchuantian/AIGC_detector_zhv3` |
| 浏览器检测 | `krito2025/aigc-detector-zh-onnx`，ONNX q8，固定修订 `315d8c250a6a18cfaef2f12079522b41a4d9ae8f` |
| 浏览器轻量改写 | `onnx-community/Qwen2.5-0.5B-Instruct`，q4，固定修订 `22942cb7d7ba4cc81bb4673549ca4d4614469b5e` |
| 前端 | HTML / CSS / JavaScript，Transformers.js 3.8.1，Web Worker |
| 可选后台 | FastAPI / PyTorch / Transformers |

浏览器模型是第三方量化转换，可能与原始模型存在数值差异。模型与第三方组件的来源及许可说明见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

## 隐私

浏览器模式从 Hugging Face/CDN 下载模型及运行库，正文在设备内处理。API 模式会向配置的模型服务商发送正文。本机 Python 检测只将最近12次结果缓存在进程内存中，重启后清除，不将正文写入日志或用于训练。

## 测试与构建

```bash
python -m unittest test_core -v
node build.mjs
node --check dist/server/index.js
```

测试覆盖分段完整性、输入校验、无密钥错误、跨站请求及静态文件隔离。网页交互、浏览器模型检测和轻量改写已进行本机验证；这不构成检测准确率评测。

构建需要 Node.js，生成 `dist/server/index.js` Worker ES module。构建不需要账号或站点ID；部署到具体平台时另行配置。Worker 使用浏览器模型，不运行 Python/PyTorch 后台。

## 当前状态

实验原型。暂未提供账户、支付、完整线上限额或生产运维配置。不要直接将本机开发服务暴露到公网。

应用源码尚未指定许可证；模型和第三方组件按各自许可使用。
