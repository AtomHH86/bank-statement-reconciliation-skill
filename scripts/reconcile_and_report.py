#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Bank Statement Reconciliation and 3-Sheet Excel Audit Report Generator Engine.
遵循企业级规范：“零微调 (`Zero Tweaking`)”、“绝对保真 (`Single Source of Truth`)”与“物理坐标追溯 (`BBox Audit Trail`)”。
"""

import sys
import json
import re
import argparse
import logging
from pathlib import Path
from decimal import Decimal, InvalidOperation
from typing import List, Dict, Any, Tuple, Optional

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter
except ImportError:
    logging.basicConfig(level=logging.ERROR)
    logging.error("缺少核心依赖库 openpyxl。请运行: pip install openpyxl")
    sys.exit(1)

# 配置低基数标准化中文日志输出
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("BankReconcileEngine")


def normalize_internal_whitespace(text_value: str) -> str:
    """
    全量清除字符串中所有的全角、半角空格与制表符。
    为什么这么做：消除银行凭证“两端对齐”排版或 OCR 字模间隙产生的空格，防止后续计算与透视表破碎。
    """
    if not text_value or not isinstance(text_value, str):
        return text_value if text_value is not None else ""
    return re.sub(r"[\s\u3000]+", "", text_value.strip())


def strip_account_prefix_noise(account_str: str) -> str:
    """
    截离账号首部吸入的非数字字符（如业务公章压盖误认的‘恨’、‘行’等汉字）。
    为什么这么做：红章压盖在账号前方时，OCR 常将边框文字串读为卡号前缀，截取首个数字开始的子串即可精准还原纯净账号。
    """
    if not account_str:
        return ""
    clean_val = normalize_internal_whitespace(account_str)
    match = re.search(r"\d", clean_val)
    if match:
        return clean_val[match.start():]
    return clean_val


def parse_decimal_safe(val_str: Any) -> Optional[Decimal]:
    """
    安全将数值字符串解析为 Decimal，避免浮点数精度丢失。
    为什么这么做：金融对账对 0.01 元的差额敏感，不能使用 float 进行公式运算。
    """
    if val_str is None:
        return None
    clean_str = normalize_internal_whitespace(str(val_str))
    # 移除千分位逗号与人民币符号
    clean_str = clean_str.replace(",", "").replace("¥", "").replace("￥", "")
    if not clean_str:
        return None
    try:
        return Decimal(clean_str)
    except (InvalidOperation, ValueError):
        return None


def clean_row_data(row: Dict[str, Any]) -> Dict[str, Any]:
    """
    对交易单行记录的字段执行标准化清洗（去噪、去内部空格）。
    为什么这么做：确保进入公式自检和报表输出的每个栏位整洁一致。
    """
    fields = row.get("fields", {})
    cleaned_fields = {}
    target_text_fields = ["日期", "摘要", "日志号", "交易金额", "余额", "对方名称", "渠道"]
    
    for k, v in fields.items():
        if k in target_text_fields:
            cleaned_fields[k] = normalize_internal_whitespace(str(v)) if v is not None else ""
        elif k == "交易对手账号":
            cleaned_fields[k] = strip_account_prefix_noise(str(v)) if v is not None else ""
        else:
            cleaned_fields[k] = v
            
    row["fields"] = cleaned_fields
    return row


def verify_balance_continuity(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    连续行借贷公式对齐与零微调红线验算引擎。
    公式：Delta = Balance(i-1) + Amount(i) - Balance(i)
    为什么这么做：严格验证每笔发生额与上下期余额的算术连贯性，对任何 0.01 元出入进行归因。
    """
    last_valid_balance = None
    last_valid_row_id = None
    
    for i, row in enumerate(rows):
        # 如果是承前页/转下页过渡行，隔离跳过，不计入发生额
        if row.get("is_transition_row", False):
            continue
            
        fields = row.get("fields", {})
        amt_val = parse_decimal_safe(fields.get("交易金额"))
        bal_val = parse_decimal_safe(fields.get("余额"))
        
        status_info = row.setdefault("confidence_status", {})
        current_status = status_info.get("overall_status", "confirmed")
        
        # 首行或首个有效余额行
        if last_valid_balance is None:
            if bal_val is not None:
                last_valid_balance = bal_val
                last_valid_row_id = row.get("row_id", f"Row-{i}")
            continue
            
        # 能够完整提取当前发生额与期末余额
        if amt_val is not None and bal_val is not None:
            expected_bal = last_valid_balance + amt_val
            diff = bal_val - expected_bal
            
            # 判断是否完全平衡
            if diff == Decimal("0.00"):
                # 如果此前已具备 OCR 看图纠正是 corrected_by_recheck，则维持；否则设为 confirmed
                if current_status != "corrected_by_recheck":
                    status_info["overall_status"] = "confirmed"
            else:
                # 出现差额！严格执行“零微调”红线，绝不修改原始读数
                # 若还未被确认为看图纠正历史，直接降级为 needs_review，并记录出入原因
                if current_status != "corrected_by_recheck":
                    status_info["overall_status"] = "needs_review"
                    row["_audit_mismatch_reason"] = (
                        f"连续行借贷不平: 上期余额({last_valid_row_id})[{last_valid_balance:,.2f}] "
                        f"+ 本次发生额[{amt_val:,.2f}] = 预期[{expected_bal:,.2f}]，"
                        f"但凭证读数为[{bal_val:,.2f}]，差额[{diff:,.2f}]。疑似物理缺页或原件漏打。"
                    )
            last_valid_balance = bal_val
            last_valid_row_id = row.get("row_id", f"Row-{i}")
        else:
            # 数值解析失败或严重残损
            status_info["overall_status"] = "needs_review"
            row["_audit_mismatch_reason"] = "交易金额或余额无法解析为合法数字，局部可能重叠残损。"
            if bal_val is not None:
                last_valid_balance = bal_val
                last_valid_row_id = row.get("row_id", f"Row-{i}")
                
    return rows


