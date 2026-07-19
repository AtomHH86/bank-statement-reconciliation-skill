# 数据清洗、去噪与折行聚合核心准则 (`Data Cleaning & Row-Span Rules`)

在“第一层 OCR 锚定 (`V1`)”、“第二层感知直出 (`V2`)”与“第三层仲裁复核 (`Tier 3`)”处理流中，为保证数据连贯与避免透视表破碎，必须执行统一的数据清洗与折行聚合准则。

---

## 1. 全半角空格全量净化法则 (`Internal Whitespace Normalization`)

### 1.1 问题成因与影响
由于银行凭证常规采取“两端对齐 (`Justified Alignment`)”或字间距拉伸排版，加之 OCR 字符检测时产生的物理框间隙，常导致提取出的文本与账号卡号中间夹杂大量空格（例如：`转账 开户`、`网 上 银 行`、`6228 4804 1234 5678`）。
如果保留空格，不仅在计算或透视表聚合时产生大量伪分类，而且会导致多版本比对 (`V1 vs V2`) 出现不必要的文本伪差异。

### 1.2 刚性净化规则
在所有中间数据处理及最终输出到 Excel 之前，核心脚本对以下全量文本与数值字段必须强制执行内置的正则清洗：

```python
import re

def normalize_internal_whitespace(text_value: str) -> str:
    """
    全量清除字符串中所有的全角、半角空格与制表符。
    说明“为什么”：消除由于凭证两端对齐排版及 OCR 框缝隙带来的虚假空格，确保卡号纯净与摘要连贯。
    """
    if not text_value or not isinstance(text_value, str):
        return text_value if text_value is not None else ""
    # 匹配半角空格 \s 与全角空格 \u3000
    return re.sub(r"[\s\u3000]+", "", text_value.strip())
```

**须应用该法则的目标字段列表**：
`日期`、`摘要`、`日志号`、`交易金额`、`余额`、`交易对手账号`、`对方名称`、`渠道`。

---

## 2. 账号印章前缀非数字截离拦截 (`Account Prefix Filtering`)

### 2.1 污染场景
银行凭证上盖有的红色“业务专用章”或边框文字（如“行”、“恨”、“专”、“柜”）经常落在账号栏前方，造成 OCR 将汉字吸入卡号开头，形成类似于 `恨62284804...` 或 `行105513...` 的污染。

### 2.2 截离准则
自动调用前缀清洗逻辑，截离开头的所有非数字字符：

```python
def strip_account_prefix_noise(account_str: str) -> str:
    """
    截离账号开头的非数字字符干扰（特别是业务公章吸入的单个汉字）。
    说明“为什么”：印章压盖在卡号首位上方时，常被 OCR 串读为汉字前缀，只需定位到第一个数字字符截断即可还原真实卡号。
    """
    if not account_str:
        return ""
    clean_val = normalize_internal_whitespace(account_str)
    # 找到首个数字出现的位置
    match = re.search(r"\d", clean_val)
    if match:
        return clean_val[match.start():]
    return clean_val
```

---

## 3. 多行折行聚合契约 (`Row-Span Clustering Contract`)

对于 `摘要` 或 `对方名称` 出现跨行长文本拆分的场景，必须遵循下列空间聚合规则：
1. **主行物理锚点 (`Anchor Row`)**：每一笔交易必须有唯一的锚点主行，其判别依据是该行必须同时或其中具有准确的 `日期`、`交易金额`、`余额` 数值。
2. **纯文本附带折行 (`Continuation Line`)**：任何不带借贷金额、不带余额的纯文字行，仅根据 Y 轴坐标区间 (`bounding_boxes[1]`) 归属于上方最近的物理锚点主行。
3. **严禁越界串列**：折行拼接只允许将文本追记至主行的 `摘要` 或 `对方名称` 字段末尾，绝对严禁跨行将折行文字误当作独立的交易条目或吞并至下游锚点。
4. **过渡页隔离 (`Transition Row Isolation`)**：
   对于凭证页眉/页脚出现的“承前页”、“转下页”等总结行，自动设置 `is_transition_row: true`，且不在 Excel `Sheet 1` 中计算其发生额，保障当期实际收支求和纯粹。
