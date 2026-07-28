import streamlit as st
from core.database import run_query, exec_sql, get_conn
from datetime import datetime
import math

def registrar_historico_e_atualizar_emenda(id_emenda, id_status_anterior, id_status_novo, ds_obs, id_usuario=1):
    conn = get_conn()
    if not conn:
        return False, "Sem conexão"
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO bi_emenda_historico (id_emenda, id_status_anterior, id_status_novo, ds_observacao, dt_alteracao, id_usuario)
            VALUES (%s,%s,%s,%s, now(), %s)
        """, (int(id_emenda), int(id_status_anterior) if id_status_anterior else None, int(id_status_novo), ds_obs, int(id_usuario)))
        cur.execute("UPDATE bi_emenda SET id_status=%s, dt_atualizacao=now() WHERE id_emenda=%s", (int(id_status_novo), int(id_emenda)))
        conn.commit()
        cur.close()
        return True, "OK"
    except Exception as e:
        conn.rollback()
        return False, str(e)

def render():
    st.markdown("""
    <div style='background:white; border-radius:18px; padding:22px; border:1px solid #efede8; margin-bottom:14px;'>
    <b style='font-size:16px;'>📜 Histórico e Liberação da Emenda</b><br>
    <span style='font-size:12px; color:#9a9994;'>Tabela: bi_emenda_historico | Lista única com busca e 1 clique | Cards com dados do fluxo de liberação</span>
    </div>""", unsafe_allow_html=True)

    # FIX PARA VOLTAR - igual do cadastro de emendas
    if 'pending_hist_tab' not in st.session_state:
        st.session_state['pending_hist_tab'] = None
    if 'pending_hist_edit_target' not in st.session_state:
        st.session_state['pending_hist_edit_target'] = None
    if st.session_state['pending_hist_tab'] is not None:
        st.session_state['hist_tab'] = st.session_state['pending_hist_tab']
        st.session_state['pending_hist_tab'] = None
        if st.session_state['pending_hist_edit_target'] == "CLEAR":
            st.session_state['hist_edit_target'] = None
            st.session_state['pending_hist_edit_target'] = None

    df_emendas = run_query("""
        SELECT e.id_emenda, e.nr_emenda, e.nr_ano, e.vl_emenda, e.ds_objetivo,
               r.nm_remetente, r.tp_remetente, s.nm_status, s.id_status as id_status_atual, c.sigla_casa
        FROM bi_emenda e
        LEFT JOIN bi_remetente r ON r.id_remetente = e.id_remetente
        LEFT JOIN bi_status_emenda s ON s.id_status = e.id_status
        LEFT JOIN bi_casa_legislativa c ON c.id_casa = e.id_casa_legislativa_origem
        ORDER BY e.nr_ano DESC, e.nr_emenda DESC
    """)
    df_status = run_query("SELECT id_status, nm_status FROM bi_status_emenda ORDER BY nm_status")
    map_status = {row['id_status']: row['nm_status'] for _, row in df_status.iterrows()} if not df_status.empty else {}
    map_emenda = {row['id_emenda']: f"{row['nr_emenda']}/{row['nr_ano']} | {row['nm_remetente']}" for _, row in df_emendas.iterrows()} if not df_emendas.empty else {}

    df_cards = run_query("""
        SELECT
            (SELECT COUNT(*) FROM bi_emenda_historico) as total_hist,
            (SELECT COUNT(DISTINCT id_emenda) FROM bi_emenda_historico) as qtd_emendas_com_hist,
            (SELECT COUNT(*) FROM bi_emenda) as total_emendas,
            (SELECT COUNT(*) FROM bi_emenda WHERE UPPER(ds_objetivo) LIKE '%MIX%') as qtd_mix
    """)
    df_hist_ano = run_query(f"SELECT COUNT(*) as qtd FROM bi_emenda_historico WHERE EXTRACT(YEAR FROM dt_alteracao) = {datetime.now().year}")

    if not df_cards.empty:
        total_hist = int(df_cards.iloc[0]['total_hist'] or 0)
        qtd_com_hist = int(df_cards.iloc[0]['qtd_emendas_com_hist'] or 0)
        total_emendas = int(df_cards.iloc[0]['total_emendas'] or 0)
        qtd_mix = int(df_cards.iloc[0]['qtd_mix'] or 0)
    else:
        total_hist = qtd_com_hist = total_emendas = qtd_mix = 0

    qtd_hist_ano = int(df_hist_ano.iloc[0]['qtd'] or 0) if not df_hist_ano.empty else 0
    qtd_sem_hist = total_emendas - qtd_com_hist

    c1,c2,c3,c4 = st.columns(4)
    with c1:
        st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #06B6D4;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>📜 Total Histórico</div><div style='font-size:22px; font-weight:800; margin-top:6px;'>{total_hist} registros</div><div style='font-size:11px; color:#9a9994;'>{qtd_com_hist} emendas com trilha</div></div>", unsafe_allow_html=True)
    with c2:
        st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #27ae60;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>✅ Emendas Liberadas</div><div style='font-size:22px; font-weight:800; margin-top:6px;'>{qtd_com_hist + qtd_mix}</div><div style='font-size:11px; color:#27ae60; font-weight:700;'>{qtd_mix} MIX + {qtd_com_hist} com histórico</div></div>", unsafe_allow_html=True)
    with c3:
        st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #f39c12;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>⏰ Pendentes</div><div style='font-size:22px; font-weight:800; margin-top:6px;'>{qtd_sem_hist}</div><div style='font-size:11px; color:#f39c12;'>Sem histórico ainda</div></div>", unsafe_allow_html=True)
    with c4:
        st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #8e44ad;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>📅 Movimentações em {datetime.now().year}</div><div style='font-size:22px; font-weight:800; margin-top:6px;'>{qtd_hist_ano}</div><div style='font-size:11px; color:#8e44ad;'>No ano atual</div></div>", unsafe_allow_html=True)

    st.write("")

    if 'hist_tab' not in st.session_state:
        st.session_state['hist_tab'] = "📋 Listar Histórico"
    if 'hist_edit_target' not in st.session_state:
        st.session_state['hist_edit_target'] = None
    if 'hist_filtros_aplicados' not in st.session_state:
        st.session_state['hist_filtros_aplicados'] = {"busca": "", "ano": "Todos", "status": "Todos", "tipo": "Todos"}
    if 'hist_page' not in st.session_state:
        st.session_state['hist_page'] = 0

    tab_options = ["📋 Listar Histórico", "➕ Novo Histórico", "📜 Timeline por Emenda"]
    # FIX: key direto no session_state para não precisar 2 cliques
    st.segmented_control("Navegação", options=tab_options, key="hist_tab")
    active_tab = st.session_state['hist_tab']

    def render_pagination_hist(key_prefix, total_pages):
        c1, c2, c3, c4, c5, c6, c7 = st.columns([3, 1, 1, 1, 1, 1, 3])
        with c2:
            if st.button("⏮", key=f"{key_prefix}_first", help="Primeira página", disabled=st.session_state['hist_page']==0, use_container_width=True):
                st.session_state['hist_page'] = 0
                st.rerun()
        with c3:
            if st.button("◀", key=f"{key_prefix}_prev", help="Anterior", disabled=st.session_state['hist_page']==0, use_container_width=True):
                st.session_state['hist_page'] -= 1
                st.rerun()
        with c4:
            st.markdown(f"<div style='text-align:center; margin-top:6px; color:#e5e7eb;'>|</div>", unsafe_allow_html=True)
        with c5:
            if st.button("▶", key=f"{key_prefix}_next", help="Próxima", disabled=st.session_state['hist_page']>=total_pages-1, use_container_width=True):
                st.session_state['hist_page'] += 1
                st.rerun()
        with c6:
            if st.button("⏭", key=f"{key_prefix}_last", help="Última página", disabled=st.session_state['hist_page']>=total_pages-1, use_container_width=True):
                st.session_state['hist_page'] = total_pages - 1
                st.rerun()

    # ===== LISTAR HISTÓRICO =====
    if active_tab == "📋 Listar Histórico":
        df_all = run_query("""
            SELECT h.id_historico, h.id_emenda, h.dt_alteracao, h.ds_observacao,
                   e.nr_emenda, e.nr_ano, e.vl_emenda,
                   r.nm_remetente, r.tp_remetente,
                   s_ant.nm_status as status_anterior,
                   s_novo.nm_status as status_novo,
                   c.sigla_casa
            FROM bi_emenda_historico h
            LEFT JOIN bi_emenda e ON e.id_emenda = h.id_emenda
            LEFT JOIN bi_remetente r ON r.id_remetente = e.id_remetente
            LEFT JOIN bi_status_emenda s_ant ON s_ant.id_status = h.id_status_anterior
            LEFT JOIN bi_status_emenda s_novo ON s_novo.id_status = h.id_status_novo
            LEFT JOIN bi_casa_legislativa c ON c.id_casa = e.id_casa_legislativa_origem
            ORDER BY h.dt_alteracao DESC
        """)

        if df_all.empty:
            st.info("Nenhum histórico lançado ainda.")
        else:
            col_f1, col_f2, col_f3, col_f4, col_f5 = st.columns([2, 1.1, 1.1, 1.1, 0.5])
            with col_f1:
                busca = st.text_input("🔍 Buscar", placeholder="Emenda, remetente, status, observação...", key="hist_busca")
            with col_f2:
                anos = sorted(df_all['nr_ano'].dropna().unique().tolist(), reverse=True) if 'nr_ano' in df_all.columns else []
                ano_filtro = st.selectbox("Ano Emenda", ["Todos"] + anos, key="hist_ano_filtro")
            with col_f3:
                status_novo_list = sorted(df_all['status_novo'].dropna().unique().tolist()) if 'status_novo' in df_all.columns else []
                status_filtro = st.selectbox("Status Novo", ["Todos"] + status_novo_list, key="hist_status_filtro")
            with col_f4:
                tipos = sorted(df_all['tp_remetente'].dropna().unique().tolist()) if 'tp_remetente' in df_all.columns else []
                tipo_filtro = st.selectbox("Tipo", ["Todos"] + tipos, key="hist_tipo_filtro")
            with col_f5:
                st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
                if st.button("🔍", key="btn_lupa_filtro", use_container_width=True):
                    st.session_state['hist_filtros_aplicados'] = {
                        "busca": busca,
                        "ano": str(ano_filtro),
                        "status": status_filtro,
                        "tipo": tipo_filtro
                    }
                    st.session_state['hist_page'] = 0
                    st.rerun()

            f_aplicados = st.session_state['hist_filtros_aplicados']
            df_filtrada = df_all.copy()
            if f_aplicados["busca"]:
                b = f_aplicados["busca"].upper()
                df_filtrada = df_filtrada[
                    df_filtrada['nr_emenda'].astype(str).str.upper().str.contains(b, na=False) |
                    df_filtrada['nm_remetente'].astype(str).str.upper().str.contains(b, na=False) |
                    df_filtrada['status_novo'].astype(str).str.upper().str.contains(b, na=False) |
                    df_filtrada['ds_observacao'].astype(str).str.upper().str.contains(b, na=False)
                ]
            if f_aplicados["ano"]!= "Todos":
                try:
                    df_filtrada = df_filtrada[df_filtrada['nr_ano'] == int(f_aplicados["ano"])]
                except:
                    pass
            if f_aplicados["status"]!= "Todos":
                df_filtrada = df_filtrada[df_filtrada['status_novo'] == f_aplicados["status"]]
            if f_aplicados["tipo"]!= "Todos":
                df_filtrada = df_filtrada[df_filtrada['tp_remetente'] == f_aplicados["tipo"]]

            PAGE_SIZE = 20
            total_reg = len(df_filtrada)
            total_pages = max(1, math.ceil(total_reg / PAGE_SIZE))
            if st.session_state['hist_page'] >= total_pages:
                st.session_state['hist_page'] = total_pages - 1
            if st.session_state['hist_page'] < 0:
                st.session_state['hist_page'] = 0
            start = st.session_state['hist_page'] * PAGE_SIZE
            end = start + PAGE_SIZE
            df_page = df_filtrada.iloc[start:end]

            st.markdown("<div style='margin:10px 0 6px 0;'></div>", unsafe_allow_html=True)
            render_pagination_hist("top", total_pages)

            if f_aplicados["busca"]!= "" or f_aplicados["ano"]!= "Todos" or f_aplicados["status"]!= "Todos" or f_aplicados["tipo"]!= "Todos":
                st.caption(f"🔍 Filtro aplicado: {len(df_filtrada)} registros")

            if st.session_state['hist_edit_target']:
                id_target = st.session_state['hist_edit_target']
                if id_target in df_all['id_historico'].tolist():
                    st.markdown(f"<div style='background:#06B6D4; color:white; border-radius:12px; padding:14px 18px; margin:12px 0;'><b>✏ Editando Histórico ID {id_target}</b> | Emenda {df_all[df_all.id_historico==id_target].iloc[0]['nr_emenda']}/{df_all[df_all.id_historico==id_target].iloc[0]['nr_ano']}</div>", unsafe_allow_html=True)
                    df_edit = run_query(f"SELECT * FROM bi_emenda_historico WHERE id_historico={int(id_target)}")
                    if not df_edit.empty:
                        row = df_edit.iloc[0]
                        id_emenda_do_hist = int(row['id_emenda'])
                        with st.form(f"form_edit_hist_{id_target}"):
                            col1,col2 = st.columns(2)
                            with col1:
                                st.text_input("ID Histórico", value=str(row['id_historico']), disabled=True)
                                st.text_input("Emenda", value=map_emenda.get(int(row['id_emenda']), str(row['id_emenda'])), disabled=True)
                            with col2:
                                if not df_status.empty:
                                    try:
                                        idx_ant = df_status[df_status.id_status==int(row['id_status_anterior'])].index[0] if row['id_status_anterior'] else 0
                                        def_ant = int(df_status.index.get_loc(idx_ant))
                                    except:
                                        def_ant = 0
                                    id_ant_edit = st.selectbox("Status Anterior", df_status['id_status'].tolist(), index=def_ant, format_func=lambda x: map_status.get(x,str(x)), key=f"ant_edit_{id_target}")
                                else:
                                    id_ant_edit = st.number_input("Status Anterior", value=int(row['id_status_anterior'] or 1), key=f"ant_num_{id_target}")
                                if not df_status.empty:
                                    try:
                                        idx_novo = df_status[df_status.id_status==int(row['id_status_novo'])].index[0]
                                        def_novo = int(df_status.index.get_loc(idx_novo))
                                    except:
                                        def_novo = 0
                                    id_novo_edit = st.selectbox("Status Novo", df_status['id_status'].tolist(), index=def_novo, format_func=lambda x: map_status.get(x,str(x)), key=f"novo_edit_{id_target}")
                                else:
                                    id_novo_edit = st.number_input("Status Novo", value=int(row['id_status_novo'] or 1), key=f"novo_num_{id_target}")
                            ds_obs_edit = st.text_area("Observação / Parecer", value=str(row['ds_observacao'] or ""), height=100, key=f"obs_edit_{id_target}")
                            col_s1, col_s2 = st.columns(2)
                            with col_s1:
                                btn_up = st.form_submit_button("💾 Salvar Alterações", type="primary", use_container_width=True)
                            with col_s2:
                                btn_cancel = st.form_submit_button("❌ Cancelar", use_container_width=True)
                            if btn_up:
                                ok,msg = exec_sql("UPDATE bi_emenda_historico SET id_status_anterior=%s, id_status_novo=%s, ds_observacao=%s WHERE id_historico=%s", (int(id_ant_edit), int(id_novo_edit), ds_obs_edit.strip() or None, int(id_target)))
                                if ok:
                                    st.success(f"Histórico {id_target} atualizado!"); st.session_state['hist_edit_target'] = None; st.rerun()
                                else:
                                    st.error(f"Erro: {msg}")
                            if btn_cancel:
                                st.session_state['hist_edit_target'] = None; st.rerun()

                        st.markdown("<div style='background:#fffbeb; border-radius:12px; padding:14px 18px; margin:14px 0 8px 0; border:1px dashed #facc15;'><b>➕ Incluir NOVO histórico para esta mesma emenda</b></div>", unsafe_allow_html=True)
                        emenda_atual = df_emendas[df_emendas.id_emenda==id_emenda_do_hist]
                        if not emenda_atual.empty:
                            st_atual_id = int(emenda_atual.iloc[0]['id_status_atual']) if emenda_atual.iloc[0]['id_status_atual'] else None
                            st_atual_nome = emenda_atual.iloc[0]['nm_status'] or "Sem status"
                        else:
                            st_atual_id = int(row['id_status_novo']) if row['id_status_novo'] else None
                            st_atual_nome = map_status.get(st_atual_id, str(st_atual_id))
                        with st.form(f"form_new_hist_in_edit_{id_target}"):
                            st.text_input("Status Anterior (atual da emenda)", value=st_atual_nome, disabled=True, key=f"st_ant_new_{id_target}")
                            opcoes_novo = [s for s in df_status['id_status'].tolist() if s!= st_atual_id] if st_atual_id else df_status['id_status'].tolist()
                            if not opcoes_novo:
                                opcoes_novo = df_status['id_status'].tolist()
                            id_novo_inclusao = st.selectbox("Novo Status *", opcoes_novo, format_func=lambda x: map_status.get(x, str(x)), key=f"st_novo_new_{id_target}")
                            ds_obs_nova = st.text_area("Observação do novo histórico *", placeholder="Ex: Emenda liberada após ajuste...", height=90, key=f"obs_new_{id_target}")
                            btn_new = st.form_submit_button(f"🚀 Incluir Novo Histórico para Emenda {id_emenda_do_hist}", type="primary", use_container_width=True)
                            if btn_new:
                                if not ds_obs_nova.strip():
                                    st.error("Preencha a observação do novo histórico")
                                else:
                                    ok, msg = registrar_historico_e_atualizar_emenda(id_emenda_do_hist, st_atual_id, id_novo_inclusao, ds_obs_nova.strip())
                                    if ok:
                                        st.success(f"✅ Novo histórico incluído! {st_atual_nome} → {map_status.get(id_novo_inclusao)}")
                                        st.session_state['hist_edit_target'] = None
                                        st.balloons()
                                        st.rerun()
                                    else:
                                        st.error(f"Erro ao incluir: {msg}")
                        st.divider()

            h_cols = st.columns([0.6, 1, 1.8, 1.5, 1.5, 1.2, 0.8])
            headers = ["ID","Emenda","Remetente","De → Para","Data","Obs","Ação"]
            for col, h in zip(h_cols, headers):
                col.markdown(f"**{h}**")
            for _, row in df_page.iterrows():
                c1,c2,c3,c4,c5,c6,c7 = st.columns([0.6, 1, 1.8, 1.5, 1.5, 1.2, 0.8])
                with c1: st.write(f"{row['id_historico']}")
                with c2: st.write(f"{row['nr_emenda']}/{row['nr_ano']}")
                with c3: st.write(f"{str(row['nm_remetente'] or '')[:22]}")
                with c4:
                    ant = str(row['status_anterior'] or 'INICIAL')[:12]
                    novo = str(row['status_novo'] or '')[:12]
                    st.write(f"{ant} → {novo}")
                with c5:
                    dt = row['dt_alteracao']
                    dt_str = dt.strftime("%d/%m/%y %H:%M") if hasattr(dt, 'strftime') else str(dt or '')[:16]
                    st.write(dt_str)
                with c6: st.write(f"{str(row['ds_observacao'] or '')[:30]}")
                with c7:
                    if st.button("✏", key=f"btn_edit_hist_{row['id_historico']}", use_container_width=True):
                        st.session_state['hist_edit_target'] = int(row['id_historico']); st.rerun()

            st.markdown("<div style='margin:12px 0 6px 0;'></div>", unsafe_allow_html=True)
            render_pagination_hist("bottom", total_pages)

            st.divider()
            with st.expander("🗑 Excluir Histórico"):
                id_del = st.selectbox("Excluir histórico", df_all['id_historico'].tolist(), format_func=lambda x: f"ID {x} | Emenda {df_all[df_all.id_historico==x].iloc[0]['nr_emenda']}/{df_all[df_all.id_historico==x].iloc[0]['nr_ano']} | {df_all[df_all.id_historico==x].iloc[0]['status_anterior']} → {df_all[df_all.id_historico==x].iloc[0]['status_novo']}", key="hist_del")
                if st.button("🗑 Excluir Histórico", key="hist_btn_del"):
                    ok,msg = exec_sql("DELETE FROM bi_emenda_historico WHERE id_historico=%s", (id_del,))
                    if ok:
                        st.success(f"Histórico {id_del} excluído!"); st.rerun()
                    else:
                        st.error(f"Erro: {msg}")

    elif active_tab == "➕ Novo Histórico":
        if df_emendas.empty:
            st.warning("Nenhuma emenda cadastrada.")
            return
        if df_status.empty:
            st.error("Nenhum status cadastrado em bi_status_emenda")
            return
        st.markdown("### 1⃣ Selecione a Emenda")
        id_emenda_sel = st.selectbox("Emenda *", df_emendas['id_emenda'].tolist(), format_func=lambda x: f"{df_emendas[df_emendas.id_emenda==x].iloc[0]['nr_emenda']}/{df_emendas[df_emendas.id_emenda==x].iloc[0]['nr_ano']} | {df_emendas[df_emendas.id_emenda==x].iloc[0]['nm_remetente']} | {df_emendas[df_emendas.id_emenda==x].iloc[0]['nm_status']} | R$ {float(df_emendas[df_emendas.id_emenda==x].iloc[0]['vl_emenda'] or 0):,.2f}", key="hist_emenda_sel_new")
        emenda = df_emendas[df_emendas.id_emenda==id_emenda_sel].iloc[0]
        status_atual_id = int(emenda['id_status_atual']) if emenda['id_status_atual'] else None
        status_atual_nome = emenda['nm_status'] or "Sem status"
        col1,col2,col3 = st.columns(3)
        with col1:
            st.markdown(f"<div style='background:white; border-radius:12px; padding:14px; border:1px solid #efede8;'><div style='font-size:11px; color:#9a9994;'>EMENDA</div><div style='font-weight:800;'>{emenda['nr_emenda']}/{emenda['nr_ano']}</div></div>", unsafe_allow_html=True)
        with col2:
            st.markdown(f"<div style='background:white; border-radius:12px; padding:14px; border:1px solid #efede8;'><div style='font-size:11px; color:#9a9994;'>STATUS ATUAL</div><div style='font-weight:800;'>{status_atual_nome}</div></div>", unsafe_allow_html=True)
        with col3:
            st.markdown(f"<div style='background:white; border-radius:12px; padding:14px; border:1px solid #efede8;'><div style='font-size:11px; color:#9a9994;'>REMETENTE</div><div style='font-weight:700; font-size:12px;'>{emenda['nm_remetente']} ({emenda['tp_remetente']})</div></div>", unsafe_allow_html=True)
        st.write("")
        with st.form("form_historico_new"):
            st.text_input("Status Anterior (atual da emenda)", value=status_atual_nome, disabled=True)
            opcoes_novo = [s for s in df_status['id_status'].tolist() if s!= status_atual_id] if status_atual_id else df_status['id_status'].tolist()
            if not opcoes_novo:
                opcoes_novo = df_status['id_status'].tolist()
            id_novo = st.selectbox("Novo Status *", opcoes_novo, format_func=lambda x: map_status.get(x, str(x)))
            ds_obs = st.text_area("Observação / Parecer *", placeholder="Ex: Análise técnica aprovada, liberada para plano de ação...", height=120)
            btn = st.form_submit_button("💾 Lançar Histórico e Avançar Emenda", type="primary", use_container_width=True)
            if btn:
                if not ds_obs.strip():
                    st.error("Preencha a observação/parecer")
                else:
                    ok, msg = registrar_historico_e_atualizar_emenda(id_emenda_sel, status_atual_id, id_novo, ds_obs.strip())
                    if ok:
                        st.success(f"✅ Histórico lançado! {status_atual_nome} → {map_status.get(id_novo)}")
                        st.session_state['pending_hist_tab'] = "📋 Listar Histórico"
                        st.session_state['hist_page'] = 0
                        st.balloons()
                        st.rerun()
                    else:
                        st.error(f"Erro: {msg}")

    else:
        if df_emendas.empty:
            st.warning("Nenhuma emenda cadastrada.")
            return
        id_emenda_timeline = st.selectbox("Selecione a Emenda para ver timeline", df_emendas['id_emenda'].tolist(), format_func=lambda x: f"{df_emendas[df_emendas.id_emenda==x].iloc[0]['nr_emenda']}/{df_emendas[df_emendas.id_emenda==x].iloc[0]['nr_ano']} | {df_emendas[df_emendas.id_emenda==x].iloc[0]['nm_remetente']} | R$ {float(df_emendas[df_emendas.id_emenda==x].iloc[0]['vl_emenda'] or 0):,.2f}", key="hist_timeline_sel")
        emenda = df_emendas[df_emendas.id_emenda==id_emenda_timeline].iloc[0]
        is_mix = "MIX" in f"{str(emenda['ds_objetivo'] or '')} {str(emenda['nr_emenda'] or '')}".upper()
        df_hist = run_query(f"""
            SELECT h.id_historico, h.dt_alteracao, h.ds_observacao,
                   s_ant.nm_status as status_anterior, s_novo.nm_status as status_novo
            FROM bi_emenda_historico h
            LEFT JOIN bi_status_emenda s_ant ON s_ant.id_status = h.id_status_anterior
            LEFT JOIN bi_status_emenda s_novo ON s_novo.id_status = h.id_status_novo
            WHERE h.id_emenda = {int(id_emenda_timeline)}
            ORDER BY h.dt_alteracao DESC
        """)
        if df_hist.empty:
            if is_mix:
                st.info("Emenda MIX - não precisa de histórico, já está liberada para Plano de Ação.")
            else:
                st.warning("⚠ Nenhum histórico lançado. Emenda ainda NÃO liberada para Plano de Ação.")
        else:
            st.success(f"✅ {len(df_hist)} movimentação(ões) - Emenda com trilha de liberação")
            for _, row in df_hist.iterrows():
                dt = row['dt_alteracao']
                dt_str = dt.strftime("%d/%m/%Y %H:%M") if hasattr(dt, 'strftime') else str(dt)
                st.markdown(f"""
                <div style='background:white; border-radius:12px; padding:14px; border:1px solid #efede8; margin-bottom:8px; border-left:4px solid #06B6D4;'>
                <div style='display:flex; justify-content:space-between;'>
                    <div><b>{row['status_anterior'] or 'INICIAL'} → {row['status_novo']}</b></div>
                    <div style='font-size:11px; color:#9a9994;'>{dt_str}</div>
                </div>
                <div style='font-size:13px; margin-top:6px; color:#444;'>{row['ds_observacao'] or '<i>Sem observação</i>'}</div>
                </div>
                """, unsafe_allow_html=True)
            if not is_mix:
                st.markdown("<div style='background:#dcfce7; border-radius:12px; padding:16px; border:1px solid #86efac; margin-top:12px;'><b>✅ Liberada para Plano de Ação</b></div>", unsafe_allow_html=True)