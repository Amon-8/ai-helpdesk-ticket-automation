
import json
from pathlib import Path
from getpass import getpass
from html.parser import HTMLParser
from datetime import datetime, timezone
import pymysql


class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def get_text(self):
        return " ".join(" ".join(self.parts).split())


password = getpass("AI database reader password: ")

connection = pymysql.connect(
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
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT t.number, c.subject, e.body
            FROM ost_ticket t
            JOIN ost_ticket__cdata c
                ON c.ticket_id = t.ticket_id
            JOIN ost_thread th
                ON th.object_id = t.ticket_id
                AND th.object_type = 'T'
            JOIN ost_thread_entry e
                ON e.thread_id = th.id
            WHERE t.number = %s
                AND e.type = 'M'
            ORDER BY e.id
            LIMIT 1
        """, ("721608",))

        result = cursor.fetchone()

        if result is None:
            raise SystemExit("Ticket not found.")

        number, subject, body = result
        parser = TextExtractor()
        parser.feed(body or "")

        ticket = {
            "id": f"OST-{number}",
            "submitted_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "name": "osTicket Lab User",
            "email": "ticket@example.invalid",
            "subject": subject,
            "message": parser.get_text()
        }

        output = Path("osticket_import.jsonl")
        output.write_text(
            json.dumps(ticket, ensure_ascii=False) + "\n",
            encoding="utf-8"
        )

        print(f"Exported ticket {number} to {output}")

finally:
    connection.close()
