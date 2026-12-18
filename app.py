"""CampusGuide AI Agent — Dashboard v2.

Navbar modules: Dashboard, Add Task, My Tasks, Reminders.
Manual + Groq AI task creation, custom notification timing,
task table/cards, and complete/reopen/delete.
Deadlines are entered and displayed in Pakistan time.
"""

from datetime import date, datetime, time, timedelta, timezone
from html import escape
from zoneinfo import ZoneInfo

import streamlit as st
from dateutil import parser as date_parser

import agent
import db

try:
    import extra_streamlit_components as stx
except Exception:
    stx = None

PAKISTAN_TZ = ZoneInfo("Asia/Karachi")
# Automatic reminders for EVERY task, as requested:
# 2 hours, 1 hour 30 minutes, 1 hour, and 30 minutes before the deadline.
REMINDER_OPTIONS = {
    "2 hours before": 120,
    "1 hour 30 minutes before": 90,
    "1 hour before": 60,
    "30 minutes before": 30,
}
TYPE_ICONS = {
    "assignment": "📝",
    "quiz": "🧠",
    "project": "🚀",
    "presentation": "🎤",
    "exam": "📚",
    "class": "🏫",
    "other": "📌",
}
PRIORITY_STYLE = {
    "high": ("#fb7185", "High"),
    "medium": ("#fbbf24", "Medium"),
    "low": ("#34d399", "Low"),
}

