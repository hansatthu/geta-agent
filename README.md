<p align="center">
  <picture>
    <img alt="Postiz & Geta Claw AI Logo" src="https://github.com/user-attachments/assets/f0d30d70-dddb-4142-8876-e9aa6ed1cb99" width="280"/>
  </picture>
</p>

<div align="center">
  <strong>
  <h2>Postiz + Geta Claw AI (OpenClaw)</h2>
  <h3>The Ultimate AI-Driven Social Media Scheduling & Multi-Agent Automation Platform</h3>
  </strong>
  Combining the powerful scheduling capabilities of Postiz with the advanced Multi-Agent automation of Geta Claw AI (OpenClaw) via Telegram.
</div>

---

## 🚀 Overview

This repository is a comprehensive monorepo combining **Postiz** (a modern social media scheduling platform) with **Geta Claw AI** (a multi-agent automation system). It allows you to not only schedule posts across various platforms but also leverage autonomous AI agents to conduct market research, generate content, and perform RPA tasks (like auto-posting to Facebook Groups).

### ✨ Core Capabilities
- **Omnichannel Scheduling**: Schedule posts for X, Facebook, LinkedIn, TikTok, Instagram, Reddit, and more.
- **Multi-Agent Architecture (OpenClaw)**: A supervisor agent on Telegram orchestrates various sub-agents.
- **RPA & Web Automation**: Python-based sub-agents using Playwright to handle complex automation (e.g., auto-joining and mass-posting to Facebook groups).
- **AI Content Generation**: DeepSeek and Gemini integrations to create faceless TikTok videos, write blog posts, and perform market research.
- **Centralized Reporting**: The supervisor agent tracks the success/failure of all sub-agents via a unified database log and reports back via Telegram.

---

## 📂 Project Structure (Monorepo)

The repository is structured as a turborepo containing multiple apps and packages:

### `apps/`
* **`frontend`**: The main web interface built with **Next.js**. It provides the dashboard for scheduling, managing integrations, and triggering AI tasks (like the Geta Post button).
* **`backend`**: The core API service built with **NestJS**. Handles users, authentication, posts, and integrations.
* **`orchestrator`**: A **NestJS** microservice responsible for orchestrating background jobs, scheduling, and queue processing.
* **`geta_claw_ai`**: The Python-based AI Automation Engine.
  * **Core Agent (`core_agent.py`)**: The OpenClaw Master Agent (Telegram Bot) built with LangGraph.
  * **Sub-agents (`scripts/`)**: Playwright automation scripts for auto-posting (`group_auto_poster.py`), web crawling, and video generation.
  * **Task Queue (`tasks.py`)**: Celery workers to execute RPA tasks asynchronously.
* **`extension`**: A browser extension for cookie-based platform authentication.
* **`commands`**: Postiz CLI commands.
* **`sdk`**: Node.js SDK for interacting with the Postiz API.

### `libraries/`
Shared packages used across the Node.js applications (e.g., database schemas, utilities).

---

## 🛠️ Tech Stack

- **Frontend**: Next.js, React, Tailwind CSS, TypeScript
- **Backend (Core)**: NestJS, Node.js, Prisma/Drizzle
- **AI Engine & RPA**: Python, FastAPI, Celery, Playwright, LangChain, LangGraph
- **Database**: PostgreSQL (with `pgvector` for AI embeddings), Redis
- **LLMs**: Google Gemini, DeepSeek (via Ollama or API)

---

## ⚙️ Setup & Installation

### 1. Prerequisites
- Node.js (v18+) & pnpm
- Python 3.10+
- PostgreSQL & Redis
- Docker & Docker Compose (optional for quick setup)

### 2. Environment Variables
Copy the `.env.example` to `.env` in the root directory and fill in the required keys:
```bash
cp .env.example .env
```
Ensure you provide your `DATABASE_URL`, `REDIS_URL`, `TELEGRAM_BOT_TOKEN`, and `GEMINI_API_KEYS`.

### 3. Install Node Dependencies
```bash
pnpm install
```

### 4. Install Python Dependencies (Geta Claw AI)
```bash
cd apps/geta_claw_ai
pip install -r requirements.txt
playwright install
```

### 5. Database Migration
Run migrations for the Node backend and initialize the AI tables:
```bash
# Initialize Node.js DB schema (Check package.json for exact command)
pnpm run db:push

# Initialize Geta Claw AI tables
cd apps/geta_claw_ai/scripts
python migrate_db.py
```

---

## 🚀 Running the Platform

### Running via Docker Compose
To start the database, Redis, and all core services:
```bash
docker-compose up -d
```

### Running Locally (Development)
You can start the Node.js services from the root:
```bash
pnpm run dev
```

For the AI Engine & RPA workers, open a new terminal:
```bash
cd apps/geta_claw_ai/backend
# Start FastAPI backend
uvicorn main:app --port 8000 --reload
# Start Celery worker
celery -A celery_app worker --loglevel=info --pool=solo
```
*Note: On Windows, Celery may require the `--pool=solo` flag.*

---

## 🤖 Interacting with OpenClaw (Telegram)

Once the AI backend is running, you can interact with the **Manager Agent** via Telegram.
1. Start the bot on Telegram.
2. The agent is context-aware and has access to multiple tools.
3. Example commands you can send:
   - *"Tìm kiếm thông tin đối thủ ngành in ly nhựa"* (Triggers market research sub-agent)
   - *"Tạo một video TikTok ngắn 30s về chủ đề marketing"* (Triggers video generation)
   - *"Báo cáo tiến độ làm việc của các sub-agent hôm nay"* (Queries the `subagent_logs` table for RPA results)
   - *"Đăng bài này vào các nhóm Facebook"* (Triggers the Playwright auto-poster via Celery)

---

## 📄 License
This project is licensed under the AGPL-3.0 License. See the [LICENSE](LICENSE) file for more details.
