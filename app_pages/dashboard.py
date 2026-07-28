import streamlit as st
from core.database import run_query

def render():
    df_total = run_query("SELECT COALESCE(SUM(vl_emenda),0) as total, COUNT(*) as qtd FROM bi_emenda")
    total = float(df_total.iloc[0]['total']) if not df_total.empty else 0
    qtd = int(df_total.iloc[0]['qtd']) if not df_total.empty else 0
    df_rep = run_query("SELECT COALESCE(SUM(vl_repasse),0) as total FROM bi_repasse WHERE dt_pagamento IS NOT NULL")
    total_rep = float(df_rep.iloc[0]['total']) if not df_rep.empty else 0

    # Cards com formatação padronizada - todos com border-left 5px
    c1,c2,c3 = st.columns(3)
    with c1:
        st.markdown(f"<div style='background:white; border-radius:18px; padding:22px; border:1px solid #efede8; border-left:5px solid #06B6D4;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>💰 Total Previsto</div><div style='font-size:26px; font-weight:800; margin-top:6px;'>R$ {total:,.2f}</div><div style='font-size:12px; color:#9a9994;'>{qtd} emendas</div></div>", unsafe_allow_html=True)
    with c2:
        st.markdown(f"<div style='background:white; border-radius:18px; padding:22px; border:1px solid #efede8; border-left:5px solid #27ae60;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>✅ Total Repassado (Pago)</div><div style='font-size:26px; font-weight:800; margin-top:6px;'>R$ {total_rep:,.2f}</div></div>", unsafe_allow_html=True)
    with c3:
        st.markdown(f"<div style='background:white; border-radius:18px; padding:22px; border:1px solid #efede8; border-left:5px solid #f39c12;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>⏰ Saldo a Repassar</div><div style='font-size:26px; font-weight:800; margin-top:6px;'>R$ {total-total_rep:,.2f}</div></div>", unsafe_allow_html=True)
    
    st.write("")
    st.markdown("#### 📄 Últimas Emendas Cadastradas")
    
    df = run_query("""
        SELECT e.id_emenda, e.nr_emenda, e.nr_ano, r.nm_remetente, r.tp_remetente, s.nm_status, e.vl_emenda, e.dt_cadastro
        FROM bi_emenda e
        LEFT JOIN bi_remetente r ON r.id_remetente=e.id_remetente
        LEFT JOIN bi_status_emenda s ON s.id_status=e.id_status
        ORDER BY e.id_emenda DESC LIMIT 20
    """)
    if df.empty:
        st.info("Base zerada. Nenhuma emenda cadastrada ainda.")
    else:
        # Formata data
        if 'dt_cadastro' in df.columns:
            df['dt_cadastro'] = df['dt_cadastro'].apply(lambda x: x.strftime("%d/%m/%Y %H:%M") if hasattr(x, 'strftime') else str(x or ""))
        
        # LABELS AMIGÁVEIS - corrige a linha que aparecia com nomes técnicos
        df_show = df.rename(columns={
            "id_emenda": "ID",
            "nr_emenda": "Nº Emenda",
            "nr_ano": "Ano",
            "nm_remetente": "Remetente",
            "tp_remetente": "Tipo Remetente",
            "nm_status": "Status",
            "vl_emenda": "Valor da Emenda (R$)",
            "dt_cadastro": "Data Cadastro"
        })
        ordem = ["ID", "Nº Emenda", "Ano", "Remetente", "Tipo Remetente", "Status", "Valor da Emenda (R$)", "Data Cadastro"]
        df_show = df_show[[c for c in ordem if c in df_show.columns]]
        
        st.dataframe(df_show, use_container_width=True, hide_index=True,
                     column_config={
                         "Valor da Emenda (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                         "ID": st.column_config.NumberColumn(format="%d")
                     })