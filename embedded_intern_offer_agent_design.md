# 面向嵌入式实习复盘与秋招岗位分析的个人智能 Agent 系统设计方案

## 1. 项目背景

在嵌入式方向的实习和秋招准备过程中，个人通常会遇到以下问题：

- 每日实习内容零散，难以沉淀为可复用的技术经历。
- 岗位 JD 信息量大，难以快速判断岗位核心要求。
- 简历与岗位之间的匹配关系不清晰，不知道哪些经历可以重点突出。
- 面试前临时整理项目和技术问题，效率低且表达不稳定。
- 嵌入式技术栈覆盖面广，难以系统化管理个人技能成长路径。

因此，本方案设计一套面向嵌入式领域的个人智能 Agent 系统，用于支持实习日志结构化整理、岗位 JD 语义分析、技能匹配度评估与面试素材自动生成，提高求职信息管理与技术经历沉淀效率。

## 2. 系统定位

系统名称建议为：

```text
Intern2Offer Agent
```

该系统定位为一个本地优先的个人求职智能助手，面向嵌入式软件、嵌入式 Linux、MCU、RTOS、车载、机器人、IoT 等相关方向。

系统核心目标：

- 将每日实习日志转化为结构化技术资产。
- 每日发现并更新嵌入式相关校招岗位，包括提前批、正式秋招和春招。
- 从岗位 JD 中自动提取嵌入式技能要求。
- 根据个人日志、项目经历和技能清单评估岗位匹配度。
- 自动生成简历 bullet、STAR 面试故事、项目介绍和技术问答。
- 帮助用户持续沉淀秋招材料，而不是临近面试时临时整理。

## 3. 核心功能

### 3.1 实习日志结构化整理

用户每天输入自然语言日志，例如：

```text
今天调了 STM32 的 UART DMA 接收，遇到空闲中断触发不稳定的问题，后来发现是 HAL 库里中断标志清除顺序不对，改了处理逻辑后接收正常。
```

系统自动整理为：

```json
{
  "date": "2026-05-25",
  "task": "调试 STM32 UART DMA 接收",
  "domain": "嵌入式驱动开发",
  "skills": ["STM32", "UART", "DMA", "中断", "HAL库"],
  "problem": "空闲中断触发不稳定",
  "solution": "调整中断标志清除顺序和接收处理逻辑",
  "result": "DMA 接收恢复正常",
  "interview_value": "可作为驱动调试、问题定位、外设通信经验素材",
  "resume_bullet_candidate": "调试并优化 STM32 UART DMA 接收流程，定位空闲中断异常问题并修复中断处理逻辑，提升串口通信稳定性。"
}
```

该功能需要完成：

- 技术关键词提取。
- 问题、方案、结果拆解。
- 面试价值判断。
- 简历候选语句生成。
- 日志质量反馈。

如果日志信息不足，系统应提示用户补充，例如：

- 是否有量化结果？
- 是否影响了系统稳定性？
- 是否涉及具体模块、协议或工具？
- 是否可以抽象成一次完整的问题定位过程？

### 3.2 岗位 JD 语义分析

用户粘贴岗位 JD 后，系统自动输出：

- 岗位方向判断。
- 必备技能。
- 加分技能。
- 岗位职责拆解。
- 隐含能力要求。
- 高频面试点。
- 简历关键词。
- 岗位难度。
- 准备优先级。

嵌入式 JD 重点识别以下技术域：

```text
C/C++、数据结构、操作系统、Linux、RTOS、FreeRTOS、Zephyr、
STM32、ARM Cortex-M、ESP32、RISC-V、SoC、BSP、Bootloader、
UART、SPI、I2C、CAN、Ethernet、USB、BLE、Wi-Fi、
中断、DMA、定时器、ADC、PWM、低功耗、传感器、
Linux 驱动、设备树、内核模块、字符设备、I2C/SPI 驱动、
GDB、JTAG、SWD、逻辑分析仪、示波器、Git、CMake、Makefile。
```

