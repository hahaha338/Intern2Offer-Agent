# Intern2Offer Agent

面向嵌入式实习复盘与秋招岗位分析的个人智能 Agent 第一版。

第一版已实现：

- 每日实习日志结构化整理
- 嵌入式技能标签识别
- OpenAI-compatible API 模式，支持模型优先、规则兜底
- 岗位 JD 手动导入与结构化分析
- 岗位库管理，支持提前批、秋招正式批、春招等批次标记，以及未投递、已投递、笔试中、面试中、已发offer状态管理
- 简历上传分析与优化，支持嵌入式校招关键词诊断、优化稿生成和行动建议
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

## API 模型模式

如果要启用大模型能力，需要准备一个支持 OpenAI-compatible 接口的 API Key。

可以使用：

```text
OpenAI API
DeepSeek API
通义千问 OpenAI 兼容模式
其他兼容 /v1/chat/completions 的模型服务
```

在应用左侧边栏打开：

```text
API 模型 -> 启用 API 模型
```

填写：

```text
Base URL
API Key
模型名称
```

Base URL 推荐填写到 `/v1`，例如：

```text
https://api.example.com/v1
```

如果第三方平台文档给的是完整地址：

```text
https://api.example.com/v1/chat/completions
```

也可以直接填，系统会自动修正为实际聊天请求地址。

常见示例：

```text
阿里通义千问：
Base URL: https://dashscope.aliyuncs.com/compatible-mode/v1
模型名称: qwen-max

OpenAI:
Base URL: https://api.openai.com/v1
模型名称: gpt-4o-mini

DeepSeek:
Base URL: https://api.deepseek.com
模型名称: deepseek-chat

580AI / New API 类第三方中转：
Base URL: https://cc.580ai.net/v1
模型名称: 按该平台模型列表填写
```

配置后可以先点：

```text
发送测试请求
```

这是最直接的连通性测试。`检查 API 状态` 只会访问 `/models`，有些第三方平台不支持该接口，所以它不如测试请求准确。

也可以用环境变量预填：

```powershell
$env:LLM_BASE_URL="https://dashscope.aliyuncs.com/compatible-mode/v1"
$env:LLM_API_KEY="你的 API Key"
$env:LLM_MODEL="qwen-max"
```

启用后，以下功能会优先调用 API 模型：

- 实习日志结构化
- 岗位 JD 分析
- 简历分析与优化
- 面试素材生成

如果 API Key 未填写、模型不可用、额度不足或调用失败，系统会自动回退到规则分析，不影响基础功能。

注意：ChatGPT Plus 订阅不能直接作为 API Key 使用。API 调用需要在对应平台单独创建 API Key。

## 数据存储

默认数据库位置：

```text
data/intern_offer.db
```

数据保存在本地 SQLite 中，不依赖云端数据库。

## 简历上传

“简历分析与优化”页面支持上传：

```text
txt / md / pdf / docx
```

其中 txt、md 直接解析；pdf 依赖 `pypdf`；docx 依赖 `python-docx`。如果解析失败，可以先把简历另存为 txt 或 md 再上传。

## 第一版使用流程

1. 在“每日实习日志”页面输入当天实习内容。
2. 系统自动提取任务、问题、方案、结果和嵌入式技能标签。
3. 在“岗位发现与 JD 分析”页面粘贴校招岗位 JD。
4. 系统自动识别岗位方向、技能要求、批次、城市和截止日期。
5. 在“简历分析与优化”页面上传简历，并可粘贴目标 JD 生成优化建议和改写稿。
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
    resume_agent.py
    interview_agent.py
  services/
    export_service.py
    resume_parser.py
  ui/
    streamlit_app.py
  models.py
  skill_taxonomy.py
  storage.py
  text_utils.py
```

## 后续扩展

- 增加更多模型服务预设
- 增加岗位源定时采集
- 增加浏览器插件采集岗位 JD
- 增加技能雷达图和周/月复盘
- 增加简历文件解析与定向改写
