# 一键复现脚本:按序执行演示流程,每段结束暂停等你截图
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$root = Split-Path -Parent $root

function Pause-Step($n) {
    Write-Host ""
    Write-Host "========== 截图点 $n 完成,请截图后按回车继续 ==========" -ForegroundColor Yellow
    Read-Host | Out-Null
}

Set-Location $root

Write-Host "=== ① 数据预处理 ===" -ForegroundColor Cyan
python -X utf8 scripts\preprocess.py
Pause-Step 1

Write-Host "=== ② 规则抽取 ===" -ForegroundColor Cyan
python -X utf8 scripts\run_rule_extract.py
Pause-Step 2

Write-Host "=== ③ 抽取评价(规则 vs LLM) ===" -ForegroundColor Cyan
python -X utf8 scripts\eval_extraction.py
Pause-Step 3

Write-Host "=== ④ 知识融合 ===" -ForegroundColor Cyan
python -X utf8 scripts\run_fusion.py llm
Pause-Step 4

Write-Host "=== ④b 图谱导入 ===" -ForegroundColor Cyan
python -X utf8 scripts\import_graph.py
Pause-Step 4b

Write-Host "=== ⑤ 图谱质量检查 ===" -ForegroundColor Cyan
python -X utf8 scripts\verify_graph.py
Pause-Step 5

Write-Host "=== ⑥ Text2Cypher 最小闭环 ===" -ForegroundColor Cyan
python -X utf8 scripts\t2c_smoke.py --question "癫痫可以做哪些检查?"
Pause-Step 6

Write-Host "=== ⑥b 交互式问答 ===" -ForegroundColor Cyan
python -X utf8 scripts\cli_qa.py --question "高血压有哪些症状?"
Pause-Step 6b

Write-Host "=== ⑦ 对比实验(约 5~10 分钟) ===" -ForegroundColor Cyan
python -X utf8 scripts\run_experiments.py
Pause-Step 7

Write-Host "复现流程结束。浏览器截图(登录界面、图查询界面)按 docs/screenshot_plan.md ⑫⑬ 操作。"
Write-Host "前提:已配置 .env(含 DeepSeek key 与 TuGraph 口令)且 TuGraph 服务已启动。"
