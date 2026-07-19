# 多环境驱动矩阵与 API SDK 动态寻址 (`Driver Selection Matrix & LLM SDKs`)

在执行银行流水提取作业前，智能体和调度脚本程序会根据系统软硬件算力、操作系统及网络连通性，自动在以下矩阵中进行驱动选型表解析。

---

## 1. 环境自适应驱动选型矩阵 (`Driver Selection Matrix`)

### 1.1 OCR 空间切分驱动 (`OCR Engine Options`)
| 驱动方案 | 适用系统平台 | 核心路径与技术优势 |
| :--- | :--- | :--- |
| **方案 A: macOS / iOS Native Vision API** | 苹果 macOS / MacBook | 调用原生 `Vision.framework`。**零显存，极速秒级并发**，天然输出带 `bounding_boxes` 的归一化物理边界，最推荐方案。 |
| **方案 B: PaddleOCR / EasyOCR** | Linux / Windows / Docker 跨平台服务器 | PP-OCRv4 深度学习底层开源模型，支持 CUDA / CPU 线程池。对倾斜、残损及红色公章压盖密集的表格文字有极高切准率。 |
| **方案 C: Cloud OCR API** | 无 GPU 轻薄本或微服务环境 | 动态发起 HTTPS 请求调用各大云厂商的票据文字识别专用 API，极速返回带切切坐标的底层行集。 |

### 1.2 大模型多模态视觉推理驱动 (`LLM Vision Inference Options`)
| 驱动方案 | 适用工作模式 | 架构特点与调用规范 |
| :--- | :--- | :--- |
| **方案 A: 内置 Agent 会话直写 (`Built-in Session Mode`)** | **Antigravity / Claude Code / Cursor 交互界面（主选）** | 由搭载多模态感知力的智能体直接通过 `view_file` 审看凭证切图与契约 JSON。**零 API 密钥开销、零外网依赖**。 |
| **方案 B: Python 后端 SDK 跑批 (`Headless API SDK Mode`)** | 命令行 Cron 定时任务 / 自动化跑批 | `scripts/run_pipeline.py` 在执行端到端处理时，通过环境变量动态加载所需 SDK 密钥。 |
| **方案 C: 内网 GPU 容器化私有部署 (`On-Premise LLM Mode`)** | 高密金融内网 | 针对严禁凭证图片外传的机构，连接内网集群的 `Qwen2-VL` / `InternVL2` 私有容器，调用 `OPENAI_API_BASE` (`vLLM`/`Ollama` 端口) 执行全密闭环处理。 |

---

## 2. Headless 跑批脚本环境变量寻址优先级 (`API Key Resolution Sequence`)

当使用终端调用 `scripts/run_pipeline.py` 进行批处理时，系统按以下优先级顺序自动探测当前环境并调用对应的官方 SDK：

```mermaid
graph TD
    A[启动自动化处理主引擎 run_pipeline.py] --> B{环境变量探测: GEMINI_API_KEY ?}
    B -- Yes --> C[实例化 google-genai SDK<br/>调用 gemini-1.5-pro / flash]
    B -- No --> D{环境变量探测: ANTHROPIC_API_KEY ?}
    D -- Yes --> E[实例化 anthropic SDK<br/>调用 claude-3-5-sonnet-20241022]
    D -- No --> F{环境变量探测: OPENAI_API_KEY ?}
    F -- Yes --> G[实例化 openai SDK<br/>调用 gpt-4o / gpt-4o-mini]
    F -- No --> H{探测: OPENAI_API_BASE ?}
    H -- Yes --> I[本地私有 GPU 模型<br/>调用 vLLM / Ollama 接口]
    H -- No --> J[降级为基础 OCR 坐标聚类切分<br/>记录预警日志]
```
