"""Supabase helpers for CampusGuide AI Agent.

Uses only the Supabase URL + anon/publishable key from Streamlit secrets.
Row Level Security ensures each student only accesses their own rows;
database requests after login carry the student's access token.
Never put the Supabase service role key in this app.
"""

import json
import urllib.error
import urllib.request

import streamlit as st
from supabase import create_client


def _client():
    return create_client(st.secrets["SUPABASE_URL"], st.secrets["SUPABASE_ANON_KEY"])


def _authed_client(access_token):
    client = _client()
    client.postgrest.auth(access_token)
    return client


def sign_up(full_name, email, password):
    return _client().auth.sign_up(
        {
            "email": email,
            "password": password,
            "options": {"data": {"full_name": full_name}},
        }
    )


def resend_confirmation(email):
    """Resend the Supabase sign-up confirmation email."""
    return _client().auth.resend({"type": "signup", "email": email})


def refresh_session(refresh_token):
    return _client().auth.refresh_session(refresh_token)


def reset_password(email):
    """Ask Supabase to email a password-recovery link/code.

    Sending the email is only step 1. The student still needs a screen in
    CampusGuide to set the new password: verify_recovery_code() below is
    that step 2 when the email template contains the {{ .Token }} code.
    """
    return _client().auth.reset_password_for_email(email)


def verify_recovery_code(email, code):
    """Exchange the emailed recovery code for a signed-in session."""
    return _client().auth.verify_otp(
        {"email": email, "token": code.strip(), "type": "recovery"}
    )


def update_password(access_token, new_password):
    """Set a new password for the user who owns access_token.

    Uses Supabase Auth's update-user endpoint directly, so it works with a
    recovery session or a normal logged-in session without depending on
    client-side session storage (which Streamlit does not have).
    """
    url = st.secrets["SUPABASE_URL"].rstrip("/") + "/auth/v1/user"
    request = urllib.request.Request(
        url,
        data=json.dumps({"password": new_password}).encode("utf-8"),
        headers={
            "apikey": st.secrets["SUPABASE_ANON_KEY"],
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json",
        },
        method="PUT",
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.loads(response.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        try:
            parsed = json.loads(detail)
            detail = (
                parsed.get("msg")
                or parsed.get("message")
                or parsed.get("error_description")
                or detail
            )
        except (ValueError, AttributeError):
            pass
        raise RuntimeError(f"Supabase could not update the password: {detail}") from exc


def sign_in(email, password):
    return _client().auth.sign_in_with_password(
        {"email": email, "password": password}
    )


def upsert_profile(access_token, user_id, email, full_name=""):
    data = {"id": user_id, "email": email, "timezone": "Asia/Karachi"}
    if full_name:
        data["full_name"] = full_name
    return _authed_client(access_token).table("profiles").upsert(data).execute()


def fetch_tasks(access_token):
    response = (
        _authed_client(access_token)
        .table("tasks")
        .select("*")
        .order("deadline")
        .execute()
    )
    return response.data or []


def create_task(access_token, user_id, task):
    """Insert one task for the logged-in student and return the new row."""
    data = {**task, "user_id": user_id, "status": "pending"}
    response = _authed_client(access_token).table("tasks").insert(data).execute()
    return (response.data or [None])[0]


def create_reminders(access_token, user_id, task_id, reminders):
    """Insert reminder rows: [{'remind_before_minutes': int, 'scheduled_for': iso}]."""
    if not reminders:
        return []
    rows = [
        {**reminder, "task_id": task_id, "user_id": user_id, "status": "pending"}
        for reminder in reminders
    ]
    response = _authed_client(access_token).table("reminders").insert(rows).execute()
    return response.data or []


def set_task_status(access_token, task_id, status):
    return (
        _authed_client(access_token)
        .table("tasks")
        .update({"status": status})
        .eq("id", task_id)
        .execute()
    )


def delete_task(access_token, task_id):
    # Reminders for this task are removed automatically (on delete cascade).
    return (
        _authed_client(access_token)
        .table("tasks")
        .delete()
        .eq("id", task_id)
        .execute()
    )


def fetch_reminders(access_token):
    """Return the logged-in student's reminders, soonest first."""
    response = (
        _authed_client(access_token)
        .table("reminders")
        .select("*")
        .order("scheduled_for")
        .execute()
    )
    return response.data or []
