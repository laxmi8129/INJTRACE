from database import get_db_connection

db = get_db_connection()

if db:
    print("InjTrace database connected successfully!")
    db.close()
else:
    print("Database connection failed!")