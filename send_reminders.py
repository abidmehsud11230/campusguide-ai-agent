"""CampusGuide Step 6 — send due email reminders.

Run by GitHub Actions every 5 minutes. It reads due reminders from
Supabase with the secret/service-role key (environment variable only),
sends email through Resend, and marks each reminder sent/failed/cancelled.

Required environment variables:
    SUPABASE_URL
    SUPABASE_SERVICE_ROLE_KEY   (Supabase secret key — never in the app)
    RESEND_API_KEY
Optional:
    EMAIL_FROM                  (default: CampusGuide <onboarding@resend.dev>)
"""

import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from html import escape
from zoneinfo import ZoneInfo

from supabase import create_client

PAKISTAN_TZ = ZoneInfo("Asia/Karachi")


def require_env(name):
    value = os.environ.get(name, "").strip()
    if not value:
        raise RuntimeError(f"Missing environment variable: {name}")
    return value


def parse_time(value):
    if not value:
        return None
    parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def reminder_timing(minutes):
    if minutes % 10080 == 0:
        return f"{minutes // 10080} week(s) before the deadline"
    if minutes % 1440 == 0:
        return f"{minutes // 1440} day(s) before the deadline"
    if minutes % 60 == 0:
        return f"{minutes // 60} hour(s) before the deadline"
    return f"{minutes} minute(s) before the deadline"


def send_email(api_key, email_from, to_email, subject, html, text):
    payload = json.dumps(
        {
            "from": email_from,
            "to": [to_email],
            "subject": subject,
            "html": html,
            "text": text,
        }
    ).encode("utf-8")
    request = urllib.request.Request(
        "https://api.resend.com/emails",
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": "CampusGuide/1.0 (+https://github.com/abidmehsud11230/campusguide-ai-agent)",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Resend error {exc.code}: {body}") from exc


def main():
    supabase_url = require_env("SUPABASE_URL")
    service_key = require_env("SUPABASE_SERVICE_ROLE_KEY")
    resend_key = require_env("RESEND_API_KEY")
    email_from = os.environ.get(
        "EMAIL_FROM", "CampusGuide <onboarding@resend.dev>"
    ).strip()

    client = create_client(supabase_url, service_key)
    now = datetime.now(timezone.utc)

    response = (
        client.table("reminders")
        .select("*")
        .eq("status", "pending")
        .lte("scheduled_for", now.isoformat())
        .order("scheduled_for")
        .limit(100)
        .execute()
    )
    reminders = response.data or []
    print(f"Due reminders found: {len(reminders)}")

    sent = failed = cancelled = 0
    for reminder in reminders:
        reminder_id = reminder["id"]
        try:
            task_response = (
                client.table("tasks")
                .select("*")
                .eq("id", reminder["task_id"])
                .limit(1)
                .execute()
            )
            tasks = task_response.data or []
            if not tasks or tasks[0].get("status") == "completed":
                client.table("reminders").update(
                    {"status": "cancelled"}
                ).eq("id", reminder_id).execute()
                cancelled += 1
                continue

            task = tasks[0]
            profile_response = (
                client.table("profiles")
                .select("*")
                .eq("id", reminder["user_id"])
                .limit(1)
                .execute()
            )
            profiles = profile_response.data or []
            if not profiles or not profiles[0].get("email"):
                raise RuntimeError("Student profile email not found.")
            profile = profiles[0]

            deadline = parse_time(task.get("deadline"))
            deadline_text = (
                deadline.astimezone(PAKISTAN_TZ).strftime("%d %b %Y, %I:%M %p")
                if deadline
                else "No deadline set"
            )
            name = profile.get("full_name") or "Student"
            title = task.get("title") or "Untitled task"
            subject = task.get("subject") or "General"
            task_type = (task.get("task_type") or "task").title()
            timing = reminder_timing(reminder.get("remind_before_minutes", 0))

            email_subject = f"⏰ Reminder: {title} — {deadline_text}"
            text = (
                f"Assalamualaikum {name},\n\n"
                f"This is your CampusGuide reminder ({timing}).\n\n"
                f"Task: {title}\n"
                f"Type: {task_type}\n"
                f"Subject: {subject}\n"
                f"Deadline: {deadline_text} Pakistan time\n\n"
                "You have got this. Open CampusGuide to see your dashboard.\n"
            )
            html = f"""
            <div style="font-family:Arial,sans-serif;max-width:620px;margin:auto;
                        padding:28px;border-radius:20px;background:#0b1728;color:#f8fafc">
              <h1 style="margin:0 0 8px">🎓 CampusGuide Reminder</h1>
              <p style="color:#cbd5e1">Assalamualaikum {escape(name)}, this is your
              reminder ({escape(timing)}).</p>
              <div style="background:#13233a;border:1px solid #2dd4bf;border-radius:16px;padding:20px">
                <h2 style="margin-top:0">{escape(title)}</h2>
                <p><b>Type:</b> {escape(task_type)}<br>
                   <b>Subject:</b> {escape(subject)}<br>
                   <b>Deadline:</b> {escape(deadline_text)} Pakistan time</p>
              </div>
              <p style="color:#cbd5e1">You have got this. Open CampusGuide to see your dashboard.</p>
            </div>
            """

            result = send_email(
                resend_key, email_from, profile["email"],
                email_subject, html, text,
            )
            client.table("reminders").update(
                {"status": "sent", "sent_at": now.isoformat()}
            ).eq("id", reminder_id).execute()
            sent += 1
            print(f"Sent reminder {reminder_id}: {result.get('id', 'ok')}")
        except Exception as exc:
            failed += 1
            print(f"Failed reminder {reminder_id}: {exc}", file=sys.stderr)
            try:
                client.table("reminders").update(
                    {"status": "failed"}
                ).eq("id", reminder_id).execute()
            except Exception as update_exc:
                print(f"Could not mark failed: {update_exc}", file=sys.stderr)

    print(f"Done. Sent={sent}, Failed={failed}, Cancelled={cancelled}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
