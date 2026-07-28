import psycopg2
import pandas as pd
import streamlit as st

@st.cache_resource
def get_conn():
    for u in ["jadelson","postgres"]:
        try:
            return psycopg2.connect(host="localhost", database="emendas", user=u)
        except:
            continue
    return None

def run_query(q):
    conn = get_conn()
    if not conn:
        return pd.DataFrame()
    try:
        return pd.read_sql(q, conn)
    except Exception as e:
        return pd.DataFrame()

def exec_sql(q, params=None):
    conn = get_conn()
    if not conn:
        return False, "Sem conexão"
    try:
        cur = conn.cursor()
        cur.execute(q, params)
        conn.commit()
        cur.close()
        return True, "OK"
    except Exception as e:
        conn.rollback()
        return False, str(e)

def get_columns(tabela):
    df = run_query(f"SELECT column_name FROM information_schema.columns WHERE table_name='{tabela}' ORDER BY ordinal_position")
    return df['column_name'].tolist() if not df.empty else []