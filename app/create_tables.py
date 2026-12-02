import oracledb
from app.db import get_connection

CREATE_TICKETS = """
CREATE TABLE tickets (
    ticket_id          NUMBER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    subject            VARCHAR2(500),
    body               CLOB NOT NULL,
    predicted_queue    VARCHAR2(100) NOT NULL,
    queue_confidence   NUMBER(5,4),
    ai_urgency         VARCHAR2(10),
    ai_urgency_reason  VARCHAR2(500),
    ai_summary         VARCHAR2(1000),
    ai_reply           CLOB,
    created_at         TIMESTAMP DEFAULT SYSTIMESTAMP NOT NULL,
    CONSTRAINT chk_ai_urgency CHECK (ai_urgency IN ('low', 'medium', 'high'))
)
"""


def show_columns(cursor):
    cursor.execute(
        """
        SELECT column_name, data_type, nullable
        FROM user_tab_columns
        WHERE table_name = 'TICKETS'
        ORDER BY column_id
        """
    )
    for name, data_type, nullable in cursor:
        print(f"{name:20} {data_type:12} nullable={nullable}")


def main():
    with get_connection() as connection:
        with connection.cursor() as cursor:
            try:
                cursor.execute(CREATE_TICKETS)
                print("Table TICKETS created.")
            except oracledb.DatabaseError as e:
                (error,) = e.args
                if error.code == 955:  # ORA-00955: name is already used
                    print("Table TICKETS already exists - nothing to do.")
                else:
                    raise
            show_columns(cursor)


if __name__ == "__main__":
    main()
