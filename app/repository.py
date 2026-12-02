from app.db import get_connection

TICKET_COLUMNS = """
    ticket_id, subject, body, predicted_queue, queue_confidence,
    ai_urgency, ai_urgency_reason, ai_summary, ai_reply, created_at
"""


class TicketRepository:
    """All SQL for the tickets table lives in this class."""

    def add_ticket(
        self,
        subject: str | None,
        body: str,
        predicted_queue: str,
        queue_confidence: float,
    ) -> int:
        sql = """
            INSERT INTO tickets (subject, body, predicted_queue, queue_confidence)
            VALUES (:subject, :body, :predicted_queue, :queue_confidence)
            RETURNING ticket_id INTO :ticket_id
        """
        with get_connection() as connection:
            with connection.cursor() as cursor:
                ticket_id = cursor.var(int)
                cursor.execute(
                    sql,
                    subject=subject,
                    body=body,
                    predicted_queue=predicted_queue,
                    queue_confidence=queue_confidence,
                    ticket_id=ticket_id,
                )
                connection.commit()
                return ticket_id.getvalue()[0]

    def get_ticket(self, ticket_id: int) -> dict | None:
        sql = f"SELECT {TICKET_COLUMNS} FROM tickets WHERE ticket_id = :ticket_id"
        rows = self._fetch(sql, {"ticket_id": ticket_id})
        return rows[0] if rows else None

    def list_tickets(self, max_rows: int = 20) -> list[dict]:
        sql = f"""
            SELECT {TICKET_COLUMNS}
            FROM tickets
            ORDER BY ticket_id DESC
            FETCH FIRST :max_rows ROWS ONLY
        """
        return self._fetch(sql, {"max_rows": max_rows})

    def _fetch(self, sql: str, params: dict) -> list[dict]:
        """Run a SELECT and return each row as a dictionary."""
        with get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(sql, params)
                columns = [col[0].lower() for col in cursor.description]
                cursor.rowfactory = lambda *args: dict(zip(columns, args))
                return cursor.fetchall()
