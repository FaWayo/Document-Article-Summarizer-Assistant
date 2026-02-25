# 🤖 Fawayo — RAG AI Assistant

Fawayo is a conversational AI assistant that lets you load any article (URL) or PDF
and then ask questions about it — powered by Anthropic's Claude API.

## How It Works

1. Load a source — paste a URL or upload a PDF
2. EIT reads the full content and holds it in context
3. Ask any question in the chat — EIT answers only from the document

## Features
- 🔗 Load articles from any public URL
- 📄 Load PDF documents (up to 10MB)
- 💬 Multi-turn chat with memory of previous questions
- 🧠 RAG: EIT stays grounded — only answers from the source document
- 🪵 Rotating logs (logs/eit.log)
- 🛡️ Graceful exception handling at every layer

## Prerequisites
- Python 3.11+
- An [Anthropic API Key](https://console.anthropic.com)

## Installation

### 1. Clone
\`\`\`bash
git clone https://github.com/FaWayo/Document-Article-Summarizer-Assistant.git
cd DocSummarizerAssistant
\`\`\`

### 2. Virtual environment
\`\`\`bash
python3 -m venv venv
source venv/bin/activate
\`\`\`

### 3. Install dependencies
\`\`\`bash
pip install -r requirements.txt
\`\`\`

### 4. Configure environment
\`\`\`bash
cp .env.example .env
# Edit .env: add your ANTHROPIC_API_KEY and a FLASK_SECRET_KEY
\`\`\`

### 5. Run
\`\`\`bash
python app.py
\`\`\`
Open http://localhost:5000
