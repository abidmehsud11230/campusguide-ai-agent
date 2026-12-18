"""CampusGuide AI Agent — Step 5: Groq natural-language task parsing.

The student types one sentence, e.g. "ML quiz Friday 10 AM".
Groq returns JSON only. This module validates that JSON before the
app shows it to the student for confirmation. Nothing is saved to
the database here — saving happens in app.py only after the student
checks and confirms the draft.
"""

import json
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

PAKISTAN_TZ = ZoneInfo("Asia/Karachi")
TASK_TYPES = {"assignment", "quiz", "project", "presentation", "exam", "class", "other"}
PRIORITIES = {"low", "medium", "high"}


def _system_prompt(now_pk):
    return f"""You convert one student's sentence into ONE campus task as JSON.

Current date and time in Pakistan: {now_pk:%A %d %B %Y, %I:%M %p} (Asia/Karachi).

Return ONLY a JSON object with exactly these keys:
{{
  "title": "short clear title, e.g. Machine Learning quiz",
  "task_type": "assignment | quiz | project | presentation | exam | class | other",
  "subject": "subject name or null",
  "description": "extra details from the sentence, or null",
  "deadline": "ISO 8601 datetime with +05:00 offset, e.g. 2026-12-19T10:00:00+05:00, or null",
  "priority": "low | medium | high"
}}

Rules:
- Understand English, Roman Urdu, and mixed sentences.
- Resolve relative dates (tomorrow, Friday, next Monday) from the current
  Pakistan date above. A weekday name means the next such day; if that day
  is today and the time has already passed, use next week.
- If only a date is given and no time, use 23:59 Pakistan time.
- If no deadline is mentioned at all, set "deadline" to null. Never invent one.
- Default priority is "medium" unless the sentence says urgent/important
  (high) or not important (low).
- Do not add facts that are not in the sentence.
"""


def validate_parsed(data, now_pk=None):
    """Check Groq's JSON and return a clean draft dict.

    Raises ValueError with a student-friendly message when the draft
    cannot be used as-is.
    """
    if not isinstance(data, dict):
        raise ValueError("The AI reply was not in the expected format. Please try again.")

    now_pk = now_pk or datetime.now(PAKISTAN_TZ)

    title = str(data.get("title") or "").strip()
    if not title:
        raise ValueError("I could not find a task title. Please write what the task is.")

    task_type = str(data.get("task_type") or "other").strip().lower()
    if task_type not in TASK_TYPES:
        task_type = "other"

    priority = str(data.get("priority") or "medium").strip().lower()
    if priority not in PRIORITIES:
        priority = "medium"

    subject = data.get("subject")
    subject = str(subject).strip() if subject else None
    description = data.get("description")
    description = str(description).strip() if description else None

    raw_deadline = data.get("deadline")
    if not raw_deadline:
        raise ValueError(
            "I understood the task, but not its deadline. "
            "Please add a date or day, for example: 'ML quiz Friday 10 AM'."
        )
    try:
        deadline = datetime.fromisoformat(str(raw_deadline).replace("Z", "+00:00"))
    except ValueError:
        raise ValueError(
            "I could not read that deadline. Please write it like "
            "'tomorrow 10 AM' or 'Friday 2 PM'."
        )
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=PAKISTAN_TZ)
    deadline_pk = deadline.astimezone(PAKISTAN_TZ)
    if deadline_pk <= now_pk:
        raise ValueError(
            "That deadline is in the past. Please check the date and time, "
            "then try again."
        )

    return {
        "title": title[:200],
        "task_type": task_type,
        "subject": subject,
        "description": description,
        "deadline": deadline_pk,
        "priority": priority,
    }


def parse_task_text(text, api_key, model, now_pk=None):
    """Ask Groq to turn one sentence into a validated task draft."""
    text = (text or "").strip()
    if len(text) < 3:
        raise ValueError("Please write your task in one sentence first.")
    if not api_key:
        raise ValueError(
            "GROQ_API_KEY is missing from .streamlit/secrets.toml. "
            "Add it there (never in the code), then restart CampusGuide."
        )

    now_pk = now_pk or datetime.now(PAKISTAN_TZ)

    from groq import Groq  # imported here so the rest of the app still runs without it

    client = Groq(api_key=api_key)
    completion = client.chat.completions.create(
        model=model or "openai/gpt-oss-120b",
        temperature=0,
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": _system_prompt(now_pk)},
            {"role": "user", "content": text},
        ],
    )
    content = completion.choices[0].message.content or ""
    content = content.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        data = json.loads(content)
    except json.JSONDecodeError:
        raise ValueError("The AI reply could not be read. Please try the sentence again.")
    return validate_parsed(data, now_pk=now_pk)
