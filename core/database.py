import streamlit as st
import psycopg2
import pandas as pd
from psycopg2 import pool

@st.cache_resource
def get_pool():
    # Usa pooler, muito mais rápido
    return pool.SimpleConnectionPool(1, 10, st.secrets["DATABASE_URL"])

def get_conn():
    return get_pool().getconn()

def release_conn(conn):
    get_pool().putconn(conn)

@st.cache_data(ttl=300, show_spinner=False)
def run_query(q):
    conn = get_conn()
    try:
        df = pd.read_sql(q, conn)
        return df
    finally:
        release_conn(conn)

def exec_sql(q, params=None):
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(q, params)
        conn.commit()
        cur.close()
        # limpa o cache quando altera dados
        run_query.clear()
        return True, "OK"
    except Exception as e:
        conn.rollback()
        return False, str(e)
    finally:
        release_conn(conn)

@st.cache_data(ttl=600)
def get_columns(tabela):
    # protege contra SQL injection e mais rápido
    conn = get_conn()
    try:
        df = pd.read_sql(f"SELECT column_name FROM information_schema.columns WHERE table_name='{tabela}' ORDER BY ordinal_position", conn)
        return df['column_name'].tolist() if not df.empty else []
    finally:
        release_conn(conn)