import psycopg2
from psycopg2.extras import RealDictCursor

connection = psycopg2.connect(
    host="localhost",
    port=5432,
    database="real_estate",
    user="postgres",
    password="Aryaman@0805"
)

cursor = connection.cursor(cursor_factory=RealDictCursor)