### 3.3 嵌入式校招岗位发现与每日更新

系统增加岗位发现功能，用于每天更新嵌入式方向的校招新岗位，覆盖：

- 提前批。
- 正式秋招。
- 春招。
- 日常实习转正岗位。
- 嵌入式软件、嵌入式 Linux、MCU、RTOS、车载、机器人、IoT、智能硬件等相关方向。

岗位发现模块的目标不是替代所有招聘平台，而是为用户建立一个可持续维护的个人岗位情报库。

每日更新内容包括：

- 新增岗位。
- 岗位 JD 变更。
- 投递截止日期变化。
- 岗位状态变化。
- 与个人技能匹配度较高的岗位。
- 值得优先投递的岗位。

岗位来源建议分为四类：

```text
官方来源：
- 企业校招官网
- 企业招聘公众号
- 企业招聘开放 API 或公开 JSON 接口

招聘社区：
- 牛客校招板块
- 应届生求职网
- 高校就业信息网
- 目标企业宣讲会信息

通用招聘平台：
- BOSS 直聘
- 智联招聘
- 猎聘
- 前程无忧

人工补充：
- 用户手动粘贴 JD
- 用户手动导入链接
- 浏览器插件采集岗位页面
```

第一版建议采用“手动导入 + 半自动更新”的方式：

- 支持手动粘贴岗位 JD。
- 支持手动保存岗位链接。
- 支持配置企业校招官网链接。
- 支持每天提醒用户检查重点企业。
- 对允许访问的公开页面做轻量解析。

后续增强版再引入定时任务和自动采集：

- 每天固定时间扫描配置的岗位源。
- 自动识别嵌入式相关岗位。
- 自动过滤非校招、社招和不相关岗位。
- 自动去重。
- 自动标记招聘批次。
- 自动生成每日岗位简报。

岗位筛选关键词建议：

```text
岗位方向关键词：
- 嵌入式
- 嵌入式软件
- 嵌入式 Linux
- 单片机
- MCU
- STM32
- ARM
- RISC-V
- 驱动开发
- BSP
- RTOS
- FreeRTOS
- 车载软件
- 智能硬件
- 物联网
- 机器人
- 控制算法
- 硬件测试
- 固件开发

校招批次关键词：
- 2027 届
- 应届生
- 校园招聘
- 校招
- 提前批
- 秋招
- 春招
- 实习转正
```

岗位记录输出示例：

```json
{
  "company": "某智能硬件公司",
  "position": "嵌入式软件工程师",
  "batch": "秋招正式批",
  "city": ["深圳", "上海"],
  "degree": "本科及以上",
  "source": "企业校招官网",
  "source_url": "https://example.com/campus/jobs/embedded",
  "first_seen_date": "2026-05-25",
  "deadline": "2026-08-31",
  "domain": "MCU / RTOS / 物联网",
  "required_skills": ["C", "STM32", "FreeRTOS", "UART", "SPI", "I2C"],
  "match_score": 82,
  "status": "new",
  "priority": "high"
}
```

每日岗位简报示例：

```text
今日新增嵌入式校招岗位：8 个

高优先级岗位：
- 某智能硬件公司 - 嵌入式软件工程师 - 深圳 - 秋招正式批 - 匹配度 82
- 某机器人公司 - 嵌入式 Linux 工程师 - 上海 - 提前批 - 匹配度 76

建议今日处理：
- 优先投递匹配度高于 75 的岗位。
- 为 FreeRTOS、Linux 驱动相关岗位补充项目证据。
- 检查 2 个岗位的截止日期。
```

### 3.4 技能匹配度评估

系统根据岗位 JD、实习日志、项目经历和技能清单，生成岗位匹配度报告。

建议评分公式：

```text
总分 = 35% 硬技能匹配
     + 25% 领域经验匹配
     + 20% 项目/实习证据强度
     + 10% 工具链匹配
     + 10% 表达与成长潜力
```

每项技能分为：

