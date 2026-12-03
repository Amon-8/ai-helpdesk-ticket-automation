
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import streamlit as st


# ==========================================
# CONFIGURATION
# ==========================================

ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "tickets.sqlite3"

st.set_page_config(
    page_title="AI Helpdesk Dashboard",
    page_icon="🎫",
    layout="wide"
)

st.title("🎫 AI Helpdesk Dashboard")
st.caption("osTicket + Python + Ollama Qwen3 8B")
st.info(
    "Local AI-assisted IT support. "
    "All recommendations require technician review."
)


# ==========================================
# DATABASE FUNCTIONS
# ==========================================

if not DB.exists():
    st.error("Ticket database not found.")
    st.stop()


def load_tickets():
    with closing(sqlite3.connect(
        str(DB), timeout=10
    )) as conn:
        return pd.read_sql_query(
            "SELECT * FROM tickets ORDER BY created_at DESC",
            conn
        )


def initialise_history():
    with sqlite3.connect(DB, timeout=10) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS review_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id TEXT NOT NULL,
                reviewer TEXT NOT NULL,
                decision TEXT NOT NULL,
                previous_status TEXT,
                new_status TEXT NOT NULL,
                notes TEXT NOT NULL,
                reviewed_at TEXT NOT NULL
            )
        """)


def load_history(ticket_id):
    with closing(sqlite3.connect(
        str(DB), timeout=10
    )) as conn:
        return pd.read_sql_query("""
            SELECT reviewed_at, reviewer, decision,
                   notes, previous_status, new_status
            FROM review_history
            WHERE ticket_id = ?
            ORDER BY id DESC
        """, conn, params=(ticket_id,))


def clean(value):
    return "" if pd.isna(value) else str(value)


initialise_history()
df = load_tickets()


# ==========================================
# FILTERS
# ==========================================

st.sidebar.header("Ticket Filters")

priority_filter = st.sidebar.selectbox(
    "Priority",
    ["All"] + sorted(
        df["priority"].dropna().unique().tolist()
    )
)

category_filter = st.sidebar.selectbox(
    "Category",
    ["All"] + sorted(
        df["category"].dropna().unique().tolist()
    )
)

status_filter = st.sidebar.selectbox(
    "Review Status",
    ["All"] + sorted(
        df["status"].dropna().unique().tolist()
    )
)


def apply_filters(data):
    result = data.copy()

    if priority_filter != "All":
        result = result[
            result["priority"] == priority_filter
        ]

    if category_filter != "All":
        result = result[
            result["category"] == category_filter
        ]

    if status_filter != "All":
        result = result[
            result["status"] == status_filter
        ]

    return result


# ==========================================
# AUTOMATIC DASHBOARD REFRESH
# ==========================================

@st.fragment(run_every="30s")
def live_overview():
    live = load_tickets()

    priority = live["priority"].fillna("").str.lower()
    status = live["status"].fillna("").str.lower()
    duplicate = (
        live["duplicate_of"]
        .fillna("")
        .astype(str)
        .str.strip()
    )

    a, b, c, d = st.columns(4)

    a.metric("Total Tickets", len(live))
    b.metric(
        "Pending Review",
        int((status == "pending_review").sum())
    )
    c.metric(
        "High / Critical",
        int(priority.isin(["high", "critical"]).sum())
    )
    d.metric(
        "Possible Duplicates",
        int((duplicate != "").sum())
    )

    st.divider()
    st.subheader("Live Ticket Queue")
    st.caption("Automatically updates every 30 seconds.")

    latest = apply_filters(live)

    columns = [
        "id", "subject", "priority", "category",
        "team", "status", "analysis_source",
        "duplicate_of"
    ]

    st.dataframe(
        latest[columns],
        hide_index=True,
        width="stretch"
    )

    st.subheader("Ticket Analytics")

    left, right = st.columns(2)

    with left:
        st.write("Tickets by Priority")
        st.bar_chart(
            live["priority"]
            .fillna("Unknown")
            .value_counts()
        )

    with right:
        st.write("Tickets by Category")
        st.bar_chart(
            live["category"]
            .fillna("Unknown")
            .value_counts()
        )


live_overview()


# ==========================================
# TICKET INVESTIGATION
# ==========================================

st.divider()
st.subheader("AI Ticket Investigation")

st.caption(
    "The queue updates automatically. "
    "Use Reload Ticket Details to select newly "
    "imported tickets."
)

if st.button("Reload Ticket Details"):
    st.rerun()

filtered = apply_filters(df)

if filtered.empty:
    st.info("No tickets match the selected filters.")
    st.stop()

ticket_id = st.selectbox(
    "Select Ticket",
    filtered["id"].tolist()
)

ticket = filtered[
    filtered["id"] == ticket_id
].iloc[0]

st.write("**Subject:**", clean(ticket["subject"]))
st.write("**Priority:**", clean(ticket["priority"]))
st.write("**Category:**", clean(ticket["category"]))
st.write("**Suggested Team:**", clean(ticket["team"]))
st.write(
    "**AI Analysis Source:**",
    clean(ticket["analysis_source"])
)
st.write("**Review Status:**", clean(ticket["status"]))

if clean(ticket["duplicate_of"]):
    st.warning(
        "Possible duplicate of "
        + clean(ticket["duplicate_of"])
    )

st.markdown("### Original Request")
st.text_area(
    "User Message",
    value=clean(ticket["message"]),
    height=130,
    disabled=True
)

st.markdown("### AI Investigation Summary")
st.text_area(
    "AI Summary",
    value=clean(ticket["summary"]),
    height=130,
    disabled=True
)

st.markdown("### AI Draft Response")
st.text_area(
    "Draft Response — Not Sent",
    value=clean(ticket["draft_reply"]),
    height=170,
    disabled=True
)


# ==========================================
# SECURITY REVIEW GUIDANCE
# ==========================================

incident_text = (
    clean(ticket["subject"]) + " " +
    clean(ticket["message"])
).lower()

if (
    "mfa" in incident_text
    or "authenticator" in incident_text
    or "unexpected sign-in" in incident_text
):
    st.warning(
        "SECURITY REVIEW: Possible account compromise "
        "or MFA fatigue. Advise the user not to approve "
        "unexpected requests. Verify Microsoft Entra "
        "sign-in and MFA logs, investigate suspicious "
        "sessions and follow the organisation's "
        "incident-response procedures. Account or "
        "session containment requires authorised review."
    )


# ==========================================
# TECHNICIAN REVIEW
# ==========================================

st.divider()
st.subheader("Technician Review")

with st.form(key=f"review_{ticket_id}"):

    reviewer = st.text_input(
        "Reviewer",
        value="Lab Technician"
    )

    decision = st.radio(
        "Review Decision",
        ["Approve", "Request changes"],
        horizontal=True
    )

    notes = st.text_area(
        "Review Notes",
        height=120
    )

    submitted = st.form_submit_button(
        "Save Review Decision",
        type="primary"
    )


# ==========================================
# SAVE REVIEW
# ==========================================

if submitted:
    if not reviewer.strip() or not notes.strip():
        st.error(
            "Reviewer name and notes are required."
        )
    else:
        new_status = (
            "approved"
            if decision == "Approve"
            else "changes_requested"
        )

        with sqlite3.connect(DB, timeout=10) as conn:
            conn.execute("BEGIN IMMEDIATE")

            current = conn.execute(
                "SELECT status FROM tickets WHERE id = ?",
                (ticket_id,)
            ).fetchone()

            if current is None:
                st.error("Ticket no longer exists.")

            elif current[0] == new_status:
                st.warning(
                    "This ticket already has this review "
                    "status. No additional review was recorded."
                )

            else:
                previous_status = current[0]

                conn.execute("""
                    UPDATE tickets
                    SET status = ?
                    WHERE id = ?
                """, (new_status, ticket_id))

                conn.execute("""
                    INSERT INTO review_history (
                        ticket_id, reviewer, decision,
                        previous_status, new_status,
                        notes, reviewed_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    ticket_id,
                    reviewer.strip(),
                    decision,
                    previous_status,
                    new_status,
                    notes.strip(),
                    datetime.now(
                        timezone.utc
                    ).isoformat()
                ))

                conn.commit()
                st.rerun()


# ==========================================
# REVIEW HISTORY
# ==========================================

st.divider()
st.subheader("Review History")

history = load_history(ticket_id)

if history.empty:
    st.caption("No reviews recorded yet.")
else:
    st.dataframe(
        history,
        width="stretch",
        hide_index=True
    )

st.caption(
    "Review decisions are stored locally. "
    "No changes are sent to osTicket."
)
