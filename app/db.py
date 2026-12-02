import os
import oracledb
from dotenv import load_dotenv

load_dotenv()

# Return CLOB columns as normal Python strings instead of special LOB objects
oracledb.defaults.fetch_lobs = False


def get_connection():
    """Open and return a new connection to the Oracle database."""
    return oracledb.connect(
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        dsn=os.getenv("DB_DSN"),
    )
