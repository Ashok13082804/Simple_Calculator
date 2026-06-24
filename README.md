# Smart Calculator AI — Full-Stack Offline Platform

A full-stack, offline-first mathematical platform. The application combines a Flask web server, an SQLite database with SQLAlchemy, a Python-based symbolic and numerical math engine (SymPy, NumPy, SciPy), and a local Retrieval-Augmented Generation (RAG) system using ChromaDB and Sentence Transformers.

---

## Features

- **Multi-Mode Calculator**: Supports Basic, Scientific, Symbolic (algebra, calculus), Matrix, Statistics, Financial, Unit Conversion, Base Conversion, and Complex Numbers.
- **Interactive Graphing**: 2D and 3D mathematical function plotting powered by Plotly.js.
- **AI Math Assistant**: Inline step-by-step explanations of calculations and formulas.
- **RAG Knowledge Base**: Semantic search and Q&A over local mathematical, physics, and financial databases.
- **Offline First**: All calculations, algebraic steps, and vector embeddings run locally without external APIs.
- **Optional Local LLM**: Integrates with Ollama (Llama 3) for enhanced natural language chat and explanations when available.
- **History & PDF Reports**: Saves calculation history and exports multi-page PDF reports with step-by-step breakdowns.

---

## Prerequisites

- **Python**: Version 3.10 or higher.
- **Browsers**: Chrome, Firefox, Safari, or Edge.
- **Ollama (Optional)**: For local LLM chat integration.

---

## Installation & Setup

### macOS

#### 1. Clone or Extract the Project
Ensure you are in the project root directory:
```bash
cd /path/to/simple_calculator
```

#### 2. Create a Virtual Environment
```bash
python3 -m venv .venv
```

#### 3. Activate the Virtual Environment
```bash
source .venv/bin/activate
```

#### 4. Install Dependencies
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

#### 5. Run the Application
On macOS, port `5000` is often reserved by the operating system (e.g., for the AirPlay Receiver service). The application is configured to run on port `5001` by default to avoid this conflict.
```bash
python app.py
```
To run on a different port, set the `PORT` environment variable:
```bash
PORT=8080 python app.py
```

---

### Windows

#### 1. Clone or Extract the Project
Open Command Prompt or PowerShell and navigate to the project root:
```cmd
cd \path\to\simple_calculator
```

#### 2. Create a Virtual Environment
```cmd
python -m venv .venv
```

#### 3. Activate the Virtual Environment
- **Command Prompt**:
  ```cmd
  .venv\Scripts\activate.bat
  ```
- **PowerShell**:
  ```powershell
  .venv\Scripts\Activate.ps1
  ```

#### 4. Install Dependencies
```cmd
python -m pip install --upgrade pip
pip install -r requirements.txt
```

#### 5. Run the Application
```cmd
python app.py
```
To specify a different port in Windows Command Prompt:
```cmd
set PORT=8080
python app.py
```
In PowerShell:
```powershell
$env:PORT="8080"
python app.py
```

---

## Accessing the Application

Once the server starts, open your web browser and navigate to:
[http://127.0.0.1:5001](http://127.0.0.1:5001)

You will be presented with the Landing Page. Sign up for a local account to access the Dashboard and Calculator modes.

---

## Local LLM Integration (Optional)

To enable advanced natural language explanations and interactive chat:

1. Download and install **Ollama** from [https://ollama.ai](https://ollama.ai).
2. Start the Ollama application.
3. Download the default model (`llama3`) by running the following command in your terminal:
   ```bash
   ollama pull llama3
   ```
4. Start the Flask application. It will automatically detect Ollama running on `http://localhost:11434` and leverage the model for generating responses. If Ollama is not running, the application will degrade to rule-based explanations.

---

## Directory Structure

```
simple_calculator/
├── app.py                     # Flask main application entry point
├── requirements.txt           # Python package dependencies
├── README.md                  # Project documentation and setup guide
├── backend/
│   ├── __init__.py
│   ├── auth.py                # User authentication, registration, and sessions
│   ├── calculator.py          # Core mathematical engine (SymPy, NumPy, SciPy)
│   ├── ai_assistant.py        # Offline step-by-step explanations & formula suggestions
│   ├── rag_engine.py          # ChromaDB and Sentence Transformers interface
│   ├── knowledge_base.py      # Math, physics, and finance concept databases
│   ├── report_generator.py    # PDF document generator (ReportLab)
│   └── database.py            # SQLite database models via SQLAlchemy
├── static/
│   ├── css/                   # Stylesheets for landing, dashboard, and calculator
│   └── js/                    # Client-side logic for modes, graphing, and chat
└── templates/                 # HTML templates (JinJa2 extended)
```
