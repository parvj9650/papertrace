# PaperTrace

**Decode boring papers, one idea at a time.**

PaperTrace is an intelligent learning assistant that helps students understand scientific research papers by identifying the concepts they need to learn first.
 
*Theme: Decode the Boring*

**Live Application:** [https://papertraceai.onrender.com](https://papertraceai.onrender.com)

*Note: The application is hosted on a free tier. If inactive for some time, the first request may take 30–60 seconds to load.*

**Final Presentation:** [PaperTrace-Final-Presentation.pptx](https://github.com/parvj9650/papertrace/blob/main/docs/PaperTrace-Final-Presentation.pptx)  
**Team Contributions:** [CONTRIBUTION.md](https://github.com/parvj9650/papertrace/blob/main/CONTRIBUTION.md)

## Overview

PaperTrace is designed for undergraduates reading their first research papers, independent learners, and educators who want to make technical material easier to understand.

Upload a scientific research paper or STEM lecture PDF and PaperTrace transforms it into an interactive learning experience.

### Key Features

1. **Simplified Paper Briefs** — Extracts important topics, concepts, and formulas, explaining them in plain language with verified PDF page references.

2. **Interactive Quizzes** — Generates topic-based questions, prioritizes unseen questions, and introduces new questions when the existing collection is exhausted.

3. **Concept Dependency Maps** — Visualizes relationships between concepts and their prerequisites. When a learner answers incorrectly, PaperTrace identifies the underlying concept they may be missing and provides targeted explanations.

4. **Learning Progress Tracking** — Records quiz attempts, scores, individual answers, and topics that require revision.

5. **Personal Paper Library** — Allows users to save papers and synchronize their study records across devices through an account. Guest users can also use the application with browser-local storage.

6. **Responsive Learning Interface** — Provides a consistent experience across desktop, tablet, and mobile devices, with support for cancelling ongoing uploads.

## Supported Documents

**Supported:**
- Scientific and technical research papers.
- Computer Science and Artificial Intelligence.
- Mathematics and Physics.
- Biology and Chemistry.
- Engineering and related STEM disciplines.
- Technical preprints, journal publications, and STEM lecture notes.

**Document Requirements:**
- PDF format with selectable text.
- Maximum 60 pages.
- Maximum file size of 20 MB.

**Not Supported:**
- Novels, literature, poetry, and fiction.
- Philosophy and general humanities essays.
- General-purpose reading books.
- Scanned, image-only PDFs without selectable text.

## Technology Stack

| Component | Technologies |
|---|---|
| Frontend | React, TypeScript, Vite |
| UI & Visualization | React Flow, KaTeX |
| Backend | Python, FastAPI |
| PDF Processing | PyMuPDF |
| Concept Mapping | NetworkX |
| Data Validation | Pydantic |
| Database | SQLite, PostgreSQL |

## Getting Started

Follow these instructions to download and run PaperTrace locally using your terminal.

### Prerequisites

Make sure the following tools are installed:

- **Python 3.10 or later**
- **Node.js 22.12 or later**
- **Git**

Verify your installations:

```bash
python --version
node -v
git --version
```

On Windows, you can also use:

```powershell
py -3 --version
```

### 1. Clone the Repository

```bash
git clone https://github.com/parvj9650/papertrace.git
cd papertrace
```

### 2. Install Backend Dependencies

Navigate to the backend directory and install the required Python packages.

**Windows (PowerShell):**

```powershell
cd backend
python -m pip install -r requirements.txt
copy .env.example .env
```

**macOS / Linux:**

```bash
cd backend
python3 -m pip install -r requirements.txt
cp .env.example .env
```

### 3. Configure the Environment

Open `backend/.env` and complete the required configuration values using `.env.example` as a reference.

Keep your local configuration and credentials private. Never commit your `.env` file to the repository.

### 4. Start PaperTrace

Return to the root directory of the project:

```bash
cd ..
python app.py
```

The startup script automatically:
- Checks the installed Python and Node.js versions.
- Installs frontend dependencies when required.
- Starts the backend and frontend servers.
- Opens PaperTrace in your default browser.

Once started, access the application at:

**http://localhost:5173**

Backend documentation is available at:

**http://127.0.0.1:8000/docs**

To stop the application, press `Ctrl + C` in the terminal.

### Development Mode

If you want to modify the application while developing, you can start the backend and frontend separately.

Open two terminals from the project's root directory.

**Terminal 1 — Backend**

```bash
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

**Terminal 2 — Frontend**

```bash
cd frontend
npm install
npm run dev
```

On Windows, if necessary, use `npm.cmd` instead of `npm`.

The frontend will be available at:

**http://localhost:5173**

## How It Works

PaperTrace follows a structured pipeline to convert research papers into personalized learning experiences.

1. **Document Reading:** Extracts text from individual PDF pages.
2. **Concept Identification:** Identifies important topics, formulas, and relationships within the document.
3. **Reference Verification:** Checks extracted explanations against the original PDF page references.
4. **Concept Mapping:** Organizes identified concepts into a dependency graph.
5. **Quiz Generation:** Creates topic-based questions and selects unseen questions for subsequent attempts.
6. **Learning Diagnosis:** Evaluates answers, identifies missing prerequisite concepts, and guides learners towards understanding them.
7. **Progress Tracking:** Saves papers, quiz attempts, scores, and learning history.

If a page reference cannot be verified against the original document, PaperTrace explicitly indicates this rather than presenting an unverified reference.

## Data & Privacy

- Uploaded documents and generated briefs may be stored in a shared paper cache to avoid processing the same document repeatedly.
- Personal paper libraries and study records are associated with individual accounts.
- Anyone with a paper's accessible link may be able to open that paper.
- Uploaded documents or extracted text are sent to external AI processing services. Avoid uploading private or confidential documents.
- Account passwords are stored in hashed form rather than as plain text.

## Running Tests

To run the backend test suite:

```bash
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

---

**PaperTrace — Decode boring papers, one idea at a time.**
