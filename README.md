# PaperTrace

Decode boring papers, one idea at a time. Made for NSUT CodeSolstice.

**Try it live:** [https://papertraceai.onrender.com](https://papertraceai.onrender.com/) *(free hosting sleeps when idle, so the first load can take up to a minute to wake up)*

Upload a research paper or lecture PDF and get:

1. **A short brief** with the important topics and formulas, in simple words, each with its page number. You can print it.
2. **A new quiz every time**, one question for each topic. Questions you have already seen come back only when no new ones are left.
3. **A concept map** that shows which idea builds on which. When you miss a question, PaperTrace walks back through the map to the first idea you're missing, teaches it, and tests you again.
4. **Your record** of every quiz you took on that paper: the scores, all your answers, and the topics to read again.
5. **Saved papers.** Create an account, or sign in with Google, and every paper you open is kept with its brief, map and quizzes, so you can open it again on any phone or laptop. You can also use PaperTrace without an account. Then your list stays in your own browser.

By Parv Jain, Rishi Sharma, Satyajeet Singh and Nikhil Singhal.

## Set up on a new laptop

You need Python 3.10 or newer, Node.js 22.12 or newer, and Git. Run each part from the main `PaperTrace` folder.

**Server**

```powershell
cd backend
python -m pip install -r requirements.txt
copy .env.example .env
```

Open `backend/.env` and add a Gemini API key after `LLM_API_KEY=`. Never put the key in any other file. Without a key, only the demo paper works. For the Google button, see [Sign in with Google](#sign-in-with-google).

**Website:** nothing to do. The first `python app.py` gets its packages by itself.

## Run it

From the main `PaperTrace` folder:

```powershell
python app.py
```

This starts the server and the website, and opens http://localhost:5173. Press Ctrl+C to stop.

**While changing the code**, start the two parts yourself in two terminals, so the server restarts after each change:

```powershell
cd backend
python -m uvicorn app.main:app --reload --port 8000
```

```powershell
cd frontend
npm.cmd run dev
```

The server's own page is http://127.0.0.1:8000/docs.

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
   - Environment: `PYTHON_VERSION=3.13.5`, `LLM_API_KEY`, `LLM_MODEL=gemini-3.6-flash`, `DATABASE_URL` (the connection string), `GOOGLE_CLIENT_ID` (only for the Google button) and `FRONTEND_ORIGIN` (the address of the website from step 3, with no `/` at the end)
3. **Website:** on Render, make a Static Site from the same repository.
   - Root directory `frontend`
   - Build command `npm install && npm run build`
   - Publish directory `dist`
   - Environment: `VITE_API_URL` (the address of the server from step 2, with no `/` at the end).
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
| Talk to the AI, and try a backup model when one is busy | `ai.py` | Yes |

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

- The AI inside PaperTrace is Google Gemini. An uploaded PDF is sent to it, so don't upload private documents.
- The PDF, its brief and its questions are saved in the database, so the same PDF is only read once. On a laptop that is the file `backend/data/papertrace.db`. Git ignores it.
- Only you can see the list of papers and quizzes in your account. A paper itself can be opened by anyone who has its link.
- When you remove a paper you uploaded while signed in, its PDF is deleted from the server, unless someone else saved it too.
- Passwords are never saved, only a scrambled form of them (scrypt). There is no way to reset a forgotten password yet.
- An account keeps your email address and username. With Google, we get your name and email address from Google, never your Google password.
- We don't send an email to check an address. So if someone used your email before you, sign in with Google: the account becomes yours, and their password stops working.
- We built PaperTrace with help from an AI coding assistant (Claude Code).

## Run the tests

No AI key is needed.

```powershell
cd backend
python -m unittest
```
