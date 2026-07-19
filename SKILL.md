---
name: bank-statement-reconciliation-skill
description: >-
  银行流水数据提取、多行清洗、零微调借贷平衡校验与三 Sheet Excel 审计报告生成的生产级技能。当用户需要从银行流水 PDF/PNG 中结构化提取交易明细、执行多维度借贷配平检验、定位物理坐标 (bbox) 证据链或输出报告时激活。兼容 Google Antigravity, Claude Code, OpenAI Codex, Cursor 等 17+ 平台。触发词：银行流水、对账、平账、流水提取、交易明细、余额校验、借贷平衡、OCR核对。
license: MIT
metadata:
  author: Antigravity Team
  version: 1.0.0
compatibility: >-
  Works on all platforms supporting the Agent Skills Open Standard (SKILL.md):
  Google Antigravity, Claude Code (claudecode), GitHub Copilot CLI, VS Code Copilot,
  Cursor, Windsurf, Cline, OpenAI Codex CLI, and more.
---

# /bank-statement-reconciliation-skill — 银行流水结构化提取与对账校验

本 skill 为生产级银行流水数据处理规范工程，指导并赋能智能体严格遵循**“零微调、严格保真、物理坐标追溯”**企业级红线，完成从银行流水 PDF/PNG 凭证到最终三 Sheet 审计级 Excel 报表的全流程闭环。

---

## 0. 通用智能体与跨平台开发生态自适应公约 (`Universal Agent Compatibility`)

当不同生态的 AI 智能体执行本指南时，请按以下映射表自动转译底层基础操作工具：

| 抽象操作类别 (`Abstract Operation`) | Google Antigravity 原生工具 | Claude Code (`claudecode`) | OpenAI Codex / Cursor / Aider |
| :--- | :--- | :--- | :--- |
| **安全只读文件内容 (`Read File`)** | `view_file` | `View` / `Agent` | `file_read` / `cat` / `head` |
| **精准差异代码替换 (`Diff Edit`)** | `replace_file_content` | `Edit` | `str_replace_editor` / 正则替换脚本 |
| **创建或覆盖全量文件 (`Write File`)** | `write_to_file` | `Write` | `file_write` / `cat << 'EOF'` |
| **运行终端命令行 (`Run Command`)** | `run_command` | `Bash` | `bash` / `terminal_exec` / 标准 Shell |
| **并行/后台子会话派发 (`Subagent`)** | `invoke_subagent` | `Agent` (独立子流程会话) | 多进程后台脚本 / Bash `nohup` |

### 多大模型后端与多模态读图动态寻址 (`Multi-Backend Resolution`)
1. **会话上下文直推模式 (`Context-Native Vision Mode`)**：当主智能体（如 Antigravity / Claude 3.5 Sonnet / Cursor）在交互界面中运行时，优先直接载入 PNG 切片与 JSON 进行原图视觉复查 (`Vision Recheck`)，无需消耗外部 API Key。
2. **多 SDK 后端动态寻址模式 (`Headless SDK Mode`)**：当调用后台自动化跑批脚本 (`scripts/run_pipeline.py`) 时，自动检测环境变量优先权：`GEMINI_API_KEY` $\rightarrow$ `ANTHROPIC_API_KEY` $\rightarrow$ `OPENAI_API_KEY` $\rightarrow$ 私有内网 `OPENAI_API_BASE`。

---

## 1. 核心红线与对账契约 (`Zero Tolerance for Tweaking`)

1. **绝对保真与零微调红线 (`Zero Tweaking`)**：
   - **严禁任何尾差调整、角分位凑数或配平修改！** 凭证图像上的文字和数值是唯一事实真理 (`Single Source of Truth`)。
2. **借贷公式检验与不符归因原则**：
   - 针对连续交易行，验算 $\text{Balance}_{i-1} + \text{Amount}_i == \text{Balance}_i$。若存在差额 ($\Delta \neq 0$)：
     - **情况 A：OCR 识别错误纠正 (`corrected_by_recheck`)**：对比 `bbox` 原图，确证属于识别错误（如漏读小数点、将 `3` 识成 `8`、印章污染把 `-15.00` 读作 `-415.00`），**必须精准纠回原图真实值**并在日志保留追溯记录。
     - **情况 B：原件无误或残损模糊 (`needs_review`)**：若图像核证确认识别完全正确（即原流水算术断层/物理漏打），或因红章严重盖死无法确认，**绝对禁止为了平账修改数字！** 100% 保留原值，标黄/标红转入 `Sheet 3` 提示人工复核。
