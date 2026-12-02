import os
import oracledb
from dotenv import load_dotenv

load_dotenv()  # reads the .env file

connection = oracledb.connect(
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    dsn=os.getenv("DB_DSN"),
)

with connection.cursor() as cursor:
    cursor.execute("SELECT 'Connected to Oracle!' FROM dual")
    print(cursor.fetchone()[0])

connection.close()
