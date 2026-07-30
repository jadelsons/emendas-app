import streamlit as st

CORES = {
    "primary": "#06B6D4",
    "success": "#27ae60",
    "warning": "#f39c12",
    "danger": "#e74c3c",
    "secondary": "#9a9994",
    "purple": "#8e44ad",
    "blue": "#3498db",
    "orange": "#e67e22"
}

def card_header(titulo, subtitulo=""):
    st.markdown(f"""
    <div style='background:white; border-radius:18px; padding:22px; border:1px solid #efede8; margin-bottom:14px;'>
    <b style='font-size:16px;'>{titulo}</b><br>
    <span style='font-size:12px; color:#9a9994;'>{subtitulo}</span>
    </div>""", unsafe_allow_html=True)

def kpi_card(col, titulo, valor, subtitulo="", cor="#06B6D4"):
    with col:
        st.markdown(f"""
        <div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid {cor};'>
            <div style='font-size:11px; color:#9a9994; font-weight:700;'>{titulo}</div>
            <div style='font-size:20px; font-weight:800; margin-top:6px;'>{valor}</div>
            <div style='font-size:11px; color:#9a9994;'>{subtitulo}</div>
        </div>""", unsafe_allow_html=True)

def emenda_header(emenda, vl_previsto, vl_executado, qtd_rep, qtd_exec):
    vl_total = float(emenda['vl_emenda'] or 0)
    perc = (vl_executado/vl_total*100) if vl_total>0 else 0
    st.markdown(f"""
    <div style='background:white; border-radius:18px; padding:22px; border:1px solid #efede8; border-left:5px solid {CORES['primary']}; margin-bottom:14px;'>
    <div style='display:flex; justify-content:space-between;'>
    <div>
    <b>📄 Emenda {emenda['nr_emenda']}/{emenda['nr_ano']}</b> - {emenda['nm_remetente']} | Status: {emenda['nm_status']}<br>
    <span style='font-size:12px; color:#9a9994;'>Valor Emenda: R$ {vl_total:,.2f} | Previsto: R$ {vl_previsto:,.2f} | Executado: R$ {vl_executado:,.2f} | {perc:.1f}% | {qtd_rep} Repasses | {qtd_exec} Execuções</span>
    </div>
    </div>""", unsafe_allow_html=True)

def paginacao(key_state, total_pages, sufixo=""):
    if key_state not in st.session_state:
        st.session_state[key_state] = 0
    c1,c2,c3 = st.columns([1,2,1])
    with c1:
        if st.button("◀", key=f"{key_state}_prev_{sufixo}", disabled=st.session_state[key_state]==0, use_container_width=True):
            st.session_state[key_state] -= 1
            st.rerun()
    with c2:
        st.markdown(f"<div style='text-align:center; padding-top:6px; font-size:13px;'>Página {st.session_state[key_state]+1} de {total_pages}</div>", unsafe_allow_html=True)
    with c3:
        if st.button("▶", key=f"{key_state}_next_{sufixo}", disabled=st.session_state[key_state]>=total_pages-1, use_container_width=True):
            st.session_state[key_state] += 1
            st.rerun()