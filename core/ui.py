# core/ui.py - Biblioteca de componentes padrão do sistema
import streamlit as st

CORES = {
    "primary": "#06B6D4",
    "success": "#27ae60",
    "warning": "#f39c12",
    "purple": "#8e44ad",
    "danger": "#e74c3c",
    "cinza": "#efede8",
    "texto_cinza": "#9a9994"
}

def card_header(titulo, subtitulo=""):
    st.markdown(f"""
    <div style='background:white; border-radius:18px; padding:22px; border:1px solid {CORES['cinza']}; margin-bottom:14px;'>
    <b style='font-size:16px;'>{titulo}</b><br>
    <span style='font-size:12px; color:{CORES['texto_cinza']};'>{subtitulo}</span>
    </div>""", unsafe_allow_html=True)

def kpi_card(coluna, label, valor, sub="", cor="#06B6D4"):
    coluna.markdown(f"""
    <div style='background:white; border-radius:18px; padding:18px; border:1px solid {CORES['cinza']}; border-left:5px solid {cor};'>
        <div style='font-size:11px; color:{CORES['texto_cinza']}; font-weight:700;'>{label}</div>
        <div style='font-size:22px; font-weight:800; margin-top:6px;'>{valor}</div>
        <div style='font-size:11px; color:{CORES['texto_cinza']};'>{sub}</div>
    </div>""", unsafe_allow_html=True)

def badge_status(texto, pago=False):
    cor = CORES['success'] if pago else CORES['warning']
    st.markdown(f"<span style='font-size:11px; background:{cor}; color:white; padding:2px 8px; border-radius:10px;'>{texto}</span>", unsafe_allow_html=True)

def parcela_card(dados, is_edit=False):
    """dados = dict com nr_parcela, vl_repasse, etc"""
    cor = CORES['success'] if dados.get('pago') else CORES['warning']
    borda_extra = "outline:2px solid #06B6D4;" if is_edit else ""
    st.markdown(f"""
    <div style='background:white; border-radius:12px; padding:12px; border:1px solid {CORES['cinza']}; margin-bottom:8px; border-left:5px solid {cor}; {borda_extra}'>
        <div style='display:flex; justify-content:space-between;'><b>Parcela {dados['nr_parcela']}</b><span style='font-size:11px; background:{cor}; color:white; padding:2px 8px; border-radius:10px;'>{dados['status_txt']}</span></div>
        <div style='font-weight:800; color:{cor}; margin:4px 0;'>R$ {dados['vl_repasse']:,.2f}</div>
        <div style='font-size:11px; color:{CORES['texto_cinza']};'>{dados['detalhe']}</div>
    </div>
    """, unsafe_allow_html=True)

def paginacao(key_state, total_pages):
    """key_state = nome da variavel no session_state ex: 'rep_page'"""
    if key_state not in st.session_state:
        st.session_state[key_state] = 0
    
    c1,c2,c3,c4,c5 = st.columns([3,1,1,1,3])
    with c2:
        if st.button("◀", key=f"{key_state}_prev", disabled=st.session_state[key_state]==0, use_container_width=True):
            st.session_state[key_state]-=1; st.rerun()
    with c3:
        st.markdown(f"<div style='text-align:center; margin-top:6px; color:{CORES['texto_cinza']};'>{st.session_state[key_state]+1}/{total_pages}</div>", unsafe_allow_html=True)
    with c4:
        if st.button("▶", key=f"{key_state}_next", disabled=st.session_state[key_state]>=total_pages-1, use_container_width=True):
            st.session_state[key_state]+=1; st.rerun()
    return st.session_state[key_state]

def emenda_header(emenda, vl_total, vl_pago, qtd_planos, qtd_parcelas):
    perc = (vl_total / float(emenda['vl_emenda'] or 1) * 100) if emenda['vl_emenda'] else 0
    st.markdown(f"""
    <div style='background:{CORES['primary']}; color:white; border-radius:14px; padding:18px; margin:14px 0;'>
        <div style='display:flex; justify-content:space-between;'>
            <div><b>Emenda {emenda['nr_emenda']}/{emenda['nr_ano']}</b> | {emenda['nm_remetente']}<br>
            <span style='font-size:12px;'>Emenda R$ {float(emenda['vl_emenda'] or 0):,.2f} | Repasses R$ {vl_total:,.2f} ({perc:.1f}%) | Pago R$ {vl_pago:,.2f}</span></div>
            <div style='text-align:right; font-size:12px;'>{qtd_planos} plano(s)<br>{qtd_parcelas} parcela(s)</div>
        </div>
        <div style='background:rgba(255,255,255,0.3); height:8px; border-radius:4px; margin-top:10px;'><div style='background:white; height:8px; width:{min(perc,100)}%; border-radius:4px;'></div></div>
    </div>
    """, unsafe_allow_html=True)