
import pymysql
from getpass import getpass
from html.parser import HTMLParser


class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)

    def get_text(self):
        return " ".join(" ".join(self.parts).split())


password = getpass("Enter AI database reader password: ")

connection = pymysql.connect(
    host="127.0.0.1",
    port=3307,
    user="ai_ticket_reader",
    password=password,
    database="osticket",
    connect_timeout=5,
    read_timeout=10
)

try:
    with connection.cursor() as cursor:
        cursor.execute("""
            SELECT t.number, c.subject, e.body
            FROM ost_ticket AS t
            JOIN ost_ticket__cdata AS c
                ON c.ticket_id = t.ticket_id
            JOIN ost_thread AS th
                ON th.object_id = t.ticket_id
                AND th.object_type = 'T'
            JOIN ost_thread_entry AS e
                ON e.thread_id = th.id
            WHERE t.number = %s
                AND e.type = 'M'
            ORDER BY e.id
            LIMIT 1
        """, ("721608",))

        ticket = cursor.fetchone()

        if ticket:
            number, subject, body = ticket

            parser = TextExtractor()
            parser.feed(body or "")

            print("Ticket:", number)
            print("Subject:", subject)
            print("Message:", parser.get_text())
        else:
            print("Ticket not found.")

finally:
    connection.close()