- 强匹配：日志或项目中有明确证据。
- 弱匹配：有相近经验，但不完全对应。
- 缺口：当前材料中没有证据。

示例输出：

```text
岗位：嵌入式软件实习生
匹配度：78/100

强匹配：
- C 语言：多条日志涉及底层调试和外设驱动。
- UART/SPI/I2C：有外设通信调试经历。
- STM32：有 DMA、中断、HAL 库问题定位记录。

弱匹配：
- FreeRTOS：日志中暂未出现任务调度、信号量、消息队列等证据。
- 低功耗：暂无明确项目材料。

建议补强：
- 整理一个 FreeRTOS 小项目。
- 补充一次“中断 + DMA + 环形缓冲区”的完整技术复盘。
- 准备 Linux 驱动基础问答。
```

### 3.5 面试素材自动生成

系统根据日志和岗位 JD 自动生成：

- 自我介绍。
- 项目介绍。
- STAR 面试故事。
- 简历 bullet。
- 高频技术问答。
- 面试追问链路。
- 针对具体岗位的匹配说明。

STAR 示例：

```text
面试故事主题：一次嵌入式通信稳定性问题定位

S：项目中使用 STM32 通过 UART DMA 接收外设数据。
T：需要解决接收过程中偶发丢包和空闲中断异常的问题。
A：我先通过日志和断点确认中断触发时序，再检查 HAL 库中 DMA 接收和 IDLE 标志清除逻辑，最后调整中断处理顺序并重新验证。
R：修复后串口接收稳定，后续可以扩展为环形缓冲区方案。
```

### 3.6 周期复盘

每日复盘：

- 整理当天日志。
- 提取新增技能点。
- 判断是否有面试价值。
- 生成简历候选语句。

每周复盘：

- 汇总本周任务。
- 统计技能出现频率。
- 发现重复问题。
- 生成下周补强建议。

每月复盘：

- 汇总项目经历。
- 更新技能画像。
- 生成阶段性简历素材。
- 输出秋招准备路线。

## 4. 系统架构

系统整体分为五层：

```text
输入层
  - 实习日志
  - 岗位 JD
  - 岗位链接
  - 岗位信息源
  - 个人简历
  - 项目经历
  - 技能清单

结构化处理层
  - 日志结构化
  - JD 结构化
  - 岗位采集与去重
  - 技能标签抽取
  - 证据归档

知识库层
  - SQLite 结构化数据库
  - Chroma / FAISS 向量库
  - 技能词典
  - 岗位库
  - 面试素材库

Agent 分析层
  - InternLogAgent
  - JDAnalysisAgent
  - JobDiscoveryAgent
  - SkillMatchAgent
  - InterviewMaterialAgent
  - ReviewAgent

展示与导出层
  - Web 页面
  - Markdown 导出
  - PDF 导出
  - 简历素材导出
```

## 5. Agent 设计

### 5.1 InternLogAgent

职责：

- 解析每日实习日志。
- 提取任务、问题、解决方案、结果。
- 标记涉及的嵌入式技能。
- 判断日志是否具备面试价值。
- 生成简历候选 bullet。

输入：

```text
自然语言实习日志
```

输出：

```json
{
  "task": "",
  "domain": "",
  "skills": [],
  "problem": "",
  "solution": "",
  "result": "",
  "interview_value": "",
  "resume_bullet_candidate": "",
  "missing_info_questions": []
}
```

### 5.2 JDAnalysisAgent

职责：

- 分析岗位 JD。
- 提取岗位方向。
- 拆分必备技能和加分技能。
- 识别岗位隐含要求。
- 生成面试准备重点。

输出：

```json
{
  "position_domain": "",
  "required_skills": [],
  "bonus_skills": [],
  "responsibilities": [],
  "hidden_requirements": [],
  "interview_topics": [],
  "resume_keywords": [],
  "difficulty": "",
  "preparation_priority": []
}
```

### 5.3 JobDiscoveryAgent

职责：

