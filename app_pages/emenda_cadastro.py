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
        """, (nr_emenda.strip() if nr_emenda else None, int(nr_ano) if nr_ano else None, int(id_remetente) if id_remetente else None, int(id_status) if id_status else None, float(vl_emenda) if vl_emenda else 0, ds_objetivo.strip() or None, ds_justificativa.strip() or None, int(id_casa_origem) if id_casa_origem else None))
        new_id = cur.fetchone()[0]
        conn.commit()
        cur.close()
        return new_id, "OK"
    except Exception as e:
        conn.rollback()
        return None, str(e)

def render():
    st.markdown("""
    <div style='background:white; border-radius:18px; padding:22px; border:1px solid #efede8; margin-bottom:14px;'>
    <b style='font-size:16px;'>📄 Cadastro de Emenda Parlamentar</b><br>
    <span style='font-size:12px; color:#9a9994;'>Lista única com busca e edição em 1 clique | Cards com dados das emendas</span>
    </div>""", unsafe_allow_html=True)

    if 'pending_tab' not in st.session_state:
        st.session_state['pending_tab'] = None
    if 'pending_edit_target' not in st.session_state:
        st.session_state['pending_edit_target'] = None
    if st.session_state['pending_tab'] is not None:
        st.session_state['emenda_tab'] = st.session_state['pending_tab']
        st.session_state['pending_tab'] = None
        if st.session_state['pending_edit_target'] == "CLEAR":
            st.session_state['emenda_edit_target'] = None
            st.session_state['pending_edit_target'] = None

    df_rem = run_query("SELECT id_remetente, nm_remetente, tp_remetente FROM bi_remetente WHERE ativo = true ORDER BY tp_remetente, nm_remetente")
    df_status = run_query("SELECT id_status, nm_status FROM bi_status_emenda ORDER BY nm_status")
    df_casas = run_query("SELECT id_casa, nm_casa, sigla_casa FROM bi_casa_legislativa ORDER BY sigla_casa")

    map_rem = {row['id_remetente']: f"{row['tp_remetente']} - {row['nm_remetente']}" for _, row in df_rem.iterrows()} if not df_rem.empty else {}
    map_status = {row['id_status']: f"{row['nm_status']}" for _, row in df_status.iterrows()} if not df_status.empty else {}
    map_casa = {row['id_casa']: f"{row['sigla_casa']} - {row['nm_casa']}" for _, row in df_casas.iterrows()} if not df_casas.empty else {}

    df_cards = run_query("SELECT COUNT(*) as qtd_total, COALESCE(SUM(vl_emenda),0) as vl_total, COALESCE(AVG(vl_emenda),0) as vl_medio, COUNT(DISTINCT nr_ano) as qtd_anos, COUNT(DISTINCT id_remetente) as qtd_remetentes FROM bi_emenda")
    df_ano_atual = run_query(f"SELECT COUNT(*) as qtd, COALESCE(SUM(vl_emenda),0) as vl FROM bi_emenda WHERE nr_ano = {datetime.now().year}")
    df_por_tipo = run_query("SELECT r.tp_remetente, COUNT(*) as qtd, COALESCE(SUM(e.vl_emenda),0) as vl FROM bi_emenda e LEFT JOIN bi_remetente r ON r.id_remetente = e.id_remetente GROUP BY r.tp_remetente ORDER BY qtd DESC")

    if not df_cards.empty:
        total_qtd = int(df_cards.iloc[0]['qtd_total'] or 0)
        total_vl = float(df_cards.iloc[0]['vl_total'] or 0)
        medio = float(df_cards.iloc[0]['vl_medio'] or 0)
        qtd_anos = int(df_cards.iloc[0]['qtd_anos'] or 0)
        qtd_rem = int(df_cards.iloc[0]['qtd_remetentes'] or 0)
    else:
        total_qtd = total_vl = medio = qtd_anos = qtd_rem = 0
    qtd_ano_atual = int(df_ano_atual.iloc[0]['qtd'] or 0) if not df_ano_atual.empty else 0
    vl_ano_atual = float(df_ano_atual.iloc[0]['vl'] or 0) if not df_ano_atual.empty else 0

    c1,c2,c3,c4 = st.columns(4)
    with c1:
        st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #06B6D4;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>💰 Total Previsto Emendas</div><div style='font-size:22px; font-weight:800; margin-top:6px;'>R$ {total_vl:,.2f}</div><div style='font-size:11px; color:#9a9994;'>{total_qtd} emendas | {qtd_anos} anos | {qtd_rem} remetentes</div></div>", unsafe_allow_html=True)
    with c2:
        st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #27ae60;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>📅 Ano Atual ({datetime.now().year})</div><div style='font-size:22px; font-weight:800; margin-top:6px;'>{qtd_ano_atual} emendas</div><div style='font-size:11px; color:#27ae60; font-weight:700;'>R$ {vl_ano_atual:,.2f}</div></div>", unsafe_allow_html=True)
    with c3:
        st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #f39c12;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>📊 Ticket Médio</div><div style='font-size:22px; font-weight:800; margin-top:6px;'>R$ {medio:,.2f}</div><div style='font-size:11px; color:#9a9994;'>Média por emenda</div></div>", unsafe_allow_html=True)
    with c4:
        if not df_por_tipo.empty:
            tipo_top = df_por_tipo.iloc[0]['tp_remetente'] or 'N/A'
            qtd_top = int(df_por_tipo.iloc[0]['qtd'] or 0)
            vl_top = float(df_por_tipo.iloc[0]['vl'] or 0)
        else:
            tipo_top = 'N/A'; qtd_top = 0; vl_top = 0
        st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #8e44ad;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>🏛 Top Tipo: {tipo_top}</div><div style='font-size:22px; font-weight:800; margin-top:6px;'>{qtd_top} emendas</div><div style='font-size:11px; color:#8e44ad; font-weight:700;'>R$ {vl_top:,.2f}</div></div>", unsafe_allow_html=True)

    st.write("")

    if 'emenda_tab' not in st.session_state:
        st.session_state['emenda_tab'] = "📋 Listar Emendas"
    if 'emenda_edit_target' not in st.session_state:
        st.session_state['emenda_edit_target'] = None
    if 'emenda_filtros_aplicados' not in st.session_state:
        st.session_state['emenda_filtros_aplicados'] = {"busca": "", "ano": "Todos", "tipo": "Todos", "status": "Todos"}
    if 'emenda_page' not in st.session_state:
        st.session_state['emenda_page'] = 0

    tab_options = ["📋 Listar Emendas", "➕ Nova Emenda", "✏ Editar"]
    st.segmented_control("Navegação", options=tab_options, key="emenda_tab")
    active_tab = st.session_state['emenda_tab']

    def render_pagination(key_prefix, total_pages):
        # NAVEGAÇÃO CENTRALIZADA COM 4 SETAS
        c1, c2, c3, c4, c5, c6, c7 = st.columns([3, 1, 1, 1, 1, 1, 3])
        with c2:
            if st.button("⏮", key=f"{key_prefix}_first", help="Primeira página", disabled=st.session_state['emenda_page']==0, use_container_width=True):
                st.session_state['emenda_page'] = 0
                st.rerun()
        with c3:
            if st.button("◀", key=f"{key_prefix}_prev", help="Anterior", disabled=st.session_state['emenda_page']==0, use_container_width=True):
                st.session_state['emenda_page'] -= 1
                st.rerun()
        with c4:
            st.markdown(f"<div style='text-align:center; margin-top:6px; color:#e5e7eb;'>|</div>", unsafe_allow_html=True)
        with c5:
            if st.button("▶", key=f"{key_prefix}_next", help="Próxima", disabled=st.session_state['emenda_page']>=total_pages-1, use_container_width=True):
                st.session_state['emenda_page'] += 1
                st.rerun()
        with c6:
            if st.button("⏭", key=f"{key_prefix}_last", help="Última página", disabled=st.session_state['emenda_page']>=total_pages-1, use_container_width=True):
                st.session_state['emenda_page'] = total_pages - 1
                st.rerun()

    if active_tab == "📋 Listar Emendas":
        df_all = run_query("SELECT e.id_emenda, e.nr_emenda, e.nr_ano, e.vl_emenda, r.nm_remetente, r.tp_remetente, s.nm_status, c.sigla_casa as casa_origem FROM bi_emenda e LEFT JOIN bi_remetente r ON r.id_remetente = e.id_remetente LEFT JOIN bi_status_emenda s ON s.id_status = e.id_status LEFT JOIN bi_casa_legislativa c ON c.id_casa = e.id_casa_legislativa_origem ORDER BY e.nr_ano DESC, e.nr_emenda DESC")

        if df_all.empty:
            st.info("Nenhuma emenda cadastrada.")
        else:
            col_f1, col_f2, col_f3, col_f4, col_f5 = st.columns([2, 1, 1.2, 1.2, 0.6])
            with col_f1:
                busca = st.text_input("🔍 Buscar", placeholder="Nº emenda, remetente...", key="emenda_busca")
            with col_f2:
                anos = sorted(df_all['nr_ano'].dropna().unique().tolist(), reverse=True)
                ano_filtro = st.selectbox("Ano", ["Todos"] + anos, key="emenda_ano_filtro")
            with col_f3:
                tipos = sorted(df_all['tp_remetente'].dropna().unique().tolist()) if 'tp_remetente' in df_all.columns else []
                tipo_filtro = st.selectbox("Tipo Remetente", ["Todos"] + tipos, key="emenda_tipo_filtro")
            with col_f4:
                status_list = sorted(df_all['nm_status'].dropna().unique().tolist()) if 'nm_status' in df_all.columns else []
                status_filtro = st.selectbox("Status", ["Todos"] + status_list, key="emenda_status_filtro")
            with col_f5:
                st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
                if st.button("🔍", key="btn_lupa_emenda", use_container_width=True):
                    st.session_state['emenda_filtros_aplicados'] = {"busca": busca, "ano": str(ano_filtro), "tipo": tipo_filtro, "status": status_filtro}
                    st.session_state['emenda_page'] = 0
                    st.rerun()

            f_aplicados = st.session_state['emenda_filtros_aplicados']
            df_filtrada = df_all.copy()
            if f_aplicados["busca"]:
                b = f_aplicados["busca"].upper()
                df_filtrada = df_filtrada[df_filtrada['nr_emenda'].astype(str).str.upper().str.contains(b, na=False) | df_filtrada['nm_remetente'].astype(str).str.upper().str.contains(b, na=False)]

            PAGE_SIZE = 20
            total_reg = len(df_filtrada)
            total_pages = max(1, math.ceil(total_reg / PAGE_SIZE))
            if st.session_state['emenda_page'] >= total_pages:
                st.session_state['emenda_page'] = total_pages - 1
            if st.session_state['emenda_page'] < 0:
                st.session_state['emenda_page'] = 0
            start = st.session_state['emenda_page'] * PAGE_SIZE
            end = start + PAGE_SIZE
            df_page = df_filtrada.iloc[start:end]

            # CABEÇALHO CENTRALIZADO
            st.markdown("<div style='margin:10px 0 6px 0;'></div>", unsafe_allow_html=True)
            render_pagination("top", total_pages)

            if st.session_state['emenda_edit_target']:
                id_target = st.session_state['emenda_edit_target']
                if id_target in df_all['id_emenda'].tolist():
                    st.markdown(f"<div style='background:#06B6D4; color:white; border-radius:12px; padding:14px 18px; margin:12px 0;'><b>✏ Editando Emenda ID {id_target}</b></div>", unsafe_allow_html=True)
                    df_edit_full = run_query(f"SELECT id_emenda, nr_emenda, nr_ano, id_remetente, id_status, vl_emenda, ds_objetivo, ds_justificativa, id_casa_legislativa_origem FROM bi_emenda WHERE id_emenda={int(id_target)}")
                    if not df_edit_full.empty:
                        row = df_edit_full.iloc[0]
                        with st.form(f"form_edit_inline_{id_target}"):
                            col1,col2,col3 = st.columns(3)
                            with col1:
                                nr_emenda_edit = st.text_input("Número da Emenda", value=str(row['nr_emenda'] or ""), max_chars=20)
                                nr_ano_edit = st.number_input("Ano", min_value=2000, max_value=2035, value=int(row['nr_ano'] or datetime.now().year), key=f"ano_inline_{id_target}")
                            with col2:
                                if not df_rem.empty:
                                    try:
                                        idx_rem = df_rem[df_rem.id_remetente==int(row['id_remetente'])].index[0]
                                        def_idx_rem = int(df_rem.index.get_loc(idx_rem))
                                    except:
                                        def_idx_rem = 0
                                    id_rem_edit = st.selectbox("Remetente", df_rem['id_remetente'].tolist(), index=def_idx_rem, format_func=lambda x: map_rem.get(x,str(x)), key=f"rem_inline_{id_target}")
                                else:
                                    id_rem_edit = st.number_input("ID Remetente", value=int(row['id_remetente'] or 1), key=f"rem_num_inline_{id_target}")
                                if not df_casas.empty:
                                    try:
                                        idx_casa = df_casas[df_casas.id_casa==int(row['id_casa_legislativa_origem'])].index[0]
                                        def_idx_casa = int(df_casas.index.get_loc(idx_casa))
                                    except:
                                        def_idx_casa = 0
                                    id_casa_edit = st.selectbox("Casa Origem", df_casas['id_casa'].tolist(), index=def_idx_casa, format_func=lambda x: map_casa.get(x,str(x)), key=f"casa_inline_{id_target}")
                                else:
                                    id_casa_edit = st.number_input("ID Casa Origem", value=int(row['id_casa_legislativa_origem'] or 1), key=f"casa_num_inline_{id_target}")
                            with col3:
                                if not df_status.empty:
                                    try:
                                        idx_status = df_status[df_status.id_status==int(row['id_status'])].index[0]
                                        def_idx_status = int(df_status.index.get_loc(idx_status))
                                    except:
                                        def_idx_status = 0
                                    id_status_edit = st.selectbox("Status", df_status['id_status'].tolist(), index=def_idx_status, format_func=lambda x: map_status.get(x,str(x)), key=f"status_inline_{id_target}")
                                else:
                                    id_status_edit = st.number_input("ID Status", value=int(row['id_status'] or 1), key=f"status_num_inline_{id_target}")
                                vl_edit = st.number_input("Valor R$", value=float(row['vl_emenda'] or 0), min_value=0.0, step=1000.0, format="%.2f", key=f"vl_inline_{id_target}")
                            ds_obj_edit = st.text_area("Objetivo", value=str(row['ds_objetivo'] or ""), height=80, key=f"obj_inline_{id_target}")
                            ds_just_edit = st.text_area("Justificativa", value=str(row['ds_justificativa'] or ""), height=80, key=f"just_inline_{id_target}")
                            col_s1, col_s2 = st.columns([1,1])
                            with col_s1:
                                btn_up = st.form_submit_button("💾 Salvar Alterações", type="primary", use_container_width=True)
                            with col_s2:
                                btn_cancel = st.form_submit_button("❌ Cancelar", use_container_width=True)
                            if btn_up:
                                ok,msg = exec_sql("UPDATE bi_emenda SET nr_emenda=%s, nr_ano=%s, id_remetente=%s, id_status=%s, vl_emenda=%s, ds_objetivo=%s, ds_justificativa=%s, id_casa_legislativa_origem=%s, dt_atualizacao=now() WHERE id_emenda=%s", (nr_emenda_edit.strip(), int(nr_ano_edit), int(id_rem_edit), int(id_status_edit), float(vl_edit), ds_obj_edit.strip() or None, ds_just_edit.strip() or None, int(id_casa_edit), int(id_target)))
                                if ok:
                                    st.success(f"Emenda {id_target} atualizada!"); st.session_state['emenda_edit_target'] = None; st.rerun()
                                else:
                                    st.error(f"Erro: {msg}")
                            if btn_cancel:
                                st.session_state['emenda_edit_target'] = None; st.rerun()
                        st.divider()

            h_cols = st.columns([0.6, 1, 2, 1, 1.2, 0.7, 1.1, 0.8])
            headers = ["ID","Nº/Ano","Remetente","Tipo","Status","Casa","Valor","Ação"]
            for col, h in zip(h_cols, headers):
                col.markdown(f"**{h}**")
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
                        st.session_state['emenda_edit_target'] = int(row['id_emenda']); st.rerun()

            # RODAPÉ CENTRALIZADO
            st.markdown("<div style='margin:12px 0 6px 0;'></div>", unsafe_allow_html=True)
            render_pagination("bottom", total_pages)

            st.divider()
            with st.expander("🗑 Excluir Emenda"):
                id_del = st.selectbox("Excluir emenda", df_all['id_emenda'].tolist(), format_func=lambda x: f"ID {x} | {df_all[df_all.id_emenda==x].iloc[0]['nr_emenda']}/{df_all[df_all.id_emenda==x].iloc[0]['nr_ano']}", key="emenda_del")
                if st.button("🗑 Excluir Emenda", key="emenda_btn_del"):
                    ok,msg = exec_sql("DELETE FROM bi_emenda WHERE id_emenda=%s", (id_del,))
                    if ok:
                        st.success(f"Emenda {id_del} excluída!"); st.rerun()
                    else:
                        st.error(f"Erro: {msg}")

    elif active_tab == "➕ Nova Emenda":
        if df_rem.empty:
            st.warning("Nenhum remetente ativo cadastrado.")
        else:
            with st.form("form_emenda"):
                st.write("**Dados da Emenda**")
                col1,col2,col3 = st.columns(3)
                with col1:
                    nr_emenda = st.text_input("Número da Emenda *", placeholder="Ex: 001", max_chars=20)
                    nr_ano = st.number_input("Ano da Emenda *", min_value=2000, max_value=2035, value=datetime.now().year)
                with col2:
                    id_remetente_sel = st.selectbox("Remetente *", df_rem['id_remetente'].tolist(), format_func=lambda x: map_rem.get(x, str(x)))
                    id_casa_origem_sel = st.selectbox("Casa de Origem *", df_casas['id_casa'].tolist(), format_func=lambda x: map_casa.get(x, str(x))) if not df_casas.empty else 1
                with col3:
                    if not df_status.empty:
                        id_status_sel = st.selectbox("Status da Emenda *", df_status['id_status'].tolist(), format_func=lambda x: map_status.get(x, str(x)))
                    else:
                        id_status_sel = st.number_input("ID Status *", min_value=1, value=1)
                    vl_emenda = st.number_input("Valor da Emenda * (R$)", min_value=0.0, value=0.0, step=1000.0, format="%.2f")
                st.divider()
                ds_objetivo = st.text_area("Objetivo da Emenda *", height=100)
                ds_justificativa = st.text_area("Justificativa", height=120)
                btn = st.form_submit_button("Salvar Emenda", type="primary", use_container_width=True)
                if btn:
                    if not nr_emenda or not vl_emenda:
                        st.error("Preencha Número e Valor")
                    elif not ds_objetivo:
                        st.error("Preencha o Objetivo")
                    else:
                        new_id, msg = insert_emenda_returning(nr_emenda, nr_ano, id_remetente_sel, id_status_sel, vl_emenda, ds_objetivo, ds_justificativa, id_casa_origem_sel)
                        if new_id:
                            st.success(f"Emenda {nr_emenda}/{nr_ano} ID {new_id} cadastrada!")
                            st.session_state['pending_tab'] = "📋 Listar Emendas"
                            st.session_state['pending_edit_target'] = "CLEAR"
                            st.session_state['emenda_page'] = 0
                            st.rerun()
                        else:
                            st.error(f"Erro: {msg}")

    else:
        df = run_query("SELECT id_emenda, nr_emenda, nr_ano, id_remetente, id_status, vl_emenda, ds_objetivo, ds_justificativa, id_casa_legislativa_origem FROM bi_emenda ORDER BY nr_ano DESC, nr_emenda DESC")
        if df.empty:
            st.info("Nenhuma emenda para editar")
        else:
            default_edit_id = st.session_state.get('emenda_edit_target')
            if default_edit_id and default_edit_id in df['id_emenda'].tolist():
                default_idx = df['id_emenda'].tolist().index(default_edit_id)
            else:
                default_idx = 0
            id_edit = st.selectbox("Selecione emenda", df['id_emenda'].tolist(), index=default_idx, format_func=lambda x: f"ID {x} | {df[df.id_emenda==x].iloc[0]['nr_emenda']}/{df[df.id_emenda==x].iloc[0]['nr_ano']}", key="emenda_edit_sel")
            row = df[df.id_emenda==id_edit].iloc[0]
            with st.form("form_edit_emenda"):
                st.write(f"Editando Emenda ID **{id_edit}**")
                col1,col2,col3 = st.columns(3)
                with col1:
                    nr_emenda_edit = st.text_input("Número da Emenda", value=str(row['nr_emenda'] or ""), max_chars=20)
                    nr_ano_edit = st.number_input("Ano", min_value=2000, max_value=2035, value=int(row['nr_ano'] or datetime.now().year))
                with col2:
                    if not df_rem.empty:
                        try:
                            idx_rem = df_rem[df_rem.id_remetente==int(row['id_remetente'])].index[0]
                            def_idx_rem = int(df_rem.index.get_loc(idx_rem))
                        except:
                            def_idx_rem = 0
                        id_rem_edit = st.selectbox("Remetente", df_rem['id_remetente'].tolist(), index=def_idx_rem, format_func=lambda x: map_rem.get(x,str(x)), key="rem_edit_emenda")
                    else:
                        id_rem_edit = st.number_input("ID Remetente", value=int(row['id_remetente'] or 1))
                    if not df_casas.empty:
                        try:
                            idx_casa = df_casas[df_casas.id_casa==int(row['id_casa_legislativa_origem'])].index[0]
                            def_idx_casa = int(df_casas.index.get_loc(idx_casa))
                        except:
                            def_idx_casa = 0
                        id_casa_edit = st.selectbox("Casa Origem", df_casas['id_casa'].tolist(), index=def_idx_casa, format_func=lambda x: map_casa.get(x,str(x)), key="casa_edit_emenda")
                    else:
                        id_casa_edit = st.number_input("ID Casa Origem", value=int(row['id_casa_legislativa_origem'] or 1))
                with col3:
                    if not df_status.empty:
                        try:
                            idx_status = df_status[df_status.id_status==int(row['id_status'])].index[0]
                            def_idx_status = int(df_status.index.get_loc(idx_status))
                        except:
                            def_idx_status = 0
                        id_status_edit = st.selectbox("Status", df_status['id_status'].tolist(), index=def_idx_status, format_func=lambda x: map_status.get(x,str(x)), key="status_edit_emenda")
                    else:
                        id_status_edit = st.number_input("ID Status", value=int(row['id_status'] or 1))
                    vl_edit = st.number_input("Valor R$", value=float(row['vl_emenda'] or 0), min_value=0.0, step=1000.0, format="%.2f")
                ds_obj_edit = st.text_area("Objetivo", value=str(row['ds_objetivo'] or ""), height=100)
                ds_just_edit = st.text_area("Justificativa", value=str(row['ds_justificativa'] or ""), height=120)
                btn_up = st.form_submit_button("💾 Atualizar Emenda", type="primary", use_container_width=True)
                if btn_up:
                    ok,msg = exec_sql("UPDATE bi_emenda SET nr_emenda=%s, nr_ano=%s, id_remetente=%s, id_status=%s, vl_emenda=%s, ds_objetivo=%s, ds_justificativa=%s, id_casa_legislativa_origem=%s, dt_atualizacao=now() WHERE id_emenda=%s", (nr_emenda_edit.strip(), int(nr_ano_edit), int(id_rem_edit), int(id_status_edit), float(vl_edit), ds_obj_edit.strip() or None, ds_just_edit.strip() or None, int(id_casa_edit), int(id_edit)))
                    if ok:
                        st.success(f"Emenda {id_edit} atualizada!")
                        st.session_state['pending_tab'] = "📋 Listar Emendas"
                        st.session_state['pending_edit_target'] = "CLEAR"
                        st.rerun()
                    else:
                        st.error(f"Erro: {msg}")

            if st.button("⬅ Voltar para Lista", key="btn_voltar_edit_tab", use_container_width=True):
                st.session_state['pending_tab'] = "📋 Listar Emendas"
                st.session_state['pending_edit_target'] = "CLEAR"
                st.rerun()