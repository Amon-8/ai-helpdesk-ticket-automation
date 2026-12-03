
import json
import subprocess
import sys
from pathlib import Path
from getpass import getpass
from html.parser import HTMLParser
from datetime import datetime, timezone

import pymysql


class HTMLCleaner(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, text):
        self.parts.append(text)

    def clean(self):
        return " ".join(" ".join(self.parts).split())


storage = Path(".local")
storage.mkdir(exist_ok=True)

state_file = storage / "osticket_sync_state.json"
batch_file = storage / "osticket_batch.jsonl"

# Start at ticket ID 2 because ID 3 is our known test ticket.
last_id = 2

if state_file.exists():
    last_id = json.loads(
        state_file.read_text(encoding="utf-8")
    )["last_ticket_id"]

password = getpass("AI database reader password: ")

db = pymysql.connect(
    host="127.0.0.1",
    port=3307,
    user="ai_ticket_reader",
    password=password,
    database="osticket",
    charset="utf8mb4",
    connect_timeout=5,
    read_timeout=10
)

try:
    with db.cursor() as cursor:
        cursor.execute("""
            SELECT
                t.ticket_id,
                t.number,
                c.subject,
                (
                    SELECT e.body
                    FROM ost_thread th
                    JOIN ost_thread_entry e
                        ON e.thread_id = th.id
                    WHERE th.object_type = 'T'
                      AND th.object_id = t.ticket_id
                      AND e.type = 'M'
                    ORDER BY e.id
                    LIMIT 1
                ) AS body
            FROM ost_ticket t
            JOIN ost_ticket__cdata c
                ON c.ticket_id = t.ticket_id
            WHERE t.ticket_id > %s
            ORDER BY t.ticket_id ASC
            LIMIT 10
        """, (last_id,))
        rows = cursor.fetchall()
finally:
    db.close()

tickets = []
new_checkpoint = last_id

for ticket_id, number, subject, body in rows:
    if not body or not subject:
        print(f"Ticket {number} is incomplete; retry later.")
        break

    cleaner = HTMLCleaner()
    cleaner.feed(body)

    tickets.append({
        "id": f"OST-{number}",
        "submitted_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "name": "osTicket Lab User",
        "email": "ticket@example.invalid",
        "subject": subject,
        "message": cleaner.clean()
    })

    new_checkpoint = ticket_id

if not tickets:
    print("No new tickets to process.")
    sys.exit(0)

with batch_file.open("w", encoding="utf-8") as file:
    for ticket in tickets:
        file.write(json.dumps(ticket) + "\n")

print(f"Collected {len(tickets)} ticket(s).")

subprocess.run([
    sys.executable,
    "pipeline.py",
    "ingest",
    "--file", str(batch_file),
    "--ai",
    "--model", "qwen3:8b"
], check=True)

state_file.write_text(
    json.dumps({"last_ticket_id": new_checkpoint}),
    encoding="utf-8"
)

print("Ticket sync completed.")