- 管理岗位信息源。
- 每日发现嵌入式相关校招岗位。
- 识别招聘批次，包括提前批、秋招正式批和春招。
- 过滤非嵌入式、非校招和重复岗位。
- 调用 JDAnalysisAgent 对新岗位进行结构化分析。
- 调用 SkillMatchAgent 对新岗位进行初步匹配评分。
- 生成每日岗位简报。

输入：

```text
岗位源配置、岗位链接、用户手动粘贴的岗位文本
```

输出：

```json
{
  "new_jobs": [],
  "updated_jobs": [],
  "expired_jobs": [],
  "high_priority_jobs": [],
  "daily_summary": "",
  "recommended_actions": []
}
```

岗位优先级建议规则：

```text
高优先级：
- 嵌入式相关度高
- 匹配度 >= 75
- 城市和学历要求符合
- 截止日期较近
- 属于目标公司或目标方向

中优先级：
- 嵌入式相关度中等
- 匹配度 60 到 75
- 存在 1 到 2 个主要技能缺口

低优先级：
- 岗位方向偏硬件、测试或非嵌入式
- 匹配度低于 60
- 城市、学历、届别明显不符合
```

### 5.4 SkillMatchAgent

职责：

- 将 JD 技能要求与个人经历进行匹配。
- 从日志和项目中检索证据。
- 计算岗位匹配度。
- 输出强匹配、弱匹配和能力缺口。
- 给出补强计划。

输出：

```json
{
  "score": 0,
  "strong_matches": [],
  "weak_matches": [],
  "gaps": [],
  "evidence": [],
  "action_plan": []
}
```

### 5.5 InterviewMaterialAgent

职责：

- 根据岗位 JD 和个人经历生成面试素材。
- 生成 STAR 故事。
- 生成项目介绍。
- 生成简历 bullet。
- 生成技术问答和追问链。

输出类型：

- `self_intro`
- `project_intro`
- `star_story`
- `resume_bullet`
- `technical_qa`
- `follow_up_questions`

### 5.6 ReviewAgent

职责：

- 生成日复盘、周复盘和月复盘。
- 总结新增技能。
- 发现薄弱环节。
- 形成阶段性成长记录。
- 输出下一阶段学习建议。

## 6. 数据模型设计

### 6.1 intern_logs

```text
id
date
raw_text
task
problem
solution
result
skills
domain
interview_value
resume_bullet
created_at
```

### 6.2 job_descriptions

```text
id
company
position
raw_jd
domain
required_skills
bonus_skills
responsibilities
interview_topics
difficulty
created_at
```

### 6.3 job_sources

```text
id
name
source_type
base_url
enabled
fetch_mode
last_checked_at
notes
created_at
```

字段说明：

- `source_type`：official_site、community、recruit_platform、manual、browser_extension。
- `fetch_mode`：manual、semi_auto、scheduled。
- `enabled`：是否启用每日检查。

### 6.4 job_posts

```text
id
company
position
batch
city
degree
source_id
source_url
raw_text
domain
required_skills
bonus_skills
deadline
first_seen_at
last_seen_at
status
priority
match_score
content_hash
created_at
updated_at
```

字段说明：

- `batch`：提前批、秋招正式批、春招、日常实习、实习转正。
- `status`：new、updated、saved、applied、interviewing、rejected、expired、ignored。
- `content_hash`：用于岗位去重和 JD 变更检测。

### 6.5 job_daily_reports

```text
id
report_date
new_job_count
updated_job_count
expired_job_count
high_priority_jobs
summary
recommended_actions
created_at
```

### 6.6 skills

```text
id
name
category
aliases
level
evidence_count
```

### 6.7 evidence

```text
id
skill_name
source_type
source_id
evidence_text
strength
created_at
```

### 6.8 match_reports

```text
id
jd_id
score
strong_matches
weak_matches
gaps
action_plan
created_at
```

### 6.9 interview_materials

```text
id
source_ids
material_type
content
target_position
created_at
```

