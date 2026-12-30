# Team Contributions — PaperTrace

Built for **NSUT CodeSolstice 2026** (*Theme: Decode the Boring*).

## Overview

| Member | Focus Areas |
|---|---|
| **Nikhil Singhal** | Video, Backend |
| **Parv Jain** | Frontend & Backend |
| **Rishi Sharma** | Video & Frontend |
| **Satyajeet Singh** | Full Deployment & Frontend |

## Member Breakdown

### Nikhil Singhal — Video, Backend & Frontend
- **Backend Support & Reliability:** Contributed to backend pipeline handling, AI request stability, error handling, and testing across different scientific PDFs.
- **Frontend Integration:** Worked on frontend components, screen flows, and UI consistency across the brief, quiz, and concept map views.
- **Demo Video Production:** Helped script, record, and assemble the CodeSolstice demo video showcasing PaperTrace's end-to-end workflow from PDF upload to concept-gap diagnosis.

### Parv Jain — Frontend & Backend
- **Core Backend Architecture:** Designed and built the FastAPI server, REST endpoints, SQLite/PostgreSQL storage layer (`db.py`, `store.py`, `accounts.py`, `records.py`), and authentication flow (email/password + Google Sign-In).
- **AI & Paper Pipeline:** Built the PDF ingestion and analysis pipeline (`reader.py`, `mapper.py`, `explainer.py`, `layout.py`, `questions.py`, `diagnostic.py`) for topic extraction, verified page citations, prerequisite graph generation, and diagnostic quizzing.
- **Frontend Engineering:** Built core React/TypeScript views and API integration connecting the home uploader, paper brief, interactive React Flow concept map, quiz flow, and user record screens.

### Rishi Sharma — Video & Frontend
- **Demo Video & Presentation:** Led video editing, pacing, visual storytelling, and walkthrough production for the submission demo.
- **Frontend Design & UX:** Contributed to the blueprint-inspired visual styling, typography, interactive layout polish, and user-facing copy across the web interface.
- **Usability & Responsive Testing:** Tested the web interface across desktop and mobile screen sizes to catch layout issues and verify smooth end-to-end flows before recording the final demo.

### Satyajeet Singh — Full Deployment & Frontend
- **Cloud Deployment & Infrastructure:** Deployed and configured the full production stack—Render Web Service for the FastAPI backend, Render Static Site for the React/Vite frontend, and Neon PostgreSQL for persistent cloud storage.
- **Environment & Auth Configuration:** Managed production environment variables (`DATABASE_URL`, `FRONTEND_ORIGIN`, `VITE_API_URL`, AI keys or fallbacks) and Google OAuth origin setup, along with cold-start warm-up (`/health`) and upload timeout tuning.
- **Frontend UI & Polish:** Implemented and refined header navigation and UX features, including the Terms & Conditions page, toggleable Terms and Account/Sign-in controls, user icon styling, and responsive layout fixes.
