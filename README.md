# Intern2Offer Agent

面向嵌入式实习复盘与秋招岗位分析的个人智能 Agent 第一版。

第一版已实现：

- 每日实习日志结构化整理
- 嵌入式技能标签识别
- 岗位 JD 手动导入与结构化分析
- 岗位库管理，支持提前批、秋招正式批、春招等批次标记
- 技能匹配度评分与证据链
- 面试素材生成，包括自我介绍、STAR 故事、简历 bullet、技术问答
- Markdown 导出

## 运行方式

请先安装 Python 3.10 或更新版本。

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
streamlit run intern_offer_agent\ui\streamlit_app.py
```

启动后浏览器会打开本地页面。

## 数据存储

默认数据库位置：

```text
data/intern_offer.db
```

数据保存在本地 SQLite 中，不依赖云端数据库。

## 第一版使用流程

1. 在“每日实习日志”页面输入当天实习内容。
2. 系统自动提取任务、问题、方案、结果和嵌入式技能标签。
3. 在“岗位发现与 JD 分析”页面粘贴校招岗位 JD。
4. 系统自动识别岗位方向、技能要求、批次、城市和截止日期。
5. 在“匹配度报告”页面生成岗位匹配度和证据链。
6. 在“面试素材”页面生成自我介绍、STAR 故事、简历 bullet 和技术问答。
7. 在“导出”页面导出 Markdown。

## 示例日志

```text
今天调试 STM32 UART DMA 接收，遇到 IDLE 空闲中断触发不稳定的问题。通过阅读 HAL 库源码和增加串口日志，发现中断标志清除顺序不合理。调整 DMA 停止和重新开启流程后，串口接收恢复稳定。
```

## 示例 JD

```text
嵌入式软件工程师 2027 届秋招正式批，工作地点深圳。
岗位职责：负责 MCU 设备固件开发，参与 UART、SPI、I2C 外设驱动调试，完成传感器数据采集和通信模块联调。
任职要求：熟悉 C 语言，了解 STM32 或 ARM Cortex-M，掌握常见外设接口和中断、DMA 机制。
加分项：熟悉 FreeRTOS、低功耗设计、逻辑分析仪或示波器调试。
投递截止：2026-08-31。
```

## 目录结构

```text
intern_offer_agent/
  agents/
    log_agent.py
    jd_agent.py
    job_discovery_agent.py
    match_agent.py
    interview_agent.py
  services/
    export_service.py
  ui/
    streamlit_app.py
  models.py
  skill_taxonomy.py
  storage.py
  text_utils.py
```

## 后续扩展

- 接入 OpenAI-compatible API 或本地 Ollama 模型
- 增加岗位源定时采集
- 增加浏览器插件采集岗位 JD
- 增加技能雷达图和周/月复盘
- 增加简历文件解析与定向改写
