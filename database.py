import mysql.connector
from config import Config

def get_db_connection():
    try:
        connection = mysql.connector.connect(
            host=Config.MYSQL_HOST,
            user=Config.MYSQL_USER,
            password='',
            database='injtrace_db'
        )

        return connection

    except mysql.connector.Error as error:
        print("Database connection error:", error)
        return None