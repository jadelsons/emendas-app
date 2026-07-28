import streamlit as st
import psycopg2
import pandas as pd

def get_conn():
    url = st.secrets["DATABASE_URL"]
    return psycopg2.connect(url)

def run_query(q):
    conn = get_conn()
    try:
        df = pd.read_sql(q, conn)
    finally:
        conn.close()
    return df

def exec_sql(q, params=None):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(q, params)
        conn.commit()
        cur.close()
        return True, "OK"
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        conn.close()

def get_columns(tabela):
    df = run_query(f"SELECT column_name FROM information_schema.columns WHERE table_name='{tabela}' ORDER BY ordinal_position")
    return df['column_name'].tolist() if not df.empty else []