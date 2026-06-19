# RetellAI — Product Voice Agent POC

A voice AI agent that reads product data from an Excel file and answers customer questions over a phone call, powered by RetellAI and (optionally) OpenAI GPT-4o.

---

## 🗂️ Project Structure

```
retellai/
├── .env                     # API keys
├── data/
│   └── products.xlsx        # Excel data (auto-generated)
├── backend/
│   ├── __init__.py
│   ├── main.py              # FastAPI server
│   ├── excel_reader.py      # Reads & serves Excel data
│   ├── llm_handler.py       # OpenAI / rule-based LLM
│   └── agent_setup.py       # Create RetellAI agent via API
├── dashboard/
│   ├── index.html           # Web dashboard
│   ├── style.css
│   └── app.js
├── create_data.py           # Generates products.xlsx
├── requirements.txt
└── README.md
```

---

## 🚀 Quick Start

### Step 1 — Install Python dependencies
```bash
pip install -r requirements.txt
```

### Step 2 — Create Excel data
```bash
python create_data.py
```

### Step 3 — Start the server
```bash
uvicorn backend.main:app --reload --port 8000
```
Open **http://localhost:8000** to see the dashboard.

### Step 4 — Expose via ngrok
```bash
ngrok http 8000
```
Copy your `https://xxxx.ngrok-free.app` URL.

### Step 5 — Create RetellAI Agent
```bash
python backend/agent_setup.py create \
  --llm-url wss://xxxx.ngrok-free.app/llm-websocket
```

### Step 6 — Test!
Go to your RetellAI dashboard → select the agent → click **Test** → **Web Call**.

Ask questions like:
- *"What's the price of MacBook Air?"*
- *"Which phones are in stock?"*
- *"What's your most affordable product?"*
- *"Tell me about Sony headphones."*

---

## ⚙️ Environment Variables (`.env`)

| Key | Required | Description |
|-----|----------|-------------|
| `RETELLAI_API_KEY` | ✅ | Your RetellAI API key |
| `OPENAI_API_KEY`   | ⚠️ Optional | Enables GPT-4o responses (smarter NL understanding). Without it, the built-in rule-based engine is used. |
| `RETELL_AGENT_ID`  | Auto-set | Written by `agent_setup.py` |
| `RETELL_LLM_ID`    | Auto-set | Written by `agent_setup.py` |

---

## 🔄 Live Data Reload

Edit `data/products.xlsx` anytime, then either:
- Click **Reload Data** in the dashboard, or
- `POST http://localhost:8000/api/reload-data`

The agent instantly answers with the new data — no restart needed!

---

## 📡 API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET`  | `/`  | Dashboard UI |
| `GET`  | `/api/products` | All product rows |
| `GET`  | `/api/stats` | Summary stats |
| `GET`  | `/api/call-logs` | Call history |
| `POST` | `/api/reload-data` | Hot-reload Excel |
| `POST` | `/webhook` | RetellAI events |
| `WS`   | `/llm-websocket/{call_id}` | Custom LLM endpoint |