def build_three_sheet_excel_report(rows: List[Dict[str, Any]], output_path: Path, doc_info: Dict[str, Any]) -> None:
    """
    渲染并生成三 Sheet 审计级 Excel 报表。
    为什么这么做：严格落实 Master SOP 终验标准，分别呈现底色状态明细、纠错证据透视与待确认人机闭环清单。
    """
    wb = openpyxl.Workbook()
    
    # 定义标准样式
    font_title = Font(name="Microsoft YaHei", size=14, bold=True, color="FFFFFF")
    font_header = Font(name="Microsoft YaHei", size=11, bold=True, color="FFFFFF")
    font_body = Font(name="Microsoft YaHei", size=10)
    font_bold = Font(name="Microsoft YaHei", size=10, bold=True)
    
    # 颜色区分
    fill_header = PatternFill(start_color="1F4E78", end_color="1F4E78", fill_type="solid")
    fill_sheet3_header = PatternFill(start_color="C00000", end_color="C00000", fill_type="solid")
    
    # 状态行高亮底色
    fill_confirmed = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")  # 绿色
    fill_corrected = PatternFill(start_color="DDEBF7", end_color="DDEBF7", fill_type="solid")  # 浅蓝
    fill_needs_rev = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")  # 亮黄
    fill_mismatch = PatternFill(start_color="FCE4D6", end_color="FCE4D6", fill_type="solid")   # 浅红
    
    # 正负金额字体表现
    font_pos_amt = Font(name="Microsoft YaHei", size=10, bold=True, color="006600") # 深绿
    font_neg_amt = Font(name="Microsoft YaHei", size=10, bold=True, color="990000") # 深红
    font_zero_amt = Font(name="Microsoft YaHei", size=10, color="808080")           # 灰色
    
    thin_border = Border(
        left=Side(style="thin", color="D9D9D9"), right=Side(style="thin", color="D9D9D9"),
        top=Side(style="thin", color="D9D9D9"), bottom=Side(style="thin", color="D9D9D9")
    )
    
    # =========================================================================
    # Sheet 1: 交易明细 (Transaction Details)
    # =========================================================================
    ws1 = wb.active
    ws1.title = "交易明细"
    ws1.views.sheetView[0].showGridLines = True
    
    headers_s1 = [
        "定位索引(RowID)", "凭证与页码", "日期", "摘要", "日志号", 
        "交易金额", "余额", "交易对手账号", "对方名称", "渠道", "置信度状态"
    ]
    ws1.append(headers_s1)
    for col_idx in range(1, len(headers_s1) + 1):
        cell = ws1.cell(row=1, column=col_idx)
        cell.font = font_header
        cell.fill = fill_header
        cell.alignment = Alignment(horizontal="center", vertical="center")
    ws1.row_dimensions[1].height = 24
    
    for row_data in rows:
        if row_data.get("is_transition_row", False):
            continue
        fields = row_data.get("fields", {})
        status = row_data.get("confidence_status", {}).get("overall_status", "confirmed")
        
        row_id = row_data.get("row_id", "")
        page_num = doc_info.get("page_number", row_data.get("page_number", ""))
        img_name = doc_info.get("image_filename", f"page_{page_num}.png")
        
        amt_dec = parse_decimal_safe(fields.get("交易金额"))
        bal_dec = parse_decimal_safe(fields.get("余额"))
        
        row_cells = [
            row_id, f"{img_name} (P{page_num})", fields.get("日期", ""), fields.get("摘要", ""),
            fields.get("日志号", ""), amt_dec if amt_dec is not None else fields.get("交易金额", ""),
            bal_dec if bal_dec is not None else fields.get("余额", ""),
            fields.get("交易对手账号", ""), fields.get("对方名称", ""), fields.get("渠道", ""), status
        ]
        ws1.append(row_cells)
        curr_row = ws1.max_row
        
        # 为行绑定底色与样式
        row_fill = fill_confirmed
        if status == "corrected_by_recheck":
            row_fill = fill_corrected
        elif status == "needs_review":
            row_fill = fill_needs_rev
            if "_audit_mismatch_reason" in row_data:
                row_fill = fill_mismatch
                
        for col_idx in range(1, len(row_cells) + 1):
            cell = ws1.cell(row=curr_row, column=col_idx)
            cell.font = font_body
            cell.fill = row_fill
            cell.border = thin_border
            
            # 金额列格式化与正负颜色
            if col_idx == 6:
                if amt_dec is not None:
                    if amt_dec > 0:
                        cell.font = font_pos_amt
                        cell.number_format = '+#,##0.00'
                    elif amt_dec < 0:
                        cell.font = font_neg_amt
                        cell.number_format = '#,##0.00'
                    else:
                        cell.font = font_zero_amt
                        cell.number_format = '0.00'
                    cell.alignment = Alignment(horizontal="right")
            elif col_idx == 7:
                if bal_dec is not None:
                    cell.number_format = '#,##0.00'
                    cell.alignment = Alignment(horizontal="right")
                    
    # =========================================================================
    # Sheet 2: 校验与纠错报告 (Audit & Correction Report)
    # =========================================================================
    ws2 = wb.create_sheet(title="校验与纠错报告")
    ws2.views.sheetView[0].showGridLines = True
    
    total_count = len([r for r in rows if not r.get("is_transition_row", False)])
    confirmed_count = len([r for r in rows if r.get("confidence_status", {}).get("overall_status") == "confirmed"])
    corrected_count = len([r for r in rows if r.get("confidence_status", {}).get("overall_status") == "corrected_by_recheck"])
    review_count = len([r for r in rows if r.get("confidence_status", {}).get("overall_status") == "needs_review"])
    pass_rate = (confirmed_count + corrected_count) / total_count * 100 if total_count > 0 else 100.0
    
    ws2.append(["总体数据提取与校验统计"])
    ws2.cell(row=1, column=1).font = font_title
    ws2.cell(row=1, column=1).fill = fill_header
    ws2.merge_cells("A1:D1")
    
    summary_data = [
        ("总交易行数", total_count),
        ("首轮且持续确证无误 (confirmed)", confirmed_count),
        ("二次看图复正凭证真值 (corrected_by_recheck)", corrected_count),
        ("原图疑点/物理断层转复核 (needs_review)", review_count),
        ("整体有效平衡通过率", f"{pass_rate:.2f}%")
    ]
    for k, v in summary_data:
        ws2.append([k, v])
        ws2.cell(row=ws2.max_row, column=1).font = font_bold
        ws2.cell(row=ws2.max_row, column=2).font = font_body
        
    ws2.append([])
    ws2.append(["[原错识别值 -> 凭证真实值] 原图视觉核正追溯链日志"])
    ws2.cell(row=8, column=1).font = Font(name="Microsoft YaHei", size=12, bold=True, color="1F4E78")
    
    headers_s2 = ["定位索引(RowID)", "修正栏位", "OCR原始识别错读值", "凭证图像真实纠正值", "复查纠偏原因追溯证据"]
    ws2.append(headers_s2)
    for col_idx in range(1, len(headers_s2) + 1):
        cell = ws2.cell(row=9, column=col_idx)
        cell.font = font_header
        cell.fill = fill_header
        
    for row_data in rows:
        history = row_data.get("correction_history", [])
        for item in history:
            ws2.append([
                row_data.get("row_id", ""), item.get("field", ""),
                item.get("original_text", ""), item.get("corrected_text", ""),
                item.get("reason", "视觉 Recheck 对准原图确切数值")
            ])
            for c in range(1, 6):
                ws2.cell(row=ws2.max_row, column=c).font = font_body
                ws2.cell(row=ws2.max_row, column=c).border = thin_border
                
    # =========================================================================
    # Sheet 3: 待人工确认表 (Pending Review & Interactive Closure)
    # =========================================================================
    ws3 = wb.create_sheet(title="待人工确认表")
    ws3.views.sheetView[0].showGridLines = True
    
    headers_s3 = [
        "定位索引(RowID)", "凭证文件名与页码", "物理坐标 (bbox)", "存疑栏位名称", 
        "当前提取读数", "不符与存疑原因分析", "建议复查要领", "[人工确认最终值]", "[复核结论与备注]"
    ]
    ws3.append(headers_s3)
    for col_idx in range(1, len(headers_s3) + 1):
        cell = ws3.cell(row=1, column=col_idx)
        cell.font = font_header
        cell.fill = fill_sheet3_header
        cell.alignment = Alignment(horizontal="center", vertical="center")
    ws3.row_dimensions[1].height = 24
    
    review_rows = [r for r in rows if r.get("confidence_status", {}).get("overall_status") == "needs_review" or "_audit_mismatch_reason" in r]
    for row_data in review_rows:
        row_id = row_data.get("row_id", "")
        page_num = doc_info.get("page_number", row_data.get("page_number", ""))
        img_name = doc_info.get("image_filename", f"page_{page_num}.png")
        bboxes = row_data.get("bounding_boxes", {})
        fields = row_data.get("fields", {})
        
        reason = row_data.get("_audit_mismatch_reason", "多版本比对差异或红章严重遮挡，无法直接自动确认。")
        bbox_str = json.dumps(bboxes.get("交易金额") or bboxes.get("余额") or [0, 0, 0, 0])
        
        ws3.append([
            row_id, f"{img_name} (P{page_num})", bbox_str, "交易金额/余额/对方名称",
            f"金额:{fields.get('交易金额')} | 余额:{fields.get('余额')}", reason,
            "请直接在凭证原图中圈划核对该行物理连贯性或调取原始附件。", "", ""
        ])
        curr_row = ws3.max_row
        for col_idx in range(1, len(headers_s3) + 1):
            cell = ws3.cell(row=curr_row, column=col_idx)
            cell.font = font_body
            cell.border = thin_border
            if col_idx in [8, 9]:
                # 预留可填写的高亮交互单元格
                cell.fill = PatternFill(start_color="FFF2CC", end_color="FFF2CC", fill_type="solid")
                
    # =========================================================================
    # 列宽自适应调整 (`Auto-fit Column Widths`)
    # =========================================================================
    for sheet in [ws1, ws2, ws3]:
        for col in sheet.columns:
            max_len = 0
            col_letter = get_column_letter(col[0].column)
            for cell in col:
                val_str = str(cell.value or "")
                # 针对汉字双字节粗略估算宽度
                char_len = sum(2 if ord(c) > 127 else 1 for c in val_str)
                if char_len > max_len:
                    max_len = char_len
            sheet.column_dimensions[col_letter].width = min(max(max_len + 3, 12), 45)
            
    output_path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    logger.info(f"三 Sheet 审计级对账 Excel 报表已成功生成至: {output_path}")


