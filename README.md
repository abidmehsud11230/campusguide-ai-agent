# CampusGuide AI Agent

Many students manage deadlines in a paper diary or send them to their own
WhatsApp chat, which becomes a mess as messages increase. Students from
remote or less-resourced areas often miss assignment deadlines and quizzes
because they have no reliable system.

CampusGuide gives every student a personal dashboard to add assignments,
quizzes, projects, presentations, exams, and classes, and sends email
reminders before each deadline.

## Tech stack
- Streamlit — dashboard
- Supabase (PostgreSQL + Auth) — database and login
- Groq API — AI agent that understands natural language
- GitHub Actions — scheduled email reminders
- Resend — email sending

## Run locally
1. Create `.streamlit/secrets.toml` from `secrets.example.toml` and add your
   own keys. Never commit this file.
2. Install dependencies: `pip install -r requirements.txt`
3. Run: `streamlit run app.py`
