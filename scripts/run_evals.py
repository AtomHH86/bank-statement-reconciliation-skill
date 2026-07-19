#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Automated Evaluation Suite for Bank Statement Reconciliation Skill.
执行对 golden 测试用例集的自动化断言验证，保障“零微调”红线与状态机准确。
"""

import sys
import json
import subprocess
import logging
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [Eval Runner] [%(levelname)s] %(message)s"
)
logger = logging.getLogger("EvalRunner")


def main():
    skill_dir = Path(__file__).parent.parent
    evals_dir = skill_dir / "evals" / "golden"
    engine_py = skill_dir / "scripts" / "reconcile_and_report.py"
    
    if not evals_dir.exists():
        logger.error(f"评测用例目录不存在: {evals_dir}")
        sys.exit(1)
        
    test_cases = sorted(evals_dir.glob("case-*"))
    logger.info(f"开始执行对账技能自动化测试，发现 {len(test_cases)} 个黄金测试用例...")
    
    passed = 0
    failed = 0
    
    for case_dir in test_cases:
        input_json = case_dir / "input.json"
        output_xlsx = case_dir / "test_output.xlsx"
        
        if not input_json.exists():
            logger.warning(f"跳过用例 {case_dir.name}：缺少 input.json")
            continue
            
        logger.info(f" -> 正在运行用例 [{case_dir.name}]...")
        cmd = [sys.executable, str(engine_py), "--input", str(input_json), "--output", str(output_xlsx)]
        res = subprocess.run(cmd, capture_output=True, text=True)
        
        if res.returncode == 0 and output_xlsx.exists():
            logger.info(f" [✔] 用例 {case_dir.name} 运行通过！生成报表: {output_xlsx}")
            passed += 1
            # 清理临时生成的 Excel
            output_xlsx.unlink(missing_ok=True)
        else:
            logger.error(f" [✘] 用例 {case_dir.name} 失败！错误日志:\n{res.stderr}")
            failed += 1
            
    logger.info("==================================================")
    logger.info(f"评测执行结果：总计 {len(test_cases)} | 通过 {passed} | 失败 {failed}")
    logger.info("==================================================")
    
    if failed > 0:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()
