#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Automation Pipeline Orchestrator for Bank Statement Reconciliation.
协调从 OCR 切分、多模态直接对齐、清洗去噪到终极平账报表生成的主流程入口。
"""

import os
import sys
import argparse
import subprocess
import logging
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [Pipeline Engine] [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S"
)
logger = logging.getLogger("PipelineOrchestrator")


def detect_active_llm_sdk_mode() -> str:
    """
    自动探测系统当前环境中配置的大模型 SDK 密钥与后端形态。
    为什么这么做：无界面跑批时需要无缝接入不同厂商（Gemini / Claude / OpenAI / 私有部署）的多模态接口。
    """
    if os.getenv("GEMINI_API_KEY"):
        return "google-genai (Gemini 1.5 Pro/Flash)"
    elif os.getenv("ANTHROPIC_API_KEY"):
        return "anthropic (Claude 3.5 Sonnet)"
    elif os.getenv("OPENAI_API_KEY"):
        return "openai (GPT-4o)"
    elif os.getenv("OPENAI_API_BASE"):
        return f"on-premise vLLM ({os.getenv('OPENAI_API_BASE')})"
    return "local-ocr-only (无外网多模态，降级为基础 OCR 切框)"


def main():
    parser = argparse.ArgumentParser(description="银行流水全链路自动对账跑批流程")
    parser.add_argument("--json", required=True, help="输入的结构化契约文件 (extracted_data_final.json)")
    parser.add_argument("--excel", required=True, help="导出的 Excel 目标文件路径")
    args = parser.parse_args()
    
    json_path = Path(args.json).resolve()
    excel_path = Path(args.excel).resolve()
    
    sdk_mode = detect_active_llm_sdk_mode()
    logger.info(f"成功挂载跑批引擎，当前检测到的驱动后端 SDK 模式: [{sdk_mode}]")
    
    # 调取核心引擎执行去噪、公式平账及报表生成
    engine_script = Path(__file__).parent / "reconcile_and_report.py"
    cmd = [sys.executable, str(engine_script), "--input", str(json_path), "--output", str(excel_path)]
    
    logger.info(f"启动核心计算引擎: {' '.join(cmd)}")
    result = subprocess.run(cmd, capture_output=False)
    
    if result.returncode == 0:
        logger.info("全链路对账与报表生成管道顺畅完成！")
    else:
        logger.error(f"处理发生异常，退出状态码: {result.returncode}")
        sys.exit(result.returncode)


if __name__ == "__main__":
    main()