## 7. 嵌入式技能体系

建议预置如下技能分类：

```text
编程语言：
- C
- C++
- Python
- Shell

基础能力：
- 数据结构
- 操作系统
- 计算机网络
- 编译原理基础

MCU：
- STM32
- ESP32
- ARM Cortex-M
- RISC-V

外设接口：
- UART
- SPI
- I2C
- CAN
- USB
- ADC
- PWM

实时系统：
- FreeRTOS
- Zephyr
- 任务调度
- 信号量
- 消息队列
- 中断管理

嵌入式 Linux：
- BSP
- Bootloader
- 设备树
- Linux 驱动
- 字符设备
- 内核模块
- I2C/SPI 驱动

调试工具：
- GDB
- JTAG
- SWD
- 示波器
- 逻辑分析仪

工程工具：
- Git
- Makefile
- CMake
- 交叉编译
- CI/CD

业务方向：
- 芯片原厂
- 机器人
- 车载
- IoT
- 工业控制
- 传感器
- 通信模块
```

## 8. 技术选型

### 8.1 后端

建议使用：

- Python
- FastAPI
- SQLite
- SQLModel 或 SQLAlchemy
- Pydantic
- Chroma 或 FAISS

原因：

- Python 生态适合快速构建 Agent 系统。
- FastAPI 易于扩展接口。
- SQLite 适合个人本地数据管理。
- Pydantic 适合约束大模型结构化输出。
- 向量库可支持语义检索和证据召回。

### 8.2 前端

第一版建议：

- Streamlit

后续增强版可升级为：

- React
- Vite
- Ant Design 或 shadcn/ui

第一版优先使用 Streamlit 的原因：

- 开发速度快。
- 适合个人工具。
- 表单、表格、图表、文件导出都容易实现。

### 8.3 模型层

建议支持两类模型：

```text
云端模型：
- OpenAI-compatible API
- DeepSeek API
- Qwen API

本地模型：
- Ollama
- Qwen
- DeepSeek
- Llama
```

Embedding 模型可选择：

- 云端 embedding API。
- 本地中文向量模型。
- sentence-transformers 系列模型。

## 9. 项目目录结构

```text
intern_offer_agent/
  app/
    main.py
    config.py
    db.py
  agents/
    log_agent.py
    jd_agent.py
    job_discovery_agent.py
    match_agent.py
    interview_agent.py
    review_agent.py
  services/
    embedding_service.py
    job_source_service.py
    job_dedup_service.py
    scheduler_service.py
    llm_service.py
    skill_service.py
    export_service.py
  prompts/
    log_structuring.md
    jd_analysis.md
    job_discovery.md
    skill_match.md
    interview_material.md
  data/
    intern_offer.db
    vector_store/
  ui/
    streamlit_app.py
  tests/
    test_log_agent.py
    test_jd_agent.py
  README.md
```

## 10. 页面设计

### 10.1 每日实习日志页面

功能：

- 输入每日实习日志。
- 自动结构化。
- 展示技能标签。
- 展示面试价值判断。
- 生成简历候选 bullet。
- 保存到数据库。

### 10.2 岗位 JD 分析页面

功能：

- 粘贴岗位 JD。
- 输入公司名和岗位名。
- 自动分析岗位方向。
- 展示必备技能和加分技能。
- 展示面试重点。
- 保存岗位记录。

### 10.3 岗位发现与每日更新页面

功能：

- 配置岗位信息源。
- 手动粘贴岗位链接或 JD。
- 展示今日新增岗位。
- 展示岗位批次：提前批、秋招正式批、春招、日常实习。
- 展示岗位状态：新增、已收藏、已投递、面试中、已过期、已忽略。
- 展示岗位匹配度和优先级。
- 生成每日岗位简报。
- 支持按城市、公司、方向、技能、截止日期筛选。

第一版页面建议先实现：

- 手动新增岗位。
- 手动保存岗位链接。
- 一键分析岗位 JD。
- 一键生成匹配度。
- 每日岗位清单和 Markdown 导出。

