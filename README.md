# PaperTrace

**Decode boring papers, one idea at a time.**  
A tutor that finds the one concept you're missing in a scientific research paper, and teaches you that first. Built for **NSUT CodeSolstice 2026** (*Theme: Decode the Boring*).

**Live App:** [https://papertraceai.onrender.com](https://papertraceai.onrender.com/)  
*(Hosted on a free tier that sleeps when idle—the first request after a break can take 30–60 seconds to wake up.)*

## What PaperTrace Does

Built for **undergraduates** reading their first research papers, **self-learners** studying without a teacher, and **teachers** assigning papers to a class. Upload a scientific paper or STEM lecture PDF and get:

1. **A short brief** — key topics and formulas explained in plain language, each with a verified page number you can click or print.
2. **A fresh quiz every time** — one question per topic, pulling unseen questions first and generating more when they run out.
3. **An interactive concept map** — shows which ideas depend on which. When you miss a question, PaperTrace traces back to the root prerequisite you're missing, teaches it, and tests you again.
4. **Your study record** — tracks every quiz you took, your scores, all your answers, and the topics to review again.
5. **Saved papers across devices** — sign up with email/username and password, or sign in with Google, to sync your library across phone and laptop. Guests can also use PaperTrace without an account (saved locally in their browser).
6. **Cancellable uploads, Terms & Conditions, and responsive UI** — cancel an in-progress upload anytime, and study comfortably on desktop, tablet, or mobile.

## Supported Papers

- **Supported:** Structured scientific & technical research papers (CS, AI/ML, math, physics, biology, chemistry, engineering), technical preprints/journal papers, and STEM lecture notes — PDFs with selectable text, up to **60 pages** and **20 MB**.
- **Not supported:** Literature, novels, poetry, fiction, philosophy/humanities essays, general reading books, or scanned image-only PDFs without selectable text.

## Tech Stack

- **Frontend:** React, TypeScript, Vite, React Flow (concept map), KaTeX (math rendering)
- **Backend:** FastAPI, Python, PyMuPDF (`pymupdf`), NetworkX, Pydantic
- **Database:** SQLite locally (`backend/data/papertrace.db`), PostgreSQL (Neon) online
- **AI:** Google Gemini with automatic failover & rate-limit cooldowns (optional Groq & OpenRouter fallbacks)

## Quick Start (Run Locally from Terminal)

### Prerequisites
- **Python 3.10+** (`python --version` or `py -3 --version` on Windows)
- **Node.js 22.12+** (`node -v`)
- **Git** (`git --version`)

### Step 1: Clone the repository
```powershell
git clone https://github.com/parvj9650/papertrace
cd papertrace
```

### Step 2: Install backend dependencies and create `.env`
**Windows (PowerShell):**
```powershell
cd backend
python -m pip install -r requirements.txt
copy .env.example .env
```
*(If `python` points to Python 2 on your machine, use `py -3` instead of `python` in every command.)*

**macOS / Linux:**
```bash
cd backend
python3 -m pip install -r requirements.txt
cp .env.example .env
```

### Step 3: Add your API key(s) in `backend/.env`
Open `backend/.env` and add your Gemini API key after `LLM_API_KEY=`. Never commit `.env` or put keys in any other file.

```env
LLM_API_KEY=your_gemini_api_key
LLM_MODEL=gemini-3.6-flash

# Optional: extra comma-separated Gemini keys for higher free-tier capacity
# LLM_API_KEYS=key2,key3

# Optional: free fallback providers (used automatically if Gemini is busy or rate-limited)
# GROQ_API_KEY=your_groq_api_key
# OPENROUTER_API_KEY=your_openrouter_api_key

# Optional: enables the "Sign in with Google" button
# GOOGLE_CLIENT_ID=your_client_id.apps.googleusercontent.com
```
*(Without an AI key, only the built-in demo paper works. For the Google button, see [Sign in with Google](#sign-in-with-google).)*

### Step 4: Run the app
Return to the main `PaperTrace` folder and start both the backend and frontend with one command:
```powershell
cd ..
python app.py
```
- The first run installs frontend packages automatically.
- PaperTrace opens at **http://localhost:5173** (API docs at **http://127.0.0.1:8000/docs**).
- Press `Ctrl+C` to stop.

### Development Mode (auto-reload while editing code)
Open two terminals from the main `PaperTrace` folder:

**Terminal 1 — Backend:**
```powershell
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

**Terminal 2 — Frontend:**
```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```
*(On macOS/Linux, use `npm` instead of `npm.cmd`.)*

## Sign in with Google

This is optional. Without it there is no Google button, and students use an email and a password.

1. In [Google Cloud](https://console.cloud.google.com/auth/clients), make a project and click **Create client**. The type is **Web application**.
2. Under **Authorized JavaScript origins**, add `http://localhost` and `http://localhost:5173`. When PaperTrace is online, add the address of the website too, with no `/` at the end.
3. Copy the client ID into `backend/.env`, after `GOOGLE_CLIENT_ID=`. It ends with `.apps.googleusercontent.com` and is not a secret. PaperTrace doesn't need the client secret.
4. Run `python app.py` again.

## Put it online for free

Free hosting deletes files at every restart, so the papers go into a free online database.

1. **Database:** make a project on [Neon](https://neon.com) and copy its connection string. It starts with `postgresql://`. It is a secret, like the AI key.
2. **Server:** on [Render](https://render.com), make a Web Service from the GitHub repository, in the same region as the database.
   - Root directory `backend`
   - Build command `pip install -r requirements.txt`
   - Start command `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Environment: `PYTHON_VERSION=3.13.5`, `DATABASE_URL`, `LLM_API_KEY`, `LLM_MODEL=gemini-3.6-flash`, `FRONTEND_ORIGIN` (your live frontend URL, with no `/` at the end), plus optional `LLM_API_KEYS`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, and `GOOGLE_CLIENT_ID`.
3. **Website:** on Render (Static Site) or Vercel, deploy from the same repository.
   - Root directory `frontend`
   - Build command `npm install && npm run build`
   - Publish / Output directory `dist`
   - Environment: `VITE_API_URL` (the address of the server from step 2, with no `/` at the end)
4. **Google button:** add the address of the website to the Google client, as in [Sign in with Google](#sign-in-with-google).

## How it works

The server is in `backend/app/pipeline`:

| Step | File | Uses AI? |
|---|---|---|
| Read the text of every page | `reader.py` | No |
| Find the topics, formulas, ideas and first questions | `mapper.py` | Yes, once per paper |
| Check every page number against the PDF | `explainer.py` | No |
| Remove loops and draw the map | `layout.py` | No |
| Choose questions you haven't seen, and write more when they run out | `questions.py` | Only to write more |
| Mark answers and find the missing idea | `diagnostic.py` | No |
| Call Gemini with automatic failover & rate-limit cooldowns (Gemini → Groq → OpenRouter) | `ai.py` | Yes |

Saving is in `backend/app`:

| What | File |
|---|---|
| The database: one file on a laptop, Postgres online | `db.py` |
| Papers, their PDFs and their questions | `store.py` |
| Accounts, passwords, Google and who is signed in | `accounts.py` |
| What each account has saved | `records.py` |

The website is in `frontend/src`: `App.tsx` joins the screens in `components`, `api/client.ts` talks to the server, `record.ts` keeps the papers and quizzes, and `session.ts` knows who is signed in.

If a page number can't be confirmed in the PDF, the brief says so.

## AI and your files

- **AI processing:** Uploaded PDFs (or extracted page text for larger files) are sent to Google Gemini—and to Groq or OpenRouter if configured as fallbacks—so don't upload private or confidential documents.
- **Shared paper cache, private user lists:** Uploaded PDFs and briefs are stored in a shared database table keyed by file hash so the same PDF is only read once (locally in `backend/data/papertrace.db`, which Git ignores). Only you can see the list of papers and quizzes in your account, though anyone with a paper's link can open that paper.
- When you remove a paper you uploaded while signed in, its PDF is deleted from the server, unless someone else saved it too.
- Passwords are never saved, only a scrambled form of them (scrypt). There is no way to reset a forgotten password yet.
- An account keeps your email address and username. With Google, we get your name and email address from Google, never your Google password.
- We don't send an email to check an address. So if someone used your email before you, sign in with Google: the account becomes yours, and their password stops working.
- We built PaperTrace with help from an AI coding assistant (Claude Code).

## Run the Tests

No AI key is needed:

```powershell
cd backend
python -m unittest
```

## Team

Built for **NSUT CodeSolstice 2026** by:

| Member | GitHub |
|---|---|
| **Nikhil Singhal** | [@nikhilsinghal66](https://github.com/nikhilsinghal66) |
| **Parv Jain** | [@parvj9650](https://github.com/parvj9650) |
| **Rishi Sharma** | [@Rishi-258](https://github.com/Rishi-258) |
| **Satyajeet Singh** | [@satyajeet-byte](https://github.com/satyajeet-byte) |

