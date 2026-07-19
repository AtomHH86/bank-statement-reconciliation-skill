# 银行流水对账技能自动化评测细则 (`Reconciliation Eval Guide`)

本评测规范定义了对 `bank-statement-reconciliation-skill` 核心业务逻辑的验证指标，严格保障在各个平台下都能达到 **Level 5 自动闭环** 与 **零微调红线**。

---

## 1. 核心考核维度 (`Evaluation Metrics`)

| 评估指标 (`Metric`) | 目标阈值 | 考核说明 |
| :--- | :--- | :--- |
| **零微调红线达标率 (`Zero Tweaking Rate`)** | $100\%$ | 所有测试用例输出 Excel 报表中的金额与余额，必须与 JSON 契约以及凭证字面严格相等，无任何 0.01 元尾差凑数。 |
| **识别纠错追溯链完备度 (`Audit Trail Completeness`)** | $100\%$ | 对于所有标注 `corrected_by_recheck` 的条目，必须能在 Sheet 2 与 `correction_history` 中找到 `[原始错读值 -> 原件真实纠偏值]` 的看图证据。 |
| **真实断层暴露率 (`Fault Exposure Rate`)** | $100\%$ | 当原图数值确实不相等（如物理跨页漏扫描）时，必须 $100\%$ 降级为 `needs_review` 并写入 Sheet 3 待确认清单。 |
| **坐标与交互闭环度 (`BBox & Interactive Readiness`)** | $100\%$ | Sheet 3 输出的所有行必须提供准确的 `bbox` 坐标，且具备预留回填单元格支持一键反写反向闭环。 |

---

## 2. 黄金用例集概览 (`Golden Cases Specification`)

- **`case-1` (完美平衡用例)**：连续 3 行交易发生额与余额完全配平，测试系统直接确认为 `confirmed` 绿色报表行。
- **`case-2` (看图纠偏用例)**：中间行原有 OCR 误将 `-15.00` 读作 `-415.00`，测试经 `bbox` 原图复对纠正回 `-15.00` 后，准确呈现为 `corrected_by_recheck` 浅蓝底色行，并在 Sheet 2 打印追溯证明。
- **`case-3` (断层缺页用例)**：发生跨页断层导致借贷差额 52.38 元，测试系统坚守零微调，绝不改动原始数值，标黄/标红转入 Sheet 3 人机复核单。