### 10.4 匹配度报告页面

功能：

- 选择一个岗位 JD。
- 系统检索相关日志和项目经历。
- 输出匹配度分数。
- 展示强匹配、弱匹配和缺口。
- 给出补强计划。

### 10.5 面试素材库页面

功能：

- 选择目标岗位。
- 自动生成自我介绍。
- 自动生成 STAR 故事。
- 自动生成项目介绍。
- 自动生成技术问答。
- 导出 Markdown。

### 10.6 技能画像页面

功能：

- 展示技能分类。
- 展示每个技能的证据数量。
- 展示技能强弱。
- 展示近期成长趋势。
- 给出下一步补强建议。

## 11. 核心流程

### 11.1 日志沉淀流程

```text
输入自然语言日志
  -> InternLogAgent 结构化处理
  -> 提取技能标签
  -> 生成简历候选语句
  -> 保存结构化数据
  -> 写入向量库
```

### 11.2 JD 分析流程

```text
输入岗位 JD
  -> JDAnalysisAgent 分析
  -> 提取岗位方向和技能要求
  -> 保存岗位数据
  -> 写入向量库
```

### 11.3 岗位发现与每日更新流程

```text
读取岗位信息源
  -> 获取岗位页面或用户手动导入内容
  -> 识别校招批次和嵌入式相关度
  -> 岗位去重和变更检测
  -> JDAnalysisAgent 结构化分析
  -> SkillMatchAgent 初步匹配评分
  -> 保存到岗位库
  -> 生成每日岗位简报
```

### 11.4 匹配度评估流程

```text
选择目标 JD
  -> 检索相关日志和项目经历
  -> 匹配技能要求
  -> 计算评分
  -> 生成证据链
  -> 输出补强计划
```

### 11.5 面试素材生成流程

```text
选择目标 JD
  -> 召回相关日志和项目经历
  -> 生成 STAR 故事
  -> 生成项目介绍
  -> 生成技术问答
  -> 导出 Markdown
```

## 12. 实现路线

### 阶段一：MVP 版本

目标：

- 实现每日实习日志结构化。
- 保存日志数据。
- 支持 Markdown 导出。
- 搭建基础 Streamlit 页面。

功能：

- 日志输入。
- 日志结构化。
- 技能标签提取。
- 简历候选 bullet 生成。
- SQLite 数据保存。

验收标准：

- 用户可以录入每日实习日志。
- 系统可以输出结构化结果。
- 系统可以识别嵌入式技能标签。
- 系统可以生成初步简历表达。

### 阶段二：岗位发现与 JD 分析版本

目标：

- 实现岗位手动导入和岗位库。
- 支持每日嵌入式岗位清单。
- 实现岗位 JD 分析。
- 建立嵌入式技能词典。
- 支持岗位信息保存。

功能：

- 手动新增岗位。
- 保存岗位来源和岗位链接。
- 岗位批次标记，包括提前批、秋招正式批和春招。
- 嵌入式岗位关键词过滤。
- JD 输入。
- 岗位方向识别。
- 必备技能提取。
- 加分技能提取。
- 面试重点生成。

验收标准：

- 用户可以维护嵌入式岗位库。
- 系统可以标记岗位批次和岗位状态。
- 用户粘贴 JD 后，系统能拆解岗位要求。
- 系统能识别嵌入式方向。
- 系统能输出技能准备清单。

### 阶段三：岗位每日自动更新版本

目标：

- 实现岗位源配置。
- 实现每日岗位检查。
- 生成每日岗位简报。

功能：

- 配置企业校招官网、招聘社区和人工来源。
- 每天定时检查岗位源。
- 识别新增岗位、更新岗位和过期岗位。
- 自动去重。
- 自动过滤嵌入式相关岗位。
- 自动生成每日岗位简报。

验收标准：

- 系统每天可以输出嵌入式校招岗位更新清单。
- 系统可以区分提前批、正式秋招和春招。
- 系统可以对新增岗位自动进行 JD 分析和初步匹配评分。
- 系统可以提示优先投递岗位。

