
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from getpass import getpass
from html.parser import HTMLParser
from pathlib import Path

import pymysql


# Configuration
ROOT = Path(__file__).resolve().parent
LOCAL = ROOT / ".local"
LOCAL.mkdir(exist_ok=True)

STATE = LOCAL / "osticket_sync_state.json"
BATCH = LOCAL / "osticket_batch.jsonl"

INTERVAL = 60
MODEL = "qwen3:8b"


class HTMLCleaner(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, text):
        self.parts.append(text)

    def clean(self):
        return " ".join(" ".join(self.parts).split())


def get_checkpoint():
    if STATE.exists():
        data = json.loads(STATE.read_text(encoding="utf-8"))
        return int(data["last_ticket_id"])
    return 0


def save_checkpoint(ticket_id):
    temp = STATE.with_suffix(".json.tmp")
    temp.write_text(
        json.dumps({"last_ticket_id": ticket_id}),
        encoding="utf-8"
    )
    os.replace(temp, STATE)


def collect_tickets(password, last_id):
    connection = pymysql.connect(
        host="127.0.0.1",
        port=3307,
        user="ai_ticket_reader",
        password=password,
        database="osticket",
        charset="utf8mb4",
        connect_timeout=5,
        read_timeout=20
    )

    try:
        with connection.cursor() as cursor:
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
                LEFT JOIN ost_ticket__cdata c
                    ON c.ticket_id = t.ticket_id
                WHERE t.ticket_id > %s
                ORDER BY t.ticket_id ASC
                LIMIT 10
            """, (last_id,))

            return cursor.fetchall()
    finally:
        connection.close()


def sync_once(password):
    last_id = get_checkpoint()
    rows = collect_tickets(password, last_id)

    if not rows:
        print("No new tickets.")
        return

    tickets = []
    new_checkpoint = last_id

    for ticket_id, number, subject, body in rows:
        if not subject or not body:
            print(f"Ticket {number} incomplete; retrying next scan.")
            break

        cleaner = HTMLCleaner()
        cleaner.feed(body)

        tickets.append({
            "id": f"OST-{number}",
            "submitted_at": datetime.now(timezone.utc).isoformat(),
            "name": "osTicket Lab User",
            "email": "ticket@example.invalid",
            "subject": subject,
            "message": cleaner.clean()
        })

        new_checkpoint = ticket_id

    if not tickets:
        return

    with BATCH.open("w", encoding="utf-8") as file:
        for ticket in tickets:
            file.write(json.dumps(ticket, ensure_ascii=False) + "\n")

    print(f"Collected {len(tickets)} ticket(s).")

    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "pipeline.py"),
            "ingest",
            "--file",
            str(BATCH),
            "--ai",
            "--model",
            MODEL
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=300
    )

    print(result.stdout, end="")

    if result.returncode != 0:
        raise RuntimeError(
            result.stderr or "Ticket ingestion failed."
        )

    invalid = re.search(r"\binvalid=(\d+)", result.stdout)

    if invalid and int(invalid.group(1)) > 0:
        raise RuntimeError(
            "Invalid tickets detected; checkpoint was not advanced."
        )

    # Only advance after successful ingestion
    save_checkpoint(new_checkpoint)
    print(f"Sync completed. Checkpoint: {new_checkpoint}")


def main():
    print("=" * 45)
    print("AI HELPDESK AUTOMATIC TICKET WATCHER")
    print("=" * 45)
    print(f"Polling interval: {INTERVAL} seconds")
    print(f"AI model: {MODEL}")
    print("Press Ctrl+C to stop.")
    print()

    password = getpass("AI database reader password: ")

    try:
        while True:
            print(
                f"\n[{datetime.now().strftime('%H:%M:%S')}] "
                "Checking osTicket..."
            )

            try:
                sync_once(password)
            except Exception as error:
                print(f"Error: {error}")
                print("Will retry on the next scan.")

            time.sleep(INTERVAL)

    except KeyboardInterrupt:
        print("\nWatcher stopped.")


if __name__ == "__main__":
    main()
