import psycopg2
from psycopg2.extras import RealDictCursor

connection = psycopg2.connect(
    host="localhost",
    port=5432,
    database="real_estate",
    user="postgres",
    password="password"
)

connection.autocommit = False
cursor = connection.cursor(cursor_factory=RealDictCursor)

def commit():
    connection.commit()

def rollback():
    connection.rollback()

def close():
    cursor.close()
    connection.close()