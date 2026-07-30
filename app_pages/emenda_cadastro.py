import streamlit as st
from core.database import run_query, exec_sql, get_conn
from datetime import datetime
import math

def insert_emenda_returning(nr_emenda, nr_ano, id_remetente, id_status, vl_emenda, ds_objetivo, ds_justificativa, id_casa_origem):
    conn = get_conn()
    if not conn:
        return None, "Sem conexão"
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO bi_emenda (nr_emenda, nr_ano, id_remetente, id_status, vl_emenda, ds_objetivo, ds_justificativa, id_casa_legislativa_origem, dt_cadastro, id_usuario_cadastro)
            VALUES (%s,%s,%s,%s, now(), 1)
            RETURNING id_emenda
        """, (
            nr_emenda.strip() if nr_emenda else None,
            int(nr_ano) if nr_ano else None,
            int(id_remetente) if id_remetente else None,
            int(id_status) if id_status else None,
            float(vl_emenda) if vl_emenda else 0,
            ds_objetivo.strip() or None,
            ds_justificativa.strip() or None,
            int(id_casa_origem) if id_casa_origem else None
        ))
        new_id = cur.fetchone()[0]
        conn.commit()
        cur.close()
        return new_id, "OK"
    except Exception as e:
        conn.rollback()
        return None, str(e)

def render():
    st.markdown('<meta name="google" content="notranslate">', unsafe_allow_html=True)
    st.markdown("""
    <div translate="no" class="notranslate" style='background:white; border-radius:18px; padding:22px; border:1px solid #efede8; margin-bottom:14px;'>
    <b style='font-size:16px;'>📄 Cadastro de Emenda Parlamentar</b><br>
    <span style='font-size:12px; color:#9a9994;'>Lista única com busca e edição em 1 clique</span>
    </div>""", unsafe_allow_html=True)

    df_rem = run_query("SELECT id_remetente, nm_remetente, tp_remetente FROM bi_remetente WHERE ativo = true ORDER BY tp_remetente, nm_remetente")
    df_status = run_query("SELECT id_status, nm_status FROM bi_status_emenda ORDER BY nm_status")
    df_casas = run_query("SELECT id_casa, nm_casa, sigla_casa FROM bi_casa_legislativa ORDER BY sigla_casa")

    map_rem = {row['id_remetente']: f"{row['tp_remetente']} - {row['nm_remetente']}" for _, row in df_rem.iterrows()} if not df_rem.empty else {}
    map_status = {row['id_status']: f"{row['nm_status']}" for _, row in df_status.iterrows()} if not df_status.empty else {}
    map_casa = {row['id_casa']: f"{row['sigla_casa']} - {row['nm_casa']}" for _, row in df_casas.iterrows()} if not df_casas.empty else {}

    df_cards = run_query("SELECT COUNT(*) as qtd_total, COALESCE(SUM(vl_emenda),0) as vl_total, COALESCE(AVG(vl_emenda),0) as vl_medio FROM bi_emenda")
    df_ano_atual = run_query(f"SELECT COUNT(*) as qtd, COALESCE(SUM(vl_emenda),0) as vl FROM bi_emenda WHERE nr_ano = {datetime.now().year}")
    df_por_tipo = run_query("SELECT r.tp_remetente, COUNT(*) as qtd FROM bi_emenda e LEFT JOIN bi_remetente r ON r.id_remetente = e.id_remetente GROUP BY r.tp_remetente ORDER BY qtd DESC")

    total_qtd = int(df_cards.iloc[0]['qtd_total'] or 0) if not df_cards.empty else 0
    total_vl = float(df_cards.iloc[0]['vl_total'] or 0) if not df_cards.empty else 0
    medio = float(df_cards.iloc[0]['vl_medio'] or 0) if not df_cards.empty else 0
    qtd_ano_atual = int(df_ano_atual.iloc[0]['qtd'] or 0) if not df_ano_atual.empty else 0
    vl_ano_atual = float(df_ano_atual.iloc[0]['vl'] or 0) if not df_ano_atual.empty else 0
    tipo_top = df_por_tipo.iloc[0]['tp_remetente'] if not df_por_tipo.empty else 'N/A'
    qtd_top = int(df_por_tipo.iloc[0]['qtd'] or 0) if not df_por_tipo.empty else 0

    c1,c2,c3,c4 = st.columns(4)
    with c1: st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #06B6D4;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>💰 Total Previsto</div><div style='font-size:22px; font-weight:800;'>R$ {total_vl:,.2f}</div><div style='font-size:11px;'>{total_qtd} emendas</div></div>", unsafe_allow_html=True)
    with c2: st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #27ae60;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>📅 Ano Atual</div><div style='font-size:22px; font-weight:800;'>{qtd_ano_atual}</div><div style='font-size:11px; color:#27ae60;'>R$ {vl_ano_atual:,.2f}</div></div>", unsafe_allow_html=True)
    with c3: st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #f39c12;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>📊 Ticket Médio</div><div style='font-size:22px; font-weight:800;'>R$ {medio:,.2f}</div></div>", unsafe_allow_html=True)
    with c4: st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #8e44ad;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>🏛 Top: {tipo_top}</div><div style='font-size:22px; font-weight:800;'>{qtd_top} emendas</div></div>", unsafe_allow_html=True)

    st.write("")

    if 'emenda_tab' not in st.session_state: st.session_state['emenda_tab'] = "📋 Listar Emendas"
    if 'emenda_edit_target' not in st.session_state: st.session_state['emenda_edit_target'] = None
    if 'emenda_filtros_aplicados' not in st.session_state:
        st.session_state['emenda_filtros_aplicados'] = {"busca": "", "ano": "Todos", "tipo": "Todos", "status": "Todos"}
    if 'emenda_page' not in st.session_state: st.session_state['emenda_page'] = 0

    tab_options = ["📋 Listar Emendas", "➕ Nova Emenda", "✏ Editar"]
    st.segmented_control("Navegação", options=tab_options, key="emenda_tab")
    active_tab = st.session_state['emenda_tab']

    def render_pagination(key_prefix, total_pages):
        _, c1, c2, c3, c4, _ = st.columns([2, 1, 1, 1, 1, 2])
        with c1:
            if st.button("⏮", key=f"{key_prefix}_first", disabled=st.session_state['emenda_page']==0, use_container_width=True):
                st.session_state['emenda_page'] = 0; st.rerun()
        with c2:
            if st.button("◀", key=f"{key_prefix}_prev", disabled=st.session_state['emenda_page']==0, use_container_width=True):
                st.session_state['emenda_page'] -= 1; st.rerun()
        with c3:
            if st.button("▶", key=f"{key_prefix}_next", disabled=st.session_state['emenda_page']>=total_pages-1, use_container_width=True):
                st.session_state['emenda_page'] += 1; st.rerun()
        with c4:
            if st.button("⏭", key=f"{key_prefix}_last", disabled=st.session_state['emenda_page']>=total_pages-1, use_container_width=True):
                st.session_state['emenda_page'] = total_pages - 1; st.rerun()
        st.markdown(f"<div style='text-align:center; font-size:11px; color:#9a9994; margin-top:4px;'>Pagina {st.session_state['emenda_page']+1} de {total_pages}</div>", unsafe_allow_html=True)

    if active_tab == "📋 Listar Emendas":
        df_all = run_query("SELECT e.id_emenda, e.nr_emenda, e.nr_ano, e.vl_emenda, r.nm_remetente, r.tp_remetente, s.nm_status, c.sigla_casa as casa_origem FROM bi_emenda e LEFT JOIN bi_remetente r ON r.id_remetente = e.id_remetente LEFT JOIN bi_status_emenda s ON s.id_status = e.id_status LEFT JOIN bi_casa_legislativa c ON c.id_casa = e.id_casa_legislativa_origem ORDER BY e.nr_ano DESC, e.nr_emenda DESC")

        if df_all.empty:
            st.info("Nenhuma emenda cadastrada.")
            return

        # FILTROS
        col_f1, col_f2, col_f3, col_f4, col_f5 = st.columns([2, 1, 1.2, 1.2, 0.6])
        with col_f1:
            busca = st.text_input("🔍 Buscar", placeholder="Nº emenda, remetente...", key="emenda_busca_input")
        with col_f2:
            anos = sorted(df_all['nr_ano'].dropna().unique().tolist(), reverse=True)
            ano_filtro = st.selectbox("Ano", ["Todos"] + anos, key="emenda_ano_filtro_input")
        with col_f3:
            tipos = sorted([x for x in df_all['tp_remetente'].dropna().unique().tolist() if x])
            tipo_filtro = st.selectbox("Tipo Remetente", ["Todos"] + tipos, key="emenda_tipo_filtro_input")
        with col_f4:
            status_list = sorted([x for x in df_all['nm_status'].dropna().unique().tolist() if x])
            status_filtro = st.selectbox("Status", ["Todos"] + status_list, key="emenda_status_filtro_input")
        with col_f5:
            st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
            if st.button("🔍", key="btn_lupa_emenda", use_container_width=True):
                st.session_state['emenda_filtros_aplicados'] = {"busca": busca, "ano": str(ano_filtro), "tipo": tipo_filtro, "status": status_filtro}
                st.session_state['emenda_page'] = 0
                st.rerun()

        f = st.session_state['emenda_filtros_aplicados']
        f.setdefault("busca",""); f.setdefault("ano","Todos"); f.setdefault("tipo","Todos"); f.setdefault("status","Todos")
        df_filtrada = df_all.copy()
        if f["busca"]:
            b = f["busca"].upper()
            df_filtrada = df_filtrada[df_filtrada['nr_emenda'].astype(str).str.upper().str.contains(b, na=False) | df_filtrada['nm_remetente'].astype(str).str.upper().str.contains(b, na=False)]
        if f["ano"]!= "Todos":
            df_filtrada = df_filtrada[df_filtrada['nr_ano'].astype(str) == f["ano"]]
        if f["tipo"]!= "Todos":
            df_filtrada = df_filtrada[df_filtrada['tp_remetente'] == f["tipo"]]
        if f["status"]!= "Todos":
            df_filtrada = df_filtrada[df_filtrada['nm_status'] == f["status"]]

        PAGE_SIZE = 20
        total_pages = max(1, math.ceil(len(df_filtrada) / PAGE_SIZE))
        if st.session_state['emenda_page'] >= total_pages:
            st.session_state['emenda_page'] = total_pages - 1
        df_page = df_filtrada.iloc[st.session_state['emenda_page']*PAGE_SIZE:(st.session_state['emenda_page']+1)*PAGE_SIZE]

        render_pagination("top_list", total_pages)

        # FORM DE EDIÇÃO FORA DO LOOP - EVITA removeChild
        if st.session_state['emenda_edit_target']:
            id_target = st.session_state['emenda_edit_target']
            if id_target in df_all['id_emenda'].tolist():
                df_edit_full = run_query(f"SELECT id_emenda, nr_emenda, nr_ano, id_remetente, id_status, vl_emenda, ds_objetivo, ds_justificativa, id_casa_legislativa_origem FROM bi_emenda WHERE id_emenda={int(id_target)}")
                if not df_edit_full.empty:
                    row = df_edit_full.iloc[0]
                    st.info(f"✏ Editando Emenda ID {id_target}")
                    with st.form(f"form_edit_inline_{id_target}", clear_on_submit=False):
                        col1,col2,col3 = st.columns(3)
                        with col1:
                            nr_emenda_edit = st.text_input("Número da Emenda", value=str(row['nr_emenda'] or ""), max_chars=20)
                            nr_ano_edit = st.number_input("Ano", min_value=2000, max_value=2035, value=int(row['nr_ano'] or datetime.now().year))
                        with col2:
                            vl_edit = st.number_input("Valor R$", value=float(row['vl_emenda'] or 0), min_value=0.0, step=1000.0, format="%.2f")
                            id_status_edit = st.selectbox("Status", df_status['id_status'].tolist(), format_func=lambda x: map_status.get(x,str(x))) if not df_status.empty else None
                        with col3:
                            id_rem_edit = st.selectbox("Remetente", df_rem['id_remetente'].tolist(), format_func=lambda x: map_rem.get(x,str(x))) if not df_rem.empty else None
                            id_casa_edit = st.selectbox("Casa", df_casas['id_casa'].tolist(), format_func=lambda x: map_casa.get(x,str(x))) if not df_casas.empty else None
                        ds_obj_edit = st.text_area("Objetivo", value=str(row['ds_objetivo'] or ""), height=80)
                        ds_just_edit = st.text_area("Justificativa", value=str(row['ds_justificativa'] or ""), height=80)
                        c_s1, c_s2 = st.columns(2)
                        with c_s1:
                            btn_up = st.form_submit_button("💾 Salvar Alterações", type="primary", use_container_width=True)
                        with c_s2:
                            btn_cancel = st.form_submit_button("❌ Cancelar", use_container_width=True)
                        if btn_up:
                            ok,msg = exec_sql("UPDATE bi_emenda SET nr_emenda=%s, nr_ano=%s, id_remetente=%s, id_status=%s, vl_emenda=%s, ds_objetivo=%s, ds_justificativa=%s, id_casa_legislativa_origem=%s, dt_atualizacao=now() WHERE id_emenda=%s", (nr_emenda_edit.strip(), int(nr_ano_edit), int(id_rem_edit) if id_rem_edit else None, int(id_status_edit) if id_status_edit else None, float(vl_edit), ds_obj_edit.strip() or None, ds_just_edit.strip() or None, int(id_casa_edit) if id_casa_edit else None, int(id_target)))
                            if ok:
                                st.success(f"Emenda {id_target} atualizada!")
                                st.session_state['emenda_edit_target'] = None
                                st.rerun()
                            else:
                                st.error(f"Erro: {msg}")
                        if btn_cancel:
                            st.session_state['emenda_edit_target'] = None
                            st.rerun()
                    st.divider()

        h_cols = st.columns([0.6, 1, 2, 1, 1.2, 0.7, 1.1, 0.8])
        headers = ["ID","Nº/Ano","Remetente","Tipo","Status","Casa","Valor","Ação"]
        for col, h in zip(h_cols, headers):
            col.markdown(f'<span translate="no" class="notranslate"><b>{h}</b></span>', unsafe_allow_html=True)

        for _, row in df_page.iterrows():
            c1,c2,c3,c4,c5,c6,c7,c8 = st.columns([0.6, 1, 2, 1, 1.2, 0.7, 1.1, 0.8])
            with c1: st.write(f"{row['id_emenda']}")
            with c2: st.write(f"{row['nr_emenda']}/{row['nr_ano']}")
            with c3: st.write(f"{str(row['nm_remetente'] or '')[:24]}")
            with c4: st.write(f"{str(row['tp_remetente'] or '')[:8]}")
            with c5: st.write(f"{str(row['nm_status'] or '')[:14]}")
            with c6: st.write(f"{row['casa_origem'] or ''}")
            with c7: st.write(f"R$ {float(row['vl_emenda'] or 0):,.0f}")
            with c8:
                if st.button("✏", key=f"btn_edit_list_{row['id_emenda']}", use_container_width=True):
                    st.session_state['emenda_edit_target'] = int(row['id_emenda'])
                    st.rerun()

        render_pagination("bottom_list", total_pages)

        with st.expander("🗑 Excluir Emenda"):
            id_del = st.selectbox("Excluir emenda", df_all['id_emenda'].tolist(), format_func=lambda x: str(x), key="emenda_del_final")
            if st.button("🗑 Excluir Emenda", key="emenda_btn_del_final"):
                ok,msg = exec_sql("DELETE FROM bi_emenda WHERE id_emenda=%s", (id_del,))
                if ok:
                    st.success(f"Emenda {id_del} excluída!"); st.rerun()
                else:
                    st.error(f"Erro: {msg}")

    elif active_tab == "➕ Nova Emenda":
        if df_rem.empty:
            st.warning("Nenhum remetente ativo.")
        else:
            with st.form("form_emenda_nova"):
                nr_emenda = st.text_input("Número *", placeholder="001")
                nr_ano = st.number_input("Ano *", min_value=2000, max_value=2035, value=datetime.now().year)
                vl_emenda = st.number_input("Valor *", min_value=0.0, value=0.0, step=1000.0, format="%.2f")
                ds_objetivo = st.text_area("Objetivo *", height=80)
                id_remetente_sel = st.selectbox("Remetente *", df_rem['id_remetente'].tolist(), format_func=lambda x: map_rem.get(x, str(x)))
                id_status_sel = st.selectbox("Status *", df_status['id_status'].tolist(), format_func=lambda x: map_status.get(x, str(x))) if not df_status.empty else None
                id_casa_sel = st.selectbox("Casa *", df_casas['id_casa'].tolist(), format_func=lambda x: map_casa.get(x, str(x))) if not df_casas.empty else None
                btn = st.form_submit_button("Salvar Emenda", type="primary", use_container_width=True)
                if btn:
                    if not nr_emenda or not ds_objetivo:
                        st.error("Preencha Número e Objetivo")
                    else:
                        new_id, msg = insert_emenda_returning(nr_emenda, nr_ano, id_remetente_sel, id_status_sel, vl_emenda, ds_objetivo, "", id_casa_sel)
                        if new_id:
                            st.success(f"ID {new_id} criada!")
                            st.session_state['emenda_tab'] = "📋 Listar Emendas"
                            st.rerun()
                        else:
                            st.error(f"Erro: {msg}")

    else:
        df = run_query("SELECT id_emenda, nr_emenda, nr_ano, id_remetente, id_status, vl_emenda, ds_objetivo FROM bi_emenda ORDER BY nr_ano DESC")
        if df.empty:
            st.info("Nenhuma emenda")
        else:
            id_edit = st.selectbox("ID para editar", df['id_emenda'].tolist(), key="edit_tab_simple")
            row = df[df.id_emenda==id_edit].iloc[0]
            with st.form("form_edit_emenda_simple"):
                nr_emenda_edit = st.text_input("Número", value=str(row['nr_emenda'] or ""))
                nr_ano_edit = st.number_input("Ano", min_value=2000, max_value=2035, value=int(row['nr_ano'] or datetime.now().year))
                vl_edit = st.number_input("Valor", value=float(row['vl_emenda'] or 0))
                ds_obj_edit = st.text_area("Objetivo", value=str(row['ds_objetivo'] or ""))
                btn_up = st.form_submit_button("💾 Atualizar", type="primary", use_container_width=True)
                if btn_up:
                    ok,msg = exec_sql("UPDATE bi_emenda SET nr_emenda=%s, nr_ano=%s, vl_emenda=%s, ds_objetivo=%s WHERE id_emenda=%s", (nr_emenda_edit.strip(), int(nr_ano_edit), float(vl_edit), ds_obj_edit.strip() or None, int(id_edit)))
                    if ok:
                        st.success("Atualizada!"); st.session_state['emenda_tab'] = "📋 Listar Emendas"; st.rerun()
                    else:
                        st.error(msg)