### 阶段四：匹配度评估版本

目标：

- 实现个人经历与 JD 的匹配分析。
- 引入向量检索。
- 输出证据链。

功能：

- 日志语义检索。
- 技能匹配评分。
- 强匹配、弱匹配和缺口分析。
- 补强计划生成。

验收标准：

- 系统可以对某个岗位生成 0 到 100 的匹配分。
- 每个匹配点都有对应证据。
- 系统能指出当前材料缺口。

### 阶段五：面试素材生成版本

目标：

- 自动生成秋招面试材料。
- 支持岗位定制化表达。

功能：

- STAR 故事生成。
- 自我介绍生成。
- 项目介绍生成。
- 技术问答生成。
- 简历 bullet 生成。
- Markdown 导出。

验收标准：

- 系统能根据一个 JD 生成完整面试准备材料。
- 生成内容能引用已有日志和项目经历。
- 输出可直接用于修改简历或准备面试。

## 13. 关键设计原则

### 13.1 AI 输出必须可追溯

匹配度报告不能只给结论，必须说明证据来源，例如：

```text
证据来源：2026-05-25 实习日志，STM32 UART DMA 调试记录。
```

### 13.2 评分不能完全依赖大模型

大模型负责理解、归纳和生成，但评分需要结合规则：

- 技能是否出现。
- 是否有项目证据。
- 是否有问题解决过程。
- 是否有量化结果。
- 是否与岗位职责直接相关。

### 13.3 日志要服务于秋招表达

每日日志不应只是流水账，而应尽量包含：

- 做了什么。
- 遇到什么问题。
- 怎么定位。
- 怎么解决。
- 结果如何。
- 体现了什么技术能力。

### 13.4 第一版不做自动爬取

招聘网站页面结构变化快，且可能有反爬限制。第一版建议采用手动粘贴 JD、保存岗位链接和配置重点企业官网的方式，降低实现复杂度。自动采集应优先选择企业公开校招页面、RSS、开放接口或用户主动授权的浏览器插件采集方式。

### 13.5 优先本地存储

实习日志、简历和岗位分析都属于个人敏感数据，第一版建议本地 SQLite 存储，不依赖云端数据库。

## 14. 第一版验收标准

第一版建议完成以下能力：

- 可以录入每日实习日志。
- 可以维护嵌入式校招岗位库。
- 可以记录岗位批次，包括提前批、正式秋招和春招。
- 可以自动识别嵌入式技能标签。
- 可以粘贴 JD 并生成岗位分析。
- 可以对某个 JD 输出 0 到 100 的匹配分。
- 每个匹配点都能引用日志证据。
- 可以生成至少三类面试素材：
  - STAR 故事
  - 简历 bullet
  - 技术问答
- 可以导出 Markdown 文件。

## 15. 后续扩展方向

后续可以继续增强：

- 接入简历文件解析。
- 支持岗位源定时采集。
- 支持岗位新增提醒。
- 支持投递截止日期提醒。
- 支持多个 JD 横向对比。
- 支持技能雷达图。
- 支持周报和月报自动生成。
- 支持面试题库积累。
- 支持岗位投递记录管理。
- 支持本地大模型离线运行。
- 支持浏览器插件采集 JD。

## 16. 总结

本系统的核心价值不是简单调用大模型生成文本，而是建立一个面向嵌入式秋招的个人知识沉淀闭环：

```text
每日实习日志
  -> 结构化技术经历
  -> 技能证据库
  -> 每日嵌入式岗位发现
  -> 岗位匹配分析
  -> 面试素材生成
  -> 简历和面试表达优化
```

建议先从 MVP 开始，优先实现“日志结构化 + 岗位库 + JD 分析 + 匹配度报告”四项能力。只要这四项跑通，后续的每日岗位自动更新、面试素材生成、技能画像和周期复盘都可以自然扩展。