def main():
    parser = argparse.ArgumentParser(description="银行流水清洗与零微调借贷平账校验引擎")
    parser.add_argument("--input", required=True, help="结构化 JSON 输入路径 (extracted_data_final.json)")
    parser.add_argument("--output", required=True, help="三 Sheet 报表导出路径 (.xlsx)")
    args = parser.parse_args()
    
    input_path = Path(args.input)
    output_path = Path(args.output)
    
    if not input_path.exists():
        logger.error(f"输入的 JSON 契约文件不存在: {input_path}")
        sys.exit(1)
        
    try:
        data = json.loads(input_path.read_text(encoding="utf-8"))
    except Exception as e:
        logger.error(f"数据格式解析失败: {e}")
        sys.exit(1)
        
    doc_info = data.get("document_info", {})
    rows = data.get("rows", [])
    
    logger.info(f"开始处理流水凭证: {doc_info.get('pdf_filename', '未知PDF')}，共读取到 {len(rows)} 行记录...")
    
    # 步骤 1: 单行字段去噪清洗
    cleaned_rows = [clean_row_data(r) for r in rows]
    
    # 步骤 2: 借贷公式平衡校验与红线验算
    verified_rows = verify_balance_continuity(cleaned_rows)
    
    # 步骤 3: 渲染输出三 Sheet Excel
    build_three_sheet_excel_report(verified_rows, output_path, doc_info)
    logger.info("执行完毕！全生命周期严格遵循零微调与物理追溯准则。")


if __name__ == "__main__":
    main()
