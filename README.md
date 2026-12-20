# AI Academia Quiz

A Flask quiz app that generates multiple-choice questions with the Groq API.
It is an AI-powered interactive quiz platform designed to make learning
smarter and more engaging. It does not require a database.

## Requirements

- Python 3.13 (tested)
- A Groq API key

## Setup and run

From the project directory, create and activate a virtual environment:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Install dependencies and configure the API:

```powershell
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set `GROQ_API_KEY` to your own Groq API key. Keep `.env`
private; it is excluded from Git. `GROQ_MODEL` defaults to
`openai/gpt-oss-120b` and can be changed to another model available to your
Groq account.

Start the app:

```powershell
python app.py
```

Open <http://127.0.0.1:5000> in your browser. The app binds to localhost and
runs with Flask debug mode disabled by default.

## GitHub

Initialize a repository and push the source (not your local environment or
credentials):

```powershell
git init
git add .
git status
git commit -m "Prepare AI Academia Quiz"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/YOUR-REPOSITORY.git
git push -u origin main
```

Before committing, confirm `.env` and virtual environment directories do not
appear in `git status`. Configure your own `.env` after cloning; never commit
API keys.
