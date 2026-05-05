# EMR Discrepancy Attributor

Automatically compares medical record homepage fields with electronic medical record (EMR) document content, uses a rule engine to flag suspicious inconsistencies, and LLM to generate explanations of possible discrepancy sources, outputting an attribution ledger for quality control officers to review.

## Core Features

- **Data Adapters**: Support XML/HTML/text format electronic medical records, Excel/CSV medical record homepages
- **Rule Engine**: Surgery name consistency, diagnosis code matching, timeline conflicts, informed consent associations, primary diagnosis vs. progress note consistency
- **LLM Attribution**: Call Ollama/OpenAI to generate natural language attribution explanations
- **Multiple Entry Points**: CLI queries, API interface, Excel export
- **Ledger Storage**: SQLite for storing discrepancy records and attribution results

## Tech Stack

- Python 3.10+
- FastAPI + Uvicorn
- SQLAlchemy + SQLite
- Click CLI
- Ollama / OpenAI

## Quick Start

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Configure Environment

```bash
cp .env.example .env
# Edit .env, fill in OLLAMA_BASE_URL or OPENAI_API_KEY
```

### Use CLI

```bash
# Run verification
python -m src.cli.main check --homepage data/sample_homepage.xlsx --emr-dir data/sample_emr

# Query discrepancy list
python -m src.cli.main list --patient-id P001

# Export to Excel
python -m src.cli.main export --format excel --output data/output.xlsx
```

### Start API Server

```bash
python -m src.cli.main serve
# Visit http://localhost:8000/docs to view API documentation
```

## Project Structure

```
emr-discrepancy-attributor/
├── src/
│   ├── parsers/        # EMR parsers
│   ├── adapters/       # Data adapters
│   ├── engine/         # Rule engine
│   ├── llm/            # LLM attribution generator
│   ├── storage/        # SQLite storage
│   ├── api/            # FastAPI interface
│   ├── exporters/      # Excel export
│   └── cli/            # CLI main entry
├── data/               # Sample data
├── templates/          # Template files
└── node-cli/           # Node.js CLI wrapper
```

## Configuration

The rule engine configuration is located in `config.yaml`, where rules can be enabled/disabled and thresholds adjusted as needed.

### Rule Configuration (rules)

| Rule | Description | Key Parameters |
|------|-------------|----------------|
| `surgery_consistency` | Surgery name consistency check | `strict_mode`: true=strict match, false=allow partial match |
| `diagnosis_code_match` | Diagnosis code matching check | `strict_code_match`: true=exact match, false=allow format differences |
| `timeline_conflict` | Timeline conflict check | `surgery_window_hours`: surgery date tolerance (hours) |
| `informed_consent` | Informed consent association check | `require_emergency_consent`: whether emergency surgeries also require consent |

### LLM Attribution Configuration (llm)

| Parameter | Description | Default |
|-----------|-------------|---------|
| `provider` | LLM provider | `ollama` (or `openai`) |
| `model` | Model name | `qwen2.5:7b` |
| `temperature` | Generation temperature | `0.3` |
| `max_tokens` | Max tokens | `1024` |

### Database Configuration (database)

Default uses SQLite: `sqlite:///./data/discrepancies.db`

### Environment Variables

Create a `.env` file:

```bash
# Ollama configuration
OLLAMA_BASE_URL=http://localhost:11434

# OpenAI configuration (choose one)
OPENAI_API_KEY=your_api_key_here
OPENAI_BASE_URL=https://api.openai.com/v1
```

### High-Risk Operations

The following operations are flagged as high-risk and require special attention:
- Surgery, anesthesia, intervention, radiotherapy, chemotherapy, blood transfusion

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