st.set_page_config(
    page_title="CampusGuide AI Agent",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

COOKIE_NAME = "campusguide_refresh_token"
cookie_manager = stx.CookieManager(key="campusguide_cookie_manager") if stx else None


def remember_login(refresh_token):
    """Remember this browser for 30 days without storing the password."""
    if cookie_manager is not None and refresh_token:
        try:
            cookie_manager.set(
                COOKIE_NAME,
                refresh_token,
                expires_at=datetime.now(timezone.utc) + timedelta(days=30),
                key="campusguide_remember_set",
            )
        except Exception:
            pass


def forget_login():
    if cookie_manager is not None:
        try:
            cookie_manager.delete(COOKIE_NAME, key="campusguide_remember_delete")
        except Exception:
            pass

st.markdown(
    """
    <style>
    .stApp {
        background:
            radial-gradient(circle at top left, rgba(45,212,191,.20), transparent 34rem),
            radial-gradient(circle at top right, rgba(99,102,241,.24), transparent 36rem),
            linear-gradient(145deg, #07111f 0%, #0b1728 48%, #101827 100%);
        color: #f8fafc;
    }
    .block-container { max-width: 1280px; padding-top: 2rem; padding-bottom: 3rem; }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, rgba(8,47,73,.96), rgba(15,23,42,.98));
        border-right: 1px solid rgba(148,163,184,.18);
    }
    .hero {
        padding: 2rem 2.2rem;
        border: 1px solid rgba(148,163,184,.22);
        border-radius: 28px;
        background: linear-gradient(120deg, rgba(13,148,136,.30), rgba(37,99,235,.24), rgba(124,58,237,.22));
        box-shadow: 0 24px 60px rgba(0,0,0,.28);
        margin-bottom: 1.4rem;
    }
    .hero h1 { font-size: clamp(2.2rem, 5vw, 4rem); line-height: 1.05; margin: 0 0 .7rem; }
    .hero p { color: #dbeafe; font-size: 1.08rem; margin: 0; max-width: 820px; }
    .eyebrow {
        display: inline-block; padding: .35rem .75rem; border-radius: 999px;
        background: rgba(45,212,191,.16); color: #5eead4;
        border: 1px solid rgba(45,212,191,.35); font-weight: 700;
        letter-spacing: .04em; text-transform: uppercase; font-size: .78rem;
        margin-bottom: 1rem;
    }
    .metric-card {
        min-height: 132px; padding: 1.25rem; border-radius: 22px;
        background: rgba(15,23,42,.72); border: 1px solid rgba(148,163,184,.20);
        box-shadow: 0 16px 38px rgba(0,0,0,.20);
    }
    .metric-icon { font-size: 1.7rem; }
    .metric-number { font-size: 2.5rem; font-weight: 850; line-height: 1; margin: .45rem 0 .25rem; }
    .metric-label { color: #cbd5e1; font-weight: 650; }
    .section-card {
        padding: 1.35rem 1.45rem; border-radius: 24px;
        background: rgba(15,23,42,.66); border: 1px solid rgba(148,163,184,.20);
        box-shadow: 0 18px 44px rgba(0,0,0,.20); margin-bottom: 1rem;
    }
    .section-title { font-size: 1.55rem; font-weight: 800; margin-bottom: .35rem; }
    .section-subtitle { color: #cbd5e1; margin-bottom: .4rem; }
    .task-card {
        padding: 1.1rem 1.2rem; border-radius: 20px; margin: .8rem 0 .45rem;
        background: linear-gradient(135deg, rgba(30,41,59,.92), rgba(15,23,42,.88));
        border: 1px solid rgba(148,163,184,.22);
        border-left: 6px solid #2dd4bf;
    }
    .task-title { font-size: 1.18rem; font-weight: 800; margin-bottom: .35rem; }
    .task-meta { color: #cbd5e1; line-height: 1.65; }
    .pill {
        display: inline-block; padding: .18rem .58rem; border-radius: 999px;
        background: rgba(148,163,184,.14); border: 1px solid rgba(148,163,184,.25);
        margin-right: .35rem; font-size: .84rem; font-weight: 700;
    }
    .empty {
        text-align: center; padding: 2.4rem 1.2rem; border-radius: 24px;
        border: 1px dashed rgba(94,234,212,.45); background: rgba(13,148,136,.10);
    }
    .empty-icon { font-size: 3rem; }
    div[data-testid="stForm"] {
        border: 1px solid rgba(94,234,212,.28); border-radius: 24px;
        padding: 1.25rem; background: rgba(15,23,42,.68);
        box-shadow: 0 18px 44px rgba(0,0,0,.20);
    }
    .stButton > button, .stFormSubmitButton > button {
        border-radius: 14px; font-weight: 750; min-height: 2.75rem;
    }
    .stFormSubmitButton > button {
        background: linear-gradient(90deg, #0d9488, #2563eb); color: white; border: 0;
    }
    input, textarea, [data-baseweb="select"] > div { border-radius: 12px !important; }
    [data-testid="stSidebar"] .stButton > button { text-align: left; justify-content: flex-start; }
    [data-testid="stDataFrame"] { border-radius: 18px; overflow: hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)


def hero(title, subtitle, eyebrow="CampusGuide AI Agent"):
    st.markdown(
        f"""
        <div class="hero">
            <div class="eyebrow">{escape(eyebrow)}</div>
            <h1>{escape(title)}</h1>
            <p>{escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def save_session(auth_response, full_name="", remember=True):
    user = auth_response.user
    session = auth_response.session
    if user is None or session is None:
        return False
    st.session_state["user_id"] = user.id
    st.session_state["user_email"] = user.email
    st.session_state["access_token"] = session.access_token
    st.session_state["refresh_token"] = getattr(session, "refresh_token", "")
    if remember:
        remember_login(st.session_state["refresh_token"])
    name = full_name or (user.user_metadata or {}).get("full_name", "")
    st.session_state["user_name"] = name
    db.upsert_profile(session.access_token, user.id, user.email, name)
    return True


def show_auth():
    hero(
        "🎓 Never miss a campus deadline again",
        "Assignments, quizzes, projects and presentations — organised in one "
        "beautiful dashboard, with email reminders before every deadline.",
        "Your personal student guide",
    )
    left, middle, right = st.columns([1, 1.35, 1])
    with middle:
        # Apply a requested switch (for example, Create account -> Sign in)
        # before creating the selector widget.
        if st.session_state.get("next_auth_mode"):
            st.session_state["auth_mode"] = st.session_state.pop("next_auth_mode")
        if st.session_state.get("pending_signin_email"):
            st.session_state["login_email"] = st.session_state.pop(
                "pending_signin_email"
            )
        auth_mode = st.radio(
            "Choose one",
            ["🔐 Sign in", "✨ Create account"],
            horizontal=True,
            key="auth_mode",
        )
        if st.session_state.pop("account_created_notice", False):
            st.success(
                "✅ Account created successfully. Now sign in with this account. "
                "Click the email field and choose your saved account so Chrome "
                "fills your password automatically."
            )
        if st.session_state.pop("already_registered_notice", False):
            st.warning(
                "⚠️ This email is already registered. Sign in with this account "
                "instead of creating another one."
            )
        if st.session_state.pop("confirmation_needed_notice", False):
            st.warning(
                "⚠️ Account created, but you cannot sign in yet: email "
                "confirmation is still ON in Supabase, so this account is "
                "not confirmed. CampusGuide owner: turn Confirm email OFF "
                "in Supabase → Authentication → Sign In / Providers → Email, "
                "then sign in here. Or confirm from the email Supabase sent."
            )
        pending_email = st.session_state.get("pending_confirmation_email")
        if pending_email:
            st.caption(f"Waiting for email confirmation for: {pending_email}")
            if st.button("📩 Resend confirmation email", key="resend_confirmation"):
                try:
                    db.resend_confirmation(pending_email)
                    st.success(
                        "Confirmation email requested again. Please check inbox, "
                        "spam, and All Mail in Gmail."
                    )
                except Exception as exc:
                    st.error(f"Could not resend confirmation email: {exc}")

        if auth_mode == "🔐 Sign in":
            with st.form("login_form"):
                email = st.text_input("Email — click here to choose your saved account", key="login_email")
                password = st.text_input(
                    "Password", type="password", key="login_password"
                )
                remember_me = st.checkbox(
                    "Remember me on this device for 30 days (optional)", value=False
                )
                submitted = st.form_submit_button("Sign in to my dashboard")
            if submitted:
                try:
                    if save_session(
                        db.sign_in(email.strip().lower(), password),
                        remember=remember_me,
                    ):
                        st.session_state.pop("just_logged_out", None)
                        st.success("Welcome back!")
                        st.rerun()
                    else:
                        st.error("Login failed. Please check your email and password.")
                except Exception as exc:
                    if "not confirmed" in str(exc).lower():
                        st.session_state["pending_confirmation_email"] = (
                            email.strip().lower()
                        )
                        st.session_state["confirmation_needed_notice"] = True
                        st.rerun()
                    st.error(f"Login failed: {exc}")

            with st.expander("Forgot your password?"):
                st.markdown("**Step 1 — Request a reset code**")
                st.caption(
                    "Enter your registered email. CampusGuide will request a "
                    "password-reset email from Supabase."
                )
                reset_email = st.text_input(
                    "Registered email", key="reset_email"
                )
                if st.button("Send password-reset email"):
                    if "@" not in reset_email:
                        st.error("Please write your registered email address.")
                    else:
                        try:
                            db.reset_password(reset_email.strip().lower())
                            st.success(
                                "If this email is registered, a password-reset "
                                "email has been requested. Check inbox and spam, "
                                "then complete Step 2 below with the code from "
                                "that email."
                            )
                        except Exception as exc:
                            st.error(f"Could not request password reset: {exc}")

                st.markdown("**Step 2 — Enter the code and choose a new password**")
                reset_code = st.text_input(
                    "Code from the reset email", key="reset_code"
                )
                new_password = st.text_input(
                    "New password (at least 6 characters)",
                    type="password",
                    key="reset_new_password",
                )
                confirm_new_password = st.text_input(
                    "Confirm new password",
                    type="password",
                    key="reset_confirm_password",
                )
                if st.button("Set new password"):
                    clean_reset_email = reset_email.strip().lower()
                    # Check the passwords BEFORE using the code: a code works
                    # only once, so a typing mistake must not waste it.
                    if "@" not in clean_reset_email:
                        st.error("Please write your registered email address above.")
                    elif not reset_code.strip():
                        st.error("Please enter the code from the reset email.")
                    elif len(new_password) < 6:
                        st.error("New password must be at least 6 characters.")
                    elif new_password != confirm_new_password:
                        st.error("Passwords do not match. Please type the same new password twice.")
                    else:
                        try:
                            recovery = db.verify_recovery_code(
                                clean_reset_email, reset_code
                            )
                            recovery_session = getattr(recovery, "session", None)
                            if recovery_session is None:
                                st.error(
                                    "That code did not work. Request a new reset "
                                    "email and use the newest code."
                                )
                            else:
                                db.update_password(
                                    recovery_session.access_token, new_password
                                )
                                # Sign in with the new password to prove it
                                # works and to get fresh session tokens.
                                if save_session(
                                    db.sign_in(clean_reset_email, new_password),
                                    remember=False,
                                ):
                                    st.success(
                                        "Password changed. Welcome back to CampusGuide!"
                                    )
                                    st.rerun()
                                else:
                                    st.error(
                                        "Password changed, but automatic login "
                                        "failed. Please log in with your new password."
                                    )
                        except Exception as exc:
                            st.error(f"Could not reset password: {exc}")
                st.caption(
                    "If no reset email arrives, email reset is not ready yet "
                    "on this CampusGuide — do not keep requesting codes. "
                    "Remember me and Chrome's saved password protect you "
                    "meanwhile. Tip: when Chrome asks to save your "
                    "CampusGuide password, click Save. CampusGuide itself "
                    "never stores your password."
                )

        else:
            st.caption(
                "Create your account once. After creating it, CampusGuide will "
                "take you to Sign in — it will not enter the dashboard directly."
            )
            with st.form("signup_form"):
                full_name = st.text_input("Full name", key="signup_name")
                email = st.text_input("Email", key="signup_email")
                password = st.text_input(
                    "Create a password (at least 6 characters)",
                    type="password",
                    key="signup_password",
                )
                confirm_password = st.text_input(
                    "Confirm password", type="password", key="signup_confirm_password"
                )
                submitted = st.form_submit_button("Create my free account")

            if submitted:
                clean_name = full_name.strip()
                clean_email = email.strip().lower()
                if not clean_name:
                    st.error("Please write your full name.")
                elif "@" not in clean_email or "." not in clean_email.split("@")[-1]:
                    st.error("Please write a valid email address.")
                elif len(password) < 6:
                    st.error("Password must be at least 6 characters.")
                elif password != confirm_password:
                    st.error("Passwords do not match. Please type the same password twice.")
                else:
                    try:
                        response = db.sign_up(clean_name, clean_email, password)
                        user = getattr(response, "user", None)
                        identities = getattr(user, "identities", None) if user else None
                        # Supabase returns an empty identities list when the email
                        # is already registered and confirmation is enabled.
                        if user is not None and identities == []:
                            st.session_state["pending_signin_email"] = clean_email
                            st.session_state["already_registered_notice"] = True
                            st.session_state.pop("pending_confirmation_email", None)
                            st.session_state["next_auth_mode"] = "🔐 Sign in"
                            st.rerun()
                        elif getattr(response, "session", None) is None:
                            # No session means Supabase Confirm email is
                            # still ON: the account exists but sign-in will
                            # fail until it is confirmed (or the owner turns
                            # Confirm email OFF). Say so honestly instead of
                            # "now sign in", and keep Resend visible on the
                            # Sign in screen.
                            st.session_state["pending_signin_email"] = clean_email
                            st.session_state["confirmation_needed_notice"] = True
                            st.session_state["pending_confirmation_email"] = clean_email
                            st.session_state["next_auth_mode"] = "🔐 Sign in"
                            st.rerun()
                        else:
                            # Do NOT enter the dashboard directly. Send the
                            # student to Sign in with the email already filled.
                            st.session_state["pending_signin_email"] = clean_email
                            st.session_state["account_created_notice"] = True
                            st.session_state.pop(
                                "pending_confirmation_email", None
                            )
                            st.session_state["next_auth_mode"] = "🔐 Sign in"
                            st.rerun()
                    except Exception as exc:
                        message = str(exc)
                        lower = message.lower()
                        if "already registered" in lower or "already exists" in lower:
                            st.session_state["pending_signin_email"] = clean_email
                            st.session_state["already_registered_notice"] = True
                            st.session_state.pop("pending_confirmation_email", None)
                            st.session_state["next_auth_mode"] = "🔐 Sign in"
                            st.rerun()
                        elif "rate limit" in lower or "too many" in lower:
                            st.error(
                                "Too many confirmation emails were requested. "
                                "Please wait a few minutes and try again."
                            )
                        else:
                            st.error(f"Sign-up failed: {message}")


def parse_deadline(value):
    try:
        parsed = date_parser.isoparse(str(value))
    except Exception:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def relative_deadline(deadline, now):
    if deadline is None:
        return "No deadline"
    seconds = (deadline - now).total_seconds()
    if seconds < 0:
        days = abs(seconds) / 86400
        return "Overdue" if days < 1 else f"{int(days)} day(s) overdue"
    if seconds < 3600:
        return f"In {max(1, int(seconds // 60))} minute(s)"
    if seconds < 86400:
        return f"In {int(seconds // 3600)} hour(s)"
    days = int(seconds // 86400)
    return "Tomorrow" if days == 1 else f"In {days} day(s)"


CUSTOM_UNIT_MINUTES = {"minutes": 1, "hours": 60, "days": 1440, "weeks": 10080}



def time_picker_12h(container, label, default, key):
    """Clear 12-hour time picker with explicit AM/PM selection."""
    container.markdown(f"**{label}**")
    default_hour = default.hour % 12 or 12
    default_period = "AM" if default.hour < 12 else "PM"
    col_hour, col_minute, col_period = container.columns(3)
    hour = col_hour.selectbox(
        "Hour", list(range(1, 13)), index=default_hour - 1,
        key=f"{key}_hour",
    )
    minute = col_minute.number_input(
        "Minute", min_value=0, max_value=59, value=default.minute, step=1,
        key=f"{key}_minute",
    )
    period = col_period.selectbox(
        "AM / PM", ["AM", "PM"], index=0 if default_period == "AM" else 1,
        key=f"{key}_period",
    )
    hour_24 = hour % 12 + (12 if period == "PM" else 0)
    selected = time(hour_24, int(minute))
    container.caption(f"Selected: {selected:%I:%M %p} Pakistan time")
    return selected

def reminder_selector(prefix):
    """Automatic reminders for every task, plus optional own-pace extra."""
    st.markdown("#### 🔔 Step 3 — CampusGuide will remind you automatically")
    st.success(
        "✅ Every task automatically gets 4 email reminders: "
        "**2 hours before, 1 hour 30 minutes before, 1 hour before, "
        "and 30 minutes before the deadline.**"
    )
    st.caption(
        "You do not need to select these. If a reminder time has already "
        "passed when you save the task, CampusGuide skips only that one."
    )

    # Automatic defaults are always included.
    preset_labels = list(REMINDER_OPTIONS)
    use_custom = False
    custom_minutes = 2 * CUSTOM_UNIT_MINUTES["days"]
    use_exact = False
    exact_at = datetime.combine(
        (datetime.now(PAKISTAN_TZ) + timedelta(days=1)).date(),
        time(9, 0), tzinfo=PAKISTAN_TZ,
    )

    mode = st.radio(
        "Add one extra reminder at your own pace? (optional)",
        ["No extra reminder", "⏱️ My own pace", "📅 Exact date & time"],
        horizontal=True,
        key=f"{prefix}_reminder_mode",
        help="The 4 automatic reminders above are always included.",
    )

    if mode == "⏱️ My own pace":
        use_custom = True
        col1, col2 = st.columns(2)
        custom_amount = col1.number_input(
            "Extra reminder: remind me this much before the deadline",
            min_value=1, max_value=10080, value=1, step=1,
            key=f"{prefix}_custom_amount",
        )
        custom_unit = col2.selectbox(
            "Unit", list(CUSTOM_UNIT_MINUTES), index=2,
            key=f"{prefix}_custom_unit",
        )
        custom_minutes = int(custom_amount) * CUSTOM_UNIT_MINUTES[custom_unit]
        st.info(
            "📧 Automatic reminders + one extra email "
            f"{int(custom_amount)} {custom_unit} before the deadline."
        )
    elif mode == "📅 Exact date & time":
        use_exact = True
        col1, col2 = st.columns(2)
        exact_date = col1.date_input(
            "Extra notification date",
            value=(datetime.now(PAKISTAN_TZ) + timedelta(days=1)).date(),
            key=f"{prefix}_exact_date",
        )
        exact_time = time_picker_12h(
            col2, "Extra notification time", time(9, 0),
            key=f"{prefix}_exact_time",
        )
        exact_at = datetime.combine(exact_date, exact_time, tzinfo=PAKISTAN_TZ)
        st.info(
            "📧 Automatic reminders + one extra email on "
            f"{exact_at:%d %b %Y} at {exact_at:%I:%M %p} Pakistan time."
        )
    else:
        st.info(
            "📧 CampusGuide will email you 2 hours, 1 hour 30 minutes, "
            "1 hour, and 30 minutes before the deadline."
        )

    return {
        "preset_labels": preset_labels,
        "use_custom": use_custom,
        "custom_minutes": custom_minutes,
        "use_exact": use_exact,
        "exact_at": exact_at,
    }


def build_reminder_rows(deadline_pk, selection):
    """Validate reminder choices. Returns (rows, skipped_count)."""
    minutes_values = [REMINDER_OPTIONS[label] for label in selection["preset_labels"]]
    if selection["use_custom"]:
        minutes_values.append(selection["custom_minutes"])
    if selection["use_exact"]:
        exact_at = selection["exact_at"]
        if exact_at <= datetime.now(PAKISTAN_TZ):
            raise ValueError("Your exact notification time is in the past.")
        if exact_at >= deadline_pk:
            raise ValueError("Your exact notification must be before the deadline.")
        minutes_values.append(round((deadline_pk - exact_at).total_seconds() / 60))

    rows = []
    skipped = 0
    now_pk = datetime.now(PAKISTAN_TZ)
    for minutes in sorted(set(minutes_values), reverse=True):
        scheduled = deadline_pk - timedelta(minutes=minutes)
        if scheduled <= now_pk:
            skipped += 1
            continue
        rows.append(
            {
                "remind_before_minutes": minutes,
                "scheduled_for": scheduled.astimezone(timezone.utc).isoformat(),
            }
        )
    return rows, skipped


def save_task_with_reminders(title, task_type, subject, description,
                             deadline_pk, priority, reminder_selection):
    """Save one confirmed task plus reminders. Returns skipped count."""
    reminder_rows, skipped = build_reminder_rows(deadline_pk, reminder_selection)
    task = db.create_task(
        st.session_state["access_token"],
        st.session_state["user_id"],
        {
            "title": title.strip(),
            "task_type": task_type,
            "subject": subject.strip() or None,
            "description": description.strip() or None,
            "deadline": deadline_pk.astimezone(timezone.utc).isoformat(),
            "priority": priority,
        },
    )
    db.create_reminders(
        st.session_state["access_token"],
        st.session_state["user_id"],
        task["id"],
        reminder_rows,
    )
    return skipped


def show_ai_quick_add():
    st.markdown(
        """
        <div class="section-card">
            <div class="section-title">🤖 Add with AI</div>
            <div class="section-subtitle">
                Write one sentence. CampusGuide will understand it, show you
                a draft, and save it only after you confirm.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.form("ai_quick_add_form"):
        sentence = st.text_area(
            "Your task in one sentence",
            placeholder="e.g. ML quiz Friday 10 AM  ·  kal 2 baje Physics assignment submit karna hai",
        )
        submitted = st.form_submit_button("🧠 Understand with AI")

    if submitted:
        try:
            with st.spinner("CampusGuide is understanding your task…"):
                draft = agent.parse_task_text(
                    sentence,
                    st.secrets.get("GROQ_API_KEY", ""),
                    st.secrets.get("GROQ_MODEL", "openai/gpt-oss-120b"),
                )
            st.session_state["ai_draft"] = draft
        except Exception as exc:
            st.session_state.pop("ai_draft", None)
            st.error(str(exc))

    draft = st.session_state.get("ai_draft")
    if not draft:
        st.caption("Tip: always include the day and time, like “Friday 10 AM”.")
        return

    st.success("I understood this. Please check it before saving:")
    types = ["assignment", "quiz", "project", "presentation", "exam", "class", "other"]
    st.markdown("#### ✏️ Step 1 — Check the task")
    title = st.text_input(
        "What do you need to complete? *", value=draft["title"],
        placeholder="e.g. Machine Learning quiz", key="ai_title",
    )
    col1, col2 = st.columns(2)
    task_type = col1.selectbox(
        "Task type", types, index=types.index(draft["task_type"]),
        format_func=lambda value: f"{TYPE_ICONS[value]} {value.title()}",
        key="ai_task_type",
    )
    subject = col2.text_input(
        "Subject (optional)", value=draft["subject"] or "",
        placeholder="e.g. Machine Learning", key="ai_subject",
    )
    description = st.text_area(
        "Anything important? (optional)", value=draft["description"] or "",
        placeholder="Room, chapters, submission instructions…", key="ai_description",
    )
    st.markdown("#### ⏰ Step 2 — When is it due?")
    col3, col4 = st.columns(2)
    deadline_date = col3.date_input(
        "Deadline date", value=draft["deadline"].date(), key="ai_deadline_date"
    )
    deadline_time = time_picker_12h(
        col4, "Deadline time (Pakistan)", draft["deadline"].time(),
        key="ai_deadline_time",
    )
    priority = st.radio(
        "How important is it?", ["low", "medium", "high"],
        index=["low", "medium", "high"].index(draft["priority"]),
        horizontal=True, key="ai_priority",
        format_func=lambda value: {"low": "🟢 Low", "medium": "🟡 Medium", "high": "🔴 High"}[value],
    )
    reminder_selection = reminder_selector("ai")
    deadline_preview = datetime.combine(deadline_date, deadline_time, tzinfo=PAKISTAN_TZ)
    st.success(
        f"📌 Ready to save: **{title.strip() or 'Untitled task'}** — due "
        f"{deadline_preview:%d %b %Y} at {deadline_preview:%I:%M %p} Pakistan time."
    )
    col_save, col_discard = st.columns(2)
    save = col_save.button("✅ Confirm and save task", type="primary", use_container_width=True)
    discard = col_discard.button("🗑 Discard draft", use_container_width=True)

    if discard:
        st.session_state.pop("ai_draft", None)
        st.rerun()
    if not save:
        return
    if not title.strip():
        st.error("Please write a title for the task.")
        return
    deadline_pk = datetime.combine(deadline_date, deadline_time, tzinfo=PAKISTAN_TZ)
    if deadline_pk <= datetime.now(PAKISTAN_TZ):
        st.error("That deadline is in the past. Please choose a future date and time.")
        return
    try:
        skipped = save_task_with_reminders(
            title, task_type, subject, description,
            deadline_pk, priority, reminder_selection,
        )
    except Exception as exc:
        st.error(f"Could not save the task: {exc}")
        return
    st.session_state.pop("ai_draft", None)
    message = f"Added: {title.strip()} — {deadline_pk:%d %b %Y, %I:%M %p} Pakistan time."
    if skipped:
        message += f" {skipped} reminder(s) were skipped because their time had already passed."
    st.success(message)
    st.session_state["page"] = "My Tasks"
    st.rerun()


def show_add_task_form():
    st.markdown(
        """
        <div class="section-card">
            <div class="section-title">➕ Add a new task</div>
            <div class="section-subtitle">
                Three easy steps: write the task, choose the deadline,
                then choose when CampusGuide should email you.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    version = st.session_state.get("manual_form_version", 0)
    prefix = f"manual_{version}"

    st.markdown("#### ✏️ Step 1 — What do you need to complete?")
    title = st.text_input(
        "Task title *", placeholder="e.g. Machine Learning quiz",
        key=f"{prefix}_title",
        help="Write it the way your teacher announced it.",
    )
    col1, col2 = st.columns(2)
    task_type = col1.selectbox(
        "Task type",
        ["assignment", "quiz", "project", "presentation", "exam", "class", "other"],
        format_func=lambda value: f"{TYPE_ICONS[value]} {value.title()}",
        key=f"{prefix}_task_type",
    )
    subject = col2.text_input(
        "Subject (optional)", placeholder="e.g. Machine Learning",
        key=f"{prefix}_subject",
    )
    description = st.text_area(
        "Anything important? (optional)",
        placeholder="Room, chapters, submission instructions…",
        key=f"{prefix}_description",
    )

    st.markdown("#### ⏰ Step 2 — When is it due?")
    today_pk = datetime.now(PAKISTAN_TZ).date()
    quick_day = st.radio(
        "Deadline day", ["Today", "Tomorrow", "Choose a date"],
        index=1, horizontal=True, key=f"{prefix}_quick_day",
    )
    col3, col4 = st.columns(2)
    if quick_day == "Choose a date":
        deadline_date = col3.date_input(
            "Deadline date", value=today_pk + timedelta(days=1),
            min_value=today_pk, key=f"{prefix}_deadline_date",
        )
    else:
        deadline_date = today_pk if quick_day == "Today" else today_pk + timedelta(days=1)
        col3.info(f"📅 Deadline date: {deadline_date:%A, %d %b %Y}")
    deadline_time = time_picker_12h(
        col4, "Deadline time (Pakistan)", time(23, 59),
        key=f"{prefix}_deadline_time",
    )
    priority = st.radio(
        "How important is it?", ["low", "medium", "high"], index=1,
        horizontal=True, key=f"{prefix}_priority",
        format_func=lambda value: {"low": "🟢 Low", "medium": "🟡 Medium", "high": "🔴 High"}[value],
    )

    reminder_selection = reminder_selector(prefix)
    deadline_pk = datetime.combine(deadline_date, deadline_time, tzinfo=PAKISTAN_TZ)

    if title.strip():
        st.success(
            f"📌 Ready to save: **{title.strip()}** — due {deadline_pk:%d %b %Y} "
            f"at {deadline_pk:%I:%M %p} Pakistan time."
        )
    else:
        st.info("👆 Write a task title above, then save it with the button below.")
    if deadline_pk <= datetime.now(PAKISTAN_TZ):
        st.warning("⚠️ This deadline is already in the past. Please choose a future date or time.")

    submitted = st.button(
        "✨ Save task & set my reminders", type="primary", use_container_width=True
    )
    if not submitted:
        return
    if not title.strip():
        st.error("Please write a title for the task.")
        return
    if deadline_pk <= datetime.now(PAKISTAN_TZ):
        st.error("That deadline is in the past. Please choose a future date and time.")
        return

    try:
        skipped = save_task_with_reminders(
            title, task_type, subject, description,
            deadline_pk, priority, reminder_selection,
        )
    except Exception as exc:
        st.error(f"Could not add the task: {exc}")
        return

    st.session_state["manual_form_version"] = version + 1
    message = f"Added: {title.strip()} — {deadline_pk:%d %b %Y, %I:%M %p} Pakistan time."
    if skipped:
        message += f" {skipped} reminder(s) were skipped because their time had already passed."
    st.success(message)
    st.session_state["page"] = "My Tasks"
    st.rerun()

def show_task(task, now):
    deadline = parse_deadline(task.get("deadline"))
    when = (
        deadline.astimezone(PAKISTAN_TZ).strftime("%d %b %Y · %I:%M %p")
        if deadline
        else "No deadline"
    )
    task_type = task.get("task_type", "other")
    priority = task.get("priority", "medium")
    priority_color, priority_label = PRIORITY_STYLE.get(
        priority, PRIORITY_STYLE["medium"]
    )
    subject = escape(task["subject"]) if task.get("subject") else "General"
    description = (
        f"<div class='task-meta'>{escape(task['description'])}</div>"
        if task.get("description")
        else ""
    )

    st.markdown(
        f"""
        <div class="task-card">
            <div class="task-title">{TYPE_ICONS.get(task_type, '📌')} {escape(task.get('title', 'Untitled'))}</div>
            <div>
                <span class="pill">{escape(task_type.title())}</span>
                <span class="pill">{subject}</span>
                <span class="pill" style="color:{priority_color}">{priority_label} priority</span>
            </div>
            <div class="task-meta">🗓️ {when} &nbsp;·&nbsp; ⏳ {relative_deadline(deadline, now)}</div>
            {description}
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2)
    done = task.get("status") == "completed"
    if col1.button(
        "↩ Reopen" if done else "✅ Mark completed",
        key=f"status-{task['id']}",
        use_container_width=True,
    ):
        db.set_task_status(
            st.session_state["access_token"],
            task["id"],
            "pending" if done else "completed",
        )
        st.rerun()
    if col2.button("🗑 Delete", key=f"delete-{task['id']}", use_container_width=True):
        db.delete_task(st.session_state["access_token"], task["id"])
        st.rerun()


def metric_card(column, icon, number, label):
    with column:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-icon">{icon}</div>
                <div class="metric-number">{number}</div>
                <div class="metric-label">{escape(label)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )


def group_tasks(tasks, now):
    groups = {"overdue": [], "due_soon": [], "due_week": [], "later": [], "completed": []}
    for task in tasks:
        deadline = parse_deadline(task.get("deadline"))
        if task.get("status") == "completed":
            groups["completed"].append(task)
        elif deadline is not None and deadline < now:
            groups["overdue"].append(task)
        elif deadline is not None and deadline < now + timedelta(days=1):
            groups["due_soon"].append(task)
        elif deadline is not None and deadline < now + timedelta(days=7):
            groups["due_week"].append(task)
        else:
            groups["later"].append(task)
    return groups


def show_overview(tasks, groups, now, name):
    hero(
        f"Welcome back, {name} 👋",
        "Your dashboard overview: urgent work first, then everything coming next.",
        "Dashboard · Pakistan time",
    )
    cols = st.columns(4)
    metric_card(cols[0], "🔴", len(groups["overdue"]), "Overdue")
    metric_card(cols[1], "🟠", len(groups["due_soon"]), "Due soon")
    metric_card(cols[2], "🟡", len(groups["due_week"]), "This week")
    metric_card(cols[3], "✅", len(groups["completed"]), "Completed")
    st.write("")

    col1, col2 = st.columns(2)
    if col1.button("➕ Add a task", type="primary", use_container_width=True):
        st.session_state["page"] = "Add Task"
        st.rerun()
    if col2.button("🗂️ View all tasks", use_container_width=True):
        st.session_state["page"] = "My Tasks"
        st.rerun()

    st.subheader("⏭️ Coming next")
    upcoming = [t for t in tasks if t.get("status") != "completed"][:5]
    if not upcoming:
        st.info("No upcoming tasks. Use Add Task in the navbar to add your next deadline.")
        return
    for task in upcoming:
        show_task(task, now)


def show_add_page():
    hero(
        "➕ Add Task",
        "Add manually with full control, or write one sentence and let AI prepare the draft.",
        "Add Task module",
    )
    left, middle, right = st.columns([0.35, 1.6, 0.35])
    with middle:
        ai_tab, manual_tab = st.tabs(["🤖 Add with AI", "✍️ Add manually"])
        with ai_tab:
            show_ai_quick_add()
        with manual_tab:
            show_add_task_form()


def task_table_rows(tasks, now):
    rows = []
    for task in tasks:
        deadline = parse_deadline(task.get("deadline"))
        rows.append(
            {
                "Task": task.get("title", "Untitled"),
                "Type": task.get("task_type", "other").title(),
                "Subject": task.get("subject") or "General",
                "Deadline (Pakistan)": (
                    deadline.astimezone(PAKISTAN_TZ).strftime("%d %b %Y · %I:%M %p")
                    if deadline else "—"
                ),
                "When": relative_deadline(deadline, now),
                "Priority": task.get("priority", "medium").title(),
                "Status": task.get("status", "pending").title(),
            }
        )
    return rows


def show_tasks_page(tasks, groups, now):
    hero(
        "🗂️ My Tasks",
        "All assignments, quizzes, projects and presentations in one table, with cards below for actions.",
        "My Tasks module",
    )
    col1, col2, col3 = st.columns([1.6, 1, 1])
    search = col1.text_input("Search tasks", placeholder="Title or subject…")
    type_filter = col2.selectbox(
        "Type", ["All types"] + [t.title() for t in TYPE_ICONS]
    )
    status_filter = col3.selectbox("Status", ["All", "Pending", "Completed"])

    filtered = []
    for task in tasks:
        haystack = f"{task.get('title', '')} {task.get('subject') or ''}".lower()
        if search.strip() and search.strip().lower() not in haystack:
            continue
        if type_filter != "All types" and task.get("task_type", "").title() != type_filter:
            continue
        if status_filter != "All" and task.get("status", "").title() != status_filter:
            continue
        filtered.append(task)

    if filtered:
        st.dataframe(task_table_rows(filtered, now), use_container_width=True, hide_index=True)
    else:
        st.info("No tasks match these filters.")
        return

    st.subheader("Task cards")
    filtered_ids = {task["id"] for task in filtered}
    for heading, key in [
        ("🔴 Overdue", "overdue"),
        ("🟠 Due soon", "due_soon"),
        ("🟡 Due this week", "due_week"),
        ("🔵 Later", "later"),
        ("✅ Completed", "completed"),
    ]:
        visible = [t for t in groups[key] if t["id"] in filtered_ids]
        if not visible:
            continue
        st.markdown(f"### {heading}")
        for task in visible:
            show_task(task, now)


def reminder_label(minutes):
    if minutes % 10080 == 0:
        return f"{minutes // 10080} week(s) before"
    if minutes % 1440 == 0:
        return f"{minutes // 1440} day(s) before"
    if minutes % 60 == 0:
        return f"{minutes // 60} hour(s) before"
    return f"{minutes} minute(s) before"


def show_reminders_page(tasks):
    hero(
        "🔔 Reminders",
        "Every email notification you scheduled, including your custom timings.",
        "Reminders module",
    )
    try:
        reminders = db.fetch_reminders(st.session_state["access_token"])
    except Exception as exc:
        st.error(f"Could not load reminders: {exc}")
        return
    if not reminders:
        st.info("No reminders scheduled yet. Add a task and choose your notification timing.")
        return
    task_titles = {task["id"]: task.get("title", "Untitled") for task in tasks}
    rows = []
    for reminder in reminders:
        scheduled = parse_deadline(reminder.get("scheduled_for"))
        rows.append(
            {
                "Task": task_titles.get(reminder.get("task_id"), "Deleted task"),
                "Notification time (Pakistan)": (
                    scheduled.astimezone(PAKISTAN_TZ).strftime("%d %b %Y · %I:%M %p")
                    if scheduled else "—"
                ),
                "Timing": reminder_label(reminder.get("remind_before_minutes", 0)),
                "Status": reminder.get("status", "pending").title(),
            }
        )
    st.dataframe(rows, use_container_width=True, hide_index=True)


def show_dashboard():
    name = st.session_state.get("user_name") or "Student"
    if "page" not in st.session_state:
        st.session_state["page"] = "Dashboard"

    with st.sidebar:
        st.markdown("## 🎓 CampusGuide")
        st.caption("Your deadlines, beautifully organised.")
        st.divider()
        st.markdown("### 🧭 Navbar")
        for page, label in [
            ("Dashboard", "🏠 Dashboard"),
            ("Add Task", "➕ Add Task"),
            ("My Tasks", "🗂️ My Tasks"),
            ("Reminders", "🔔 Reminders"),
        ]:
            if st.button(
                label,
                key=f"nav-{page}",
                type="primary" if st.session_state["page"] == page else "secondary",
                use_container_width=True,
            ):
                st.session_state["page"] = page
                st.rerun()
        st.divider()
        st.markdown(f"### 👋 {escape(name)}")
        st.caption(st.session_state.get("user_email", ""))
        st.info("💡 Tip: add a task as soon as a teacher announces it.")
        with st.expander("🔑 Change password"):
            st.caption(
                "You are already signed in, so this works without any email. "
                "Enter your current password first — this stops someone who "
                "found your remembered login from locking you out."
            )
            current_password = st.text_input(
                "Current password", type="password", key="change_current_password"
            )
            changed_password = st.text_input(
                "New password (at least 6 characters)",
                type="password",
                key="change_new_password",
            )
            confirm_changed_password = st.text_input(
                "Confirm new password",
                type="password",
                key="change_confirm_password",
            )
            if st.button("Change my password", use_container_width=True):
                if not current_password:
                    st.error("Please enter your current password.")
                elif len(changed_password) < 6:
                    st.error("New password must be at least 6 characters.")
                elif changed_password != confirm_changed_password:
                    st.error("Passwords do not match. Please type the same new password twice.")
                elif changed_password == current_password:
                    st.error("Your new password is the same as your current password.")
                else:
                    try:
                        # Prove the current password is correct before changing it.
                        verified = db.sign_in(
                            st.session_state.get("user_email", ""), current_password
                        )
                        verified_session = getattr(verified, "session", None)
                        if verified_session is None:
                            st.error("Current password is not correct.")
                        else:
                            db.update_password(
                                verified_session.access_token, changed_password
                            )
                            if save_session(
                                db.sign_in(
                                    st.session_state.get("user_email", ""),
                                    changed_password,
                                ),
                                remember=False,
                            ):
                                st.success(
                                    "Password changed. Use the new password next "
                                    "time you log in, and let Chrome save it."
                                )
                            else:
                                st.warning(
                                    "Password changed. Please log out and log in "
                                    "again with your new password."
                                )
                    except Exception as exc:
                        st.error(f"Could not change password: {exc}")
        if st.button("Log out", use_container_width=True):
            forget_login()
            # Do not let a not-yet-deleted Remember-me cookie sign the
            # student straight back in on the rerun after logout.
            st.session_state["restore_tried"] = True
            st.session_state["just_logged_out"] = True
            for key in ("user_id", "user_email", "user_name", "access_token", "refresh_token", "ai_draft", "page"):
                st.session_state.pop(key, None)
            st.rerun()

    try:
        tasks = db.fetch_tasks(st.session_state["access_token"])
    except Exception as exc:
        st.error(f"Could not load your tasks: {exc}")
        return

    now = datetime.now(timezone.utc)
    groups = group_tasks(tasks, now)
    page = st.session_state["page"]
    if page == "Add Task":
        show_add_page()
    elif page == "My Tasks":
        show_tasks_page(tasks, groups, now)
    elif page == "Reminders":
        show_reminders_page(tasks)
    else:
        show_overview(tasks, groups, now, name)

if "access_token" not in st.session_state and cookie_manager is not None:
    try:
        saved_refresh_token = cookie_manager.get(COOKIE_NAME)
    except Exception:
        saved_refresh_token = None
    if saved_refresh_token and not st.session_state.get("restore_tried") and not st.session_state.get("just_logged_out"):
        st.session_state["restore_tried"] = True
        try:
            save_session(db.refresh_session(saved_refresh_token), remember=True)
        except Exception:
            forget_login()

if "access_token" in st.session_state:
    show_dashboard()
else:
    show_auth()
