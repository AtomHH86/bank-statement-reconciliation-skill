# Bank Statement Reconciliation Skill (`bank-statement-reconciliation-skill`)

[![Agent Skills Open Standard](https://img.shields.io/badge/Agent_Skills_Open_Standard-v6.0-blue)](https://github.com/FrancyJGLisboa/agent-skill-creator)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)

`bank-statement-reconciliation-skill` 是一个遵循 **Agent Skills Open Standard (v6.0 Level 5 Dark Factory)** 标准的企业级对账与数据结构化技能。

专为银行及金融机构凭证流水处理而设计，严格落实**“零微调 (`Zero Tweaking`)”、“绝对保真 (`Single Source of Truth`)”与“物理坐标追溯 (`BBox Audit Trail`)”**红线，生成带追溯证据链的三 Sheet 高保真财务审计 Excel 报告。

---

## 🚀 跨平台支持与兼容性 (`17+ Platforms`)

本技能开箱即用，原生兼容并在以下所有支持 `SKILL.md` 标准的 AI 开发环境与编程终端中稳定运行：

| 平台类型 | 兼容环境列表 | 交互与工具链适配说明 |
| :--- | :--- | :--- |
| **原生深度集成** | **Google Antigravity** | 内置直接支持 `view_file`、`replace_file_content`、`run_command` 及多模态会话直图。 |
| **主流 CLI / IDE** | **Claude Code (`claudecode`)**, **OpenAI Codex CLI**, **Cursor**, **Windsurf**, **Cline** | 自动触发 `SKILL.md` 第 0 节“跨智能体与工具链自适应映射表”，无缝转译为各自原生 `View`/`Edit`/`Bash` 动作。 |
| **自动化跑批** | **Python Headless Pipeline / CI/CD** | 对接 `scripts/run_pipeline.py`，自动探测 `GEMINI_API_KEY`、`ANTHROPIC_API_KEY`、`OPENAI_API_KEY` 及私有内网 `vLLM`。 |

---

## 📦 安装与部署 (`Installation`)

### 方式一：快速跨平台自动脚本安装（推荐）
直接在终端运行本目录下内置的自动探测脚本，将技能一键注册至您当前系统已安装的 AI 开发助手配置库中：

```bash
# 在 Linux / macOS 环境下：
chmod +x install.sh
./install.sh
```

### 方式二：手动挂载配置
将其作为子工程文件夹或插件放入对应 AI 开发工具的 skills/plugins 目录中，例如：
- **Antigravity**: 放置或链接于 `~/.gemini/config/skills/bank-statement-reconciliation-skill`
- **Claude Code**: 放置或配置于 `~/.claude/plugins/bank-statement-reconciliation-skill`
- **Cursor / Windsurf**: 放置于项目根目录 `.cursor/rules` 或通过配置引用 `SKILL.md`

---

## 💡 快速开始与使用命令

安装完成或进入本目录后，在对话框内直接输入触发命令：

```
/bank-statement-reconciliation-skill 帮我提取 ./pages 目录下的所有流水图片，并校验平账生成 Excel 报告
```

或通过自然语言对话直接激活：
> *“请帮我核对这份农业银行对账单，注意保持零微调，如果不平账请记入 Sheet 3 待人工核确。”*

---

## 📁 目录结构与模块划分

```text
bank-statement-reconciliation-skill/
├── SKILL.md                          # 主触发引导文件（<500行，内建工具自适应与标准流程）
├── README.md                         # 本文档
├── install.sh                        # 跨平台自动安装与注册脚本
├── references/                       # 模块化规范细则（供 Agent 按需载入）
│   ├── reconciliation-sop.md         # 详细 SOP 规范（红线解释、Sheet 3 闭环）
│   ├── driver-matrix.md              # 环境自适应驱动与多大模型寻址矩阵
│   └── cleaning-rules.md             # 数据清洗与去噪（全半角空格全量清除、印章截离）
├── scripts/                          # 高可靠实体可执行脚本（开箱即跑）
│   ├── reconcile_and_report.py       # 核心去噪、借贷校验公式验算与 3-Sheet Excel 生成引擎
│   ├── run_pipeline.py               # 自动化调度流程脚本
│   └── run_evals.py                  # 测试评测运行器
├── assets/                           # JSON 契约模板
│   └── field_schema.json             # 标准提取字段契约
└── evals/                            # 评测用例集与指标
    ├── reconciliation.eval.md        # 质量指标指南
    └── golden/                       # 3 个核心形态黄金测试用例
```

---

## 🛡️ 开源协议 (`License`)

本项目遵循 [MIT License](LICENSE) 授权。欢迎在严守“零微调与真实数据追溯”准则的前提下集成与二次开发。