3. **物理坐标追溯 (`BBox Audit Trail`)**：每一条明细与中间 JSON 必须记录归一化或像素坐标 `bounding_boxes`，实现指哪核哪。

---

## 2. 环境自适应驱动矩阵 (`Driver Selection Matrix`)

执行具体作业前，请根据硬件及网络环境动态选取适当驱动（详细配置见 `references/driver-matrix.md`）：
- **OCR 空间锚定驱动**：方案 A (`macOS Vision 原生，零显存极速`) / 方案 B (`PP-OCRv4 开源部署`) / 方案 C (`公有云轻量 OCR API`)。
- **大模型多模态感知驱动**：方案 A (`内置 Agent 交互界面直呼`) / 方案 B (`Python 后台 SDK 跑批`) / 方案 C (`内网 GPU 容器化 vLLM`)。

---

## 3. 完整标准作业流水线 (`Standard SOP Pipeline`)

### Step 1: 契约确立与规范加载
- 检查是否存在 `assets/field_schema.json` 及用户给定的参考样式；如需了解红线细节，按需读取 `references/reconciliation-sop.md`。

### Step 2: 表结构切分与多行折行聚合 (`Row-Span Clustering`)
- 以包含有效“数值/发生额/日期”的主行为物理锚点 (`anchor`)；其下方纯文本折行（如长摘要、长对方名称）在 Y 轴跨度内归属该主行，严禁跨行串列。对于“转下页”、“承前页”等过渡行，自动标记 `is_transition_row: true`。

### Step 3: 三层结构化提取与核对 (`Three-Tier Recognition`)
- **Tier 1 (`OCR + LLM -> V1`)**：通过底层 OCR 获取每个字模 `bbox`，结合 LLM 进行表头归约与局部对准，产出 `extracted_data_v1.json`。
- **Tier 2 (`Direct Vision -> V2`)**：端到端直传高清图给多模态 LLM，以全局感知捕获收支结构，产出 `extracted_data_v2.json`。
- **Tier 3 (`Arbitration & Recheck -> Final`)**：
  1. **全半角空格全量清洗**：调用内置去噪脚本对核心文本及账号字段执行 `re.sub(r"[\s　]+", "", val)`，并截离账号头部误识别的印章字（见 `references/cleaning-rules.md`）。
  2. **公式平衡自检与原图仲裁**：当 `V1` / `V2` 出入或公式不平 ($\Delta \neq 0$) 时，按 `bbox` 调切图进行原图终极核查 (`Vision Recheck`)。

### Step 4: 核心实体脚本自动化对账与报表生成
无需让 Agent 临时手写复杂 Excel 处理代码，直接在当前环境执行本项目封装好的生产级 Python 引擎：
```bash
python scripts/reconcile_and_report.py --input path/to/extracted_data_final.json --output path/to/流水汇总_终极审计版.xlsx
```

### Step 5: 三 Sheet Excel 交付要求 (`3-Sheet Delivery`)
生成的 `流水汇总_终极审计版.xlsx` 包含以下严格界面的三个 Sheet：
1. **Sheet 1 (`交易明细`)**：10 列标准化输出。
   - 状态底色：`confirmed` 绿色；`corrected_by_recheck` 浅蓝；`不符` 红色；`needs_review` 亮黄。
   - 金额正负差异化：正进深绿加粗 (`+#,##0.00`)；负出深红加粗 (`#,##0.00`)；零值灰色。
2. **Sheet 2 (`校验与纠错报告`)**：披露全流程通过率及 `[原识错读值 -> 图像确切纠正值]` 追溯链表。
3. **Sheet 3 (`待人工确认表`)**：收录所有断层、不平与存疑行，展示 `RowID` 与 `bbox`，预留 `[人工确认最终值]` 与 `[复核结论与备注]` 列，支撑“核查回填 -> 脚本反写更新”闭环。

---

## 4. 技能模块与深度指南导航

若需深入各处理步骤的底层细节或定制算法，请使用安全只读工具读取以下参考文档：
- `references/reconciliation-sop.md`：详细的三级置信度定义、触发强制复核的场景与 Sheet 3 交互闭环规范。
- `references/driver-matrix.md`：多环境驱动配置矩阵与 SDK 环境变量加载流程图。
- `references/cleaning-rules.md`：全半角空格清洗、印章文字前缀拦截函数与折行聚合边界标准。
- `assets/field_schema.json`：中间产物 `extracted_data_final.json` 的标准 JSON Schema 模板。
