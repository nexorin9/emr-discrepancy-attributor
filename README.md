# 病历差异归因台账 (EMR Discrepancy Attributor)

自动比对病案首页字段与电子病历文书内容，规则引擎标记可疑不一致，LLM 生成差异可能来源说明，输出归因清单供质控员审核。

## 核心功能

- **数据适配**：支持 XML/HTML/文本格式电子病历，Excel/CSV 病案首页
- **规则引擎**：手术名称一致性、诊断编码匹配、时间序矛盾、知情同意书关联性、主诊断与病程记录一致性
- **LLM 归因**：调用 Ollama/OpenAI 生成自然语言归因说明
- **多入口**：CLI 查询、API 接口、Excel 导出
- **台账存储**：SQLite 存储差异记录和归因结果

## 技术栈

- Python 3.10+
- FastAPI + Uvicorn
- SQLAlchemy + SQLite
- Click CLI
- Ollama / OpenAI

## 快速开始

### 安装依赖

```bash
pip install -r requirements.txt
```

### 配置环境

```bash
cp .env.example .env
# 编辑 .env，填入 OLLAMA_BASE_URL 或 OPENAI_API_KEY
```

### 使用 CLI

```bash
# 执行核验
python -m src.cli.main check --homepage data/sample_homepage.xlsx --emr-dir data/sample_emr

# 查询差异列表
python -m src.cli.main list --patient-id P001

# 导出 Excel
python -m src.cli.main export --format excel --output data/output.xlsx
```

### 启动 API 服务

```bash
python -m src.cli.main serve
# 访问 http://localhost:8000/docs 查看 API 文档
```

## 项目结构

```
emr-discrepancy-attributor/
├── src/
│   ├── parsers/        # EMR 解析器
│   ├── adapters/       # 数据适配器
│   ├── engine/         # 规则引擎
│   ├── llm/            # LLM 归因生成器
│   ├── storage/        # SQLite 存储
│   ├── api/            # FastAPI 接口
│   ├── exporters/      # Excel 导出
│   └── cli/            # CLI 主入口
├── data/               # 示例数据
├── templates/           # 模板文件
└── node-cli/           # Node.js CLI 包装器
```

## 配置说明

规则引擎配置位于 `config.yaml`，可按需启用/禁用规则、调整阈值。

### 规则配置 (rules)

| 规则 | 说明 | 关键参数 |
|------|------|----------|
| `surgery_consistency` | 手术名称一致性检查 | `strict_mode`: true=严格匹配, false=允许部分匹配 |
| `diagnosis_code_match` | 诊断编码匹配检查 | `strict_code_match`: true=精确匹配, false=允许格式差异 |
| `timeline_conflict` | 时间序矛盾检查 | `surgery_window_hours`: 手术日期容差（小时） |
| `informed_consent` | 知情同意书关联检查 | `require_emergency_consent`: 紧急手术是否也需要 |

### LLM 归因配置 (llm)

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `provider` | LLM 提供商 | `ollama` (或 `openai`) |
| `model` | 模型名称 | `qwen2.5:7b` |
| `temperature` | 生成温度 | `0.3` |
| `max_tokens` | 最大token数 | `1024` |

### 数据库配置 (database)

默认使用 SQLite：`sqlite:///./data/discrepancies.db`

### 环境变量

创建 `.env` 文件：

```bash
# Ollama 配置
OLLAMA_BASE_URL=http://localhost:11434

# OpenAI 配置（二选一）
OPENAI_API_KEY=your_api_key_here
OPENAI_BASE_URL=https://api.openai.com/v1
```

### 高风险操作

以下操作会被标记为高风险，需特别关注：
- 手术、麻醉、介入、放疗、化疗、输血

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |