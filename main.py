from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, EmailStr
from datetime import datetime
import psycopg2
from psycopg2 import sql
from config import get_connection
from typing import Optional


app = FastAPI()

# 
class User(BaseModel):
    id: int
    name: str
    email: EmailStr
    gender: str
    created_at: datetime
    
class Invoice(BaseModel):
       user_id: int
       amount: float
       state: str
       currency: str
       created_at: datetime

class InvoiceWithUser(BaseModel):
    invoice_id: int
    amount: float
    state: str
    currency: str
    created_at: datetime
    user: User
    
@app.on_event("startup")
def startup():
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("SELECT version();")
        version = cur.fetchone()
        print(f"Connected to PostgreSQL: {version[0]}")

        # Create users table if not exists on startup
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                gender TEXT NOT NULL,
                created_at TIMESTAMP NOT NULL
            );
        """)
        # Create invoices table if not exists on startup
        cur.execute("""
            CREATE TABLE IF NOT EXISTS invoices (
                invoice_id SERIAL PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                amount NUMERIC(10, 2) NOT NULL,
                state TEXT NOT NULL,
                currency TEXT NOT NULL,
                created_at TIMESTAMP NOT NULL
            );
        """)


        conn.commit()

    except Exception as e:
        print("Database connection or table creation failed:", e)
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

@app.post("/add-user")
def add_user(user: User):
    conn = None
    cur = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO users (id, name, email, gender, created_at)
            VALUES (%s, %s, %s, %s, %s)
        """, (user.id, user.name, user.email, user.gender, user.created_at))
        conn.commit()
        return {"message": "User added successfully"}

    except psycopg2.IntegrityError:
        if conn:
            conn.rollback()
        raise HTTPException(status_code=400, detail="User ID or email already exists")

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

@app.get("/user/{user_id}")
def get_user(user_id: int):
    conn = None
    cur = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT id, name, email, gender, created_at
            FROM users
            WHERE id = %s
        """, (user_id,))
        row = cur.fetchone()
        if row:
            return {
                "id": row[0],
                "name": row[1],
                "email": row[2],
                "gender": row[3],
                "created_at": row[4]
            }
        else:
            raise HTTPException(status_code=404, detail="User not found")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

@app.get("/users")
def get_all_users():
    conn = None
    cur = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT id, name, email, gender, created_at
            FROM users
        """)
        rows = cur.fetchall()
        users = []
        for row in rows:
            users.append({
                "id": row[0],
                "name": row[1],
                "email": row[2],
                "gender": row[3],
                "created_at": row[4]
            })
        return users
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

@app.post("/add-invoice")
def add_invoice(invoice: Invoice):
    print("Adding invoice:", invoice)
    conn = None
    cur = None
    try:
        conn = get_connection()
        cur = conn.cursor()

        # Check if user exists
        cur.execute("SELECT id FROM users WHERE id = %s", (invoice.user_id,))
        if not cur.fetchone():
            raise HTTPException(status_code=404, detail="User not found")

        # Insert invoice
        cur.execute("""
            INSERT INTO invoices (user_id, amount, state, currency, created_at)
            VALUES (%s, %s, %s, %s, %s)
        """, (invoice.user_id, invoice.amount, invoice.state, invoice.currency, invoice.created_at))
        conn.commit()

        return {"message": "Invoice added successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

@app.get("/invoices")
def list_invoices_with_user():
    conn = None
    cur = None
    try:
        conn = get_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT 
                i.invoice_id, i.amount, i.state, i.currency, i.created_at,
                u.id, u.name, u.email, u.gender, u.created_at
            FROM invoices i
            JOIN users u ON i.user_id = u.id
            ORDER BY i.created_at DESC
        """)
        rows = cur.fetchall()
        invoices = []
        for row in rows:
            invoices.append({
                "invoice_id": row[0],
                "amount": row[1],
                "state": row[2],
                "currency": row[3],
                "created_at": row[4],
                "user": {
                    "id": row[5],
                    "name": row[6],
                    "email": row[7],
                    "gender": row[8],
                    "created_at": row[9],
                }
            })
        return invoices
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()



