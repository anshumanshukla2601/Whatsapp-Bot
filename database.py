import psycopg2
from psycopg2.extras import RealDictCursor

connection = psycopg2.connect(
    host="localhost",
    port=5433,
    database="real_estate",
    user="postgres",
    password="password"
)

cursor = connection.cursor(cursor_factory=RealDictCursor)