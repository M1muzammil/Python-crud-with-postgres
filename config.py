import psycopg2

# Database configuration
DB_HOST = "localhost"
DB_NAME = "new"
DB_USER = "postgres"
DB_PASSWORD = "admin123"
DB_PORT = "5432"  

def get_connection():
    try:
        conn = psycopg2.connect(
            host=DB_HOST,
            database=DB_NAME,
            user=DB_USER,
            password=DB_PASSWORD,
            port=DB_PORT
        )
        print("hello from database")
        return conn
    except psycopg2.Error as e:
        print(f"Error connecting to the database: {e}")
        return None
