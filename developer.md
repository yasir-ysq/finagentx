# Developer Guide: finagentx

Welcome to the development guide for **finagentx**. This project is a specialized AI agent framework leveraging LangChain and OpenAI. We use **uv** for lightning-fast dependency management and packaging.

---

## 🛠 Prerequisites

Ensure you have the following installed on your system:

* **Python 3.12+** (see `.python-version` for the exact version)
* **Git**: For version control and cloning the repository.
* **uv**: The high-performance Python package manager.
    * *Installation:* `curl -LsSf https://astral.sh/uv/install.sh | sh` (or `brew install uv` on macOS).

---

## 🚀 Getting Started

### 1. Initialize the Project

Clone the repository and move into the project directory:

```bash
git clone https://github.com/your-username/finagentx.git
cd finagentx
```

> **Tip:** If you have `uv` installed, it will automatically use the Python version specified in `.python-version`.

### 2. Set Up the Environment

Create the virtual environment and install all dependencies (including LangChain and OpenAI) with a single command:

```bash
uv sync
```

> **Note:** This command automatically creates a `.venv` directory in your project root if it doesn't already exist.

To activate the virtual environment manually (optional, for interactive shell use):

```bash
# macOS/Linux
source .venv/bin/activate

# Windows (Command Prompt)
.venv\Scripts\activate.bat

# Windows (PowerShell)
.venv\Scripts\Activate.ps1
```

Alternatively, you can skip activation and use `uv run <command>` to execute commands within the environment.

### 3. Configure API Credentials

Create a `.env` file in the project root to manage your secrets:

```bash
cp .env.example .env  # If .env.example exists, otherwise create manually
```

Then add your API keys:

```bash
OPENAI_API_KEY=your_openai_key_here
SERPER_API_KEY=your_serper_key_here
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_langchain_key_here
```

> **Important:** Never commit your `.env` file to version control. It should already be in `.gitignore`.

### 4. Verify Your Setup

Confirm everything is working correctly:

```bash
# Check Python version (should be 3.12.x)
uv run python --version

# Run the agent to verify installation
uv run python -m finagentx.main
```

If both commands run without errors, you're ready to start developing!

---

## 📦 Dependency Management

All dependencies are defined in `pyproject.toml` — this is the single source of truth for packages. The `uv.lock` file is auto-generated and contains the full dependency graph with pinned versions for deterministic builds. Do not use `requirements.txt`.

### Adding Packages

Use `uv add` to install packages — this automatically updates `pyproject.toml`, regenerates `uv.lock`, and installs the package:

```bash
uv add httpx                    # Latest version (adds httpx>=x.x.x)
uv add "httpx==0.27.0"          # Exact version
uv add "httpx>=0.25,<0.28"      # Version range
uv add --dev pytest             # Dev-only dependency
```

No manual editing or additional steps required — `uv add` handles everything in one command.

### Common Tasks

| Task | Command |
|------|--------|
| Add a new library | `uv add <package-name>` |
| Add a dev dependency | `uv add --dev <package-name>` |
| Remove a package | `uv remove <package-name>` |
| Update all packages | `uv lock --upgrade` |
| Sync after pulling changes | `uv sync` |

> **Note:** Always run `uv sync` after pulling changes that modify `pyproject.toml` or `uv.lock`.

---

## 📁 Project Structure

```
finagentx/
├── src/
│   ├── agents/           # AI agent implementations
│   │   ├── bill_reminder.py
│   │   ├── budget_analyzer.py
│   │   ├── investment_tracker.py
│   │   └── spending_reporter.py
│   ├── api/              # FastAPI application
│   │   ├── main.py       # FastAPI app entry point
│   │   └── routes/       # API route handlers
│   │       └── upload.py # File upload endpoint
│   ├── embeddings/       # Embedding utilities
│   ├── llm/              # LLM configurations
│   ├── memory/           # Memory/state management
│   └── utils.py          # Shared utilities
├── tests/                # Test files
├── notebooks/            # Jupyter notebooks for experimentation
├── data/                 # Data files (including uploads)
├── config.py             # Configuration settings
├── main.py               # Application entry point
├── pyproject.toml        # Project metadata and dependencies
└── .env                  # Environment variables (not committed)
```

---

## 🌐 API Server (FastAPI)

The project exposes a REST API built with **FastAPI** for interacting with the agent programmatically.

### Running the API Server

Start the development server with hot-reload:

```bash
uv run uvicorn src.api.main:app --reload
```

The server will start at `http://localhost:8000`.

### Stopping the API Server

Press `Ctrl+C` in the terminal where the server is running. If running as a background process:

```bash
pkill -f uvicorn
```

### API Documentation

Once the server is running, interactive API documentation is available at:

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc
- **Health:** http://localhost:8000/health

### Available Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Health check endpoint |
| `POST` | `/api/v1/upload` | Upload a file (PDF, TXT, CSV, XLSX, XLS) |

### Example: Upload a File

```bash
curl -X POST "http://localhost:8000/api/v1/upload" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@/path/to/your/file.pdf"
```

Uploaded files are stored in `data/uploads/`.

---

## 💻 Development Workflow

### Running the Agent

Always use `uv run` to ensure you are executing within the project's isolated environment:

```bash
uv run python -m finagentx.main
```

### Code Quality

We use Ruff for linting and formatting due to its speed compatibility with uv:

```bash
uv run ruff check .
uv run ruff format .
```

### Testing

Run the test suite using pytest:

```bash
# Run all tests
uv run pytest

# Run with verbose output
uv run pytest -v

# Run a specific test file
uv run pytest tests/test_agents.py

# Run tests with coverage
uv run pytest --cov=src
```

---

## 🏗 Packaging & Distribution

To build the project for distribution (generating wheels and sdist):

```bash
uv build
```

The output will be stored in the `dist/` directory.

---

## � Git Workflow

### Branch Naming Convention

* `feature/<description>` — New features
* `fix/<description>` — Bug fixes
* `docs/<description>` — Documentation updates
* `refactor/<description>` — Code refactoring

### Before Committing

```bash
# Format and lint your code
uv run ruff format .
uv run ruff check . --fix

# Run tests
uv run pytest
```

---

## 💡 Troubleshooting

| Problem | Solution |
|---------|----------|
| Dependencies out of sync | `rm -rf .venv && uv sync` |
| Import errors after pulling | `uv sync` |
| Wrong Python version | Ensure Python 3.12+ is installed, then `uv sync` |
| `.env` not loading | Verify `.env` is in project root and properly formatted |
| Permission denied (macOS/Linux) | `chmod +x .venv/bin/activate` |

### Useful Commands

* **View dependency tree:** `uv tree`
* **Check installed packages:** `uv pip list`
* **Verify Python path:** `uv run which python`

---

## 📚 Additional Resources

* [uv Documentation](https://docs.astral.sh/uv/)
* [LangChain Documentation](https://python.langchain.com/docs/)
* [OpenAI API Reference](https://platform.openai.com/docs/api-reference)
* [Ruff Documentation](https://docs.astral.sh/ruff/)