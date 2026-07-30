import streamlit as st
from core.database import run_query, exec_sql, get_conn
from datetime import date, datetime
import math

def fmt_data(d):
    if d is None or str(d) in ("NaT",""):
        return "-"
    try:
        if hasattr(d, "strftime"):
            return d.strftime("%d/%m/%Y")
        return datetime.strptime(str(d)[:10], "%Y-%m-%d").strftime("%d/%m/%Y")
    except:
        return str(d)

def insert_execucao_returning(id_repasse_secretaria, id_emenda, id_fase, id_secretaria_executora, id_repasse, vl_previsto, dt_prevista, vl_executado, dt_realizada, ds_observacao, id_usuario_responsavel, vl_saldo):
    conn = get_conn()
    if not conn:
        return None, "Sem conexão"
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO bi_emenda_execucao
            (id_repasse_secretaria, id_emenda, id_fase, id_secretaria_executora, id_repasse, vl_previsto, dt_prevista, vl_executado, dt_realizada, ds_observacao, id_usuario_responsavel, vl_saldo)
            VALUES (%s,%s,%s,%s)
            RETURNING id_execucao
        """, (
            int(id_repasse_secretaria) if id_repasse_secretaria else None,
            int(id_emenda) if id_emenda else None,
            int(id_fase) if id_fase else None,
            int(id_secretaria_executora) if id_secretaria_executora else None,
            int(id_repasse) if id_repasse else None,
            float(vl_previsto) if vl_previsto else 0,
            dt_prevista if dt_prevista else None,
            float(vl_executado) if vl_executado else 0,
            dt_realizada if dt_realizada else None,
            ds_observacao.strip() if ds_observacao else None,
            int(id_usuario_responsavel) if id_usuario_responsavel else None,
            float(vl_saldo) if vl_saldo is not None else None
        ))
        nid = cur.fetchone()[0]
        conn.commit()
        cur.close()
        return nid, "OK"
    except Exception as e:
        conn.rollback()
        return None, str(e)

def render():
    st.markdown('<meta name="google" content="notranslate">', unsafe_allow_html=True)
    st.markdown("""
    <div translate="no" class="notranslate" style='background:white; border-radius:18px; padding:22px; border:1px solid #efede8; margin-bottom:14px;'>
    <b style='font-size:16px;'>🚀 Acompanhamento da Execução</b><br>
    <span style='font-size:12px; color:#9a9994;'>Emenda -> Repasse -> Execução por Fase/Secretaria</span>
    </div>""", unsafe_allow_html=True)

    if 'exec_tab' not in st.session_state: st.session_state['exec_tab'] = "📋 Listar Emendas"
    if 'emenda_exec_foco' not in st.session_state: st.session_state['emenda_exec_foco'] = None
    if 'exec_edit_id' not in st.session_state: st.session_state['exec_edit_id'] = None
    if 'exec_page' not in st.session_state: st.session_state['exec_page'] = 0
    if 'exec_filtros_aplicados' not in st.session_state:
        st.session_state['exec_filtros_aplicados'] = {"busca": "", "ano": "Todos", "tipo": "Todos", "status": "Todos"}

    df_emendas = run_query("""
        SELECT e.id_emenda, e.nr_emenda, e.nr_ano, e.vl_emenda, r.nm_remetente, r.tp_remetente, s.nm_status,
               COALESCE((SELECT SUM(vl_previsto) FROM bi_emenda_execucao WHERE id_emenda = e.id_emenda),0) as vl_previsto_exec,
               COALESCE((SELECT SUM(vl_executado) FROM bi_emenda_execucao WHERE id_emenda = e.id_emenda),0) as vl_executado_exec,
               COALESCE((SELECT COUNT(*) FROM bi_emenda_execucao WHERE id_emenda = e.id_emenda),0) as qtd_exec
        FROM bi_emenda e
        LEFT JOIN bi_remetente r ON r.id_remetente = e.id_remetente
        LEFT JOIN bi_status_emenda s ON s.id_status = e.id_status
        ORDER BY e.nr_ano DESC, e.nr_emenda DESC
    """)
    df_fases = run_query("SELECT id_fase, nm_fase, nr_ordem, cor FROM bi_execucao_fase ORDER BY nr_ordem")
    df_secretarias = run_query("SELECT id_secretaria, sigla_secretaria, nm_secretaria FROM bi_secretaria ORDER BY nm_secretaria")
    df_repasses = run_query("SELECT id_repasse, id_emenda, nr_parcela, vl_repasse FROM bi_repasse ORDER BY id_emenda, nr_parcela")
    df_usuarios = run_query("SELECT id_usuario, nm_usuario FROM bi_usuario ORDER BY nm_usuario LIMIT 100")

    map_emenda_label = {r['id_emenda']: f"{r['nr_emenda']}/{r['nr_ano']} | {r['nm_remetente']} | Exec: R$ {float(r['vl_executado_exec'] or 0):,.2f}" for _, r in df_emendas.iterrows()} if not df_emendas.empty else {}
    map_fase = {row['id_fase']: f"{row['nr_ordem']} - {row['nm_fase']}" for _, row in df_fases.iterrows()} if not df_fases.empty else {}
    map_sec = {row['id_secretaria']: f"{row['sigla_secretaria']} - {row['nm_secretaria']}" for _, row in df_secretarias.iterrows()} if not df_secretarias.empty else {}
    map_rep = {row['id_repasse']: f"Rep {row['id_repasse']} | Parc {row['nr_parcela']} - R$ {float(row['vl_repasse'] or 0):,.2f}" for _, row in df_repasses.iterrows()} if not df_repasses.empty else {}

    df_cards = run_query("SELECT COALESCE(SUM(vl_previsto),0) as total_prev, COALESCE(SUM(vl_executado),0) as total_exec, COUNT(*) as total_qtd FROM bi_emenda_execucao")
    total_prev = float(df_cards.iloc[0]['total_prev'] or 0) if not df_cards.empty else 0
    total_exec = float(df_cards.iloc[0]['total_exec'] or 0) if not df_cards.empty else 0
    total_qtd = int(df_cards.iloc[0]['total_qtd'] or 0) if not df_cards.empty else 0
    perc = (total_exec/total_prev*100) if total_prev>0 else 0

    c1,c2,c3,c4 = st.columns(4)
    with c1: st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #06B6D4;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>💰 Previsto</div><div style='font-size:22px; font-weight:800;'>R$ {total_prev:,.2f}</div><div style='font-size:11px;'>{total_qtd} exec</div></div>", unsafe_allow_html=True)
    with c2: st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #27ae60;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>✅ Executado</div><div style='font-size:22px; font-weight:800;'>R$ {total_exec:,.2f}</div><div style='font-size:11px;'>{perc:.1f}%</div></div>", unsafe_allow_html=True)
    with c3: st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #f39c12;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>⏰ Saldo</div><div style='font-size:22px; font-weight:800;'>R$ {total_prev-total_exec:,.2f}</div></div>", unsafe_allow_html=True)
    with c4: st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #8e44ad;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>📊 Execução</div><div style='font-size:22px; font-weight:800;'>{perc:.1f}%</div></div>", unsafe_allow_html=True)

    st.write("")

    def render_pagination(key_prefix, total_pages):
        _, c1, c2, c3, c4, _ = st.columns([2, 1, 1, 1, 1, 2])
        with c1:
            if st.button("⏮", key=f"{key_prefix}_first", disabled=st.session_state['exec_page']==0, use_container_width=True):
                st.session_state['exec_page']=0; st.rerun()
        with c2:
            if st.button("◀", key=f"{key_prefix}_prev", disabled=st.session_state['exec_page']==0, use_container_width=True):
                st.session_state['exec_page']-=1; st.rerun()
        with c3:
            if st.button("▶", key=f"{key_prefix}_next", disabled=st.session_state['exec_page']>=total_pages-1, use_container_width=True):
                st.session_state['exec_page']+=1; st.rerun()
        with c4:
            if st.button("⏭", key=f"{key_prefix}_last", disabled=st.session_state['exec_page']>=total_pages-1, use_container_width=True):
                st.session_state['exec_page']=total_pages-1; st.rerun()
        st.markdown(f"<div style='text-align:center; font-size:11px; color:#9a9994; margin-top:4px;'>Pagina {st.session_state['exec_page']+1} de {total_pages}</div>", unsafe_allow_html=True)

    tab_options = ["📋 Listar Emendas", "📋 Listar Execuções", "➕ Nova Execução"]
    st.segmented_control("Navegação", options=tab_options, key="exec_tab")
    active_tab = st.session_state['exec_tab']

    def mostrar_execucoes_da_emenda(id_emenda):
        emenda = df_emendas[df_emendas.id_emenda==id_emenda].iloc[0]
        df_rep_em = run_query(f"SELECT id_repasse, nr_parcela, vl_repasse FROM bi_repasse WHERE id_emenda={int(id_emenda)} ORDER BY nr_parcela")
        df_exec = run_query(f"""
            SELECT ex.*, f.nm_fase, f.nr_ordem, f.cor as fase_cor, sec.sigla_secretaria, sec.nm_secretaria, rep.nr_parcela, u.nm_usuario as responsavel
            FROM bi_emenda_execucao ex
            LEFT JOIN bi_execucao_fase f ON f.id_fase = ex.id_fase
            LEFT JOIN bi_secretaria sec ON sec.id_secretaria = ex.id_secretaria_executora
            LEFT JOIN bi_repasse rep ON rep.id_repasse = ex.id_repasse
            LEFT JOIN bi_usuario u ON u.id_usuario = ex.id_usuario_responsavel
            WHERE ex.id_emenda = {int(id_emenda)}
            ORDER BY f.nr_ordem ASC, ex.id_execucao ASC
        """)
        vl_prev = float(emenda['vl_previsto_exec'] or 0)
        vl_exec = float(emenda['vl_executado_exec'] or 0)

        st.markdown(f"""
        <div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; margin-bottom:14px; border-left:5px solid #06B6D4;'>
            <b>Emenda {emenda['nr_emenda']}/{emenda['nr_ano']} | {emenda['nm_remetente']}</b><br>
            <span style='font-size:12px;'>Prev Exec: R$ {vl_prev:,.2f} | Exec: R$ {vl_exec:,.2f} | {len(df_rep_em)} repasses | {len(df_exec)} execuções</span>
        </div>""", unsafe_allow_html=True)

        col_lista, col_form = st.columns([1.3, 0.7])
        with col_lista:
            st.markdown('<span translate="no" class="notranslate"><b>🚀 Execuções desta Emenda</b></span>', unsafe_allow_html=True)
            if df_exec.empty:
                st.info("Nenhuma execução lançada.")
            else:
                for _, r in df_exec.iterrows():
                    cor = r['fase_cor'] or "#06B6D4"
                    is_edit = st.session_state['exec_edit_id'] == int(r['id_execucao'])
                    perc_f = (float(r['vl_executado'] or 0)/float(r['vl_previsto'] or 1)*100) if r['vl_previsto'] else 0
                    st.markdown(f"""
                    <div style='background:white; border-radius:12px; padding:12px; border:1px solid #efede8; margin-bottom:8px; border-left:5px solid {cor}; {"outline:2px solid #06B6D4;" if is_edit else ""}'>
                        <div style='display:flex; justify-content:space-between;'><b>{r['nr_ordem'] or ''} - {r['nm_fase'] or 'SEM FASE'}</b><span style='font-size:11px; background:{cor}; color:white; padding:2px 8px; border-radius:10px;'>{perc_f:.0f}%</span></div>
                        <div style='font-weight:800; margin:4px 0;'>Prev R$ {float(r['vl_previsto'] or 0):,.2f} | Exec R$ {float(r['vl_executado'] or 0):,.2f} | Saldo R$ {float(r['vl_saldo'] or 0):,.2f}</div>
                        <div style='font-size:11px; color:#9a9994;'>{r['sigla_secretaria'] or ''} | Parc Repasse {r['nr_parcela'] or '-'} | {r['responsavel'] or ''} | {r['ds_observacao'] or ''}</div>
                        <div style='font-size:11px; color:#9a9994;'>Prev: {fmt_data(r['dt_prevista'])} | Real: {fmt_data(r['dt_realizada'])}</div>
                    </div>""", unsafe_allow_html=True)
                    c1,c2 = st.columns(2)
                    with c1:
                        if st.button("✏ Editar" if not is_edit else "❌ Cancelar", key=f"ed_exec_{r['id_execucao']}_{id_emenda}", use_container_width=True):
                            st.session_state['exec_edit_id'] = None if is_edit else int(r['id_execucao']); st.rerun()
                    with c2:
                        if st.button("🗑 Excluir", key=f"del_exec_{r['id_execucao']}_{id_emenda}", use_container_width=True):
                            ok,msg = exec_sql("DELETE FROM bi_emenda_execucao WHERE id_execucao=%s", (int(r['id_execucao']),))
                            if ok: st.success("Excluído!"); st.rerun()
                            else: st.error(msg)
        with col_form:
            if st.session_state['exec_edit_id']:
                df_e = run_query(f"SELECT * FROM bi_emenda_execucao WHERE id_execucao={int(st.session_state['exec_edit_id'])}")
                if not df_e.empty:
                    row = df_e.iloc[0]
                    st.markdown(f"#### ✏ Editar Execução {row['id_execucao']}")
                    with st.form(f"form_edit_exec_{row['id_execucao']}_{id_emenda}"):
                        vl_prev_edit = st.number_input("Valor Previsto", value=float(row['vl_previsto'] or 0))
                        dt_prev_edit = st.date_input("Data Prevista", value=row['dt_prevista'] if row['dt_prevista'] else date.today(), format="DD/MM/YYYY")
                        vl_exec_edit = st.number_input("Valor Executado", value=float(row['vl_executado'] or 0))
                        dt_real_edit = st.date_input("Data Realizada", value=row['dt_realizada'] if row['dt_realizada'] else None, format="DD/MM/YYYY")
                        vl_saldo_edit = st.number_input("Saldo", value=float(row['vl_saldo'] or 0))
                        ds_obs_edit = st.text_area("Observação", value=str(row['ds_observacao'] or ""))
                        if st.form_submit_button("💾 Salvar", type="primary", use_container_width=True):
                            ok,msg = exec_sql("UPDATE bi_emenda_execucao SET vl_previsto=%s, dt_prevista=%s, vl_executado=%s, dt_realizada=%s, vl_saldo=%s, ds_observacao=%s WHERE id_execucao=%s",
                                (float(vl_prev_edit), dt_prev_edit, float(vl_exec_edit), dt_real_edit if dt_real_edit else None, float(vl_saldo_edit), ds_obs_edit.strip() or None, int(row['id_execucao'])))
                            if ok: st.success("Atualizado!"); st.session_state['exec_edit_id']=None; st.rerun()
                            else: st.error(msg)
            else:
                st.markdown("#### ➕ Nova Execução nesta Emenda")
                with st.form(f"form_new_exec_{id_emenda}"):
                    df_rep_filtrado = df_repasses[df_repasses.id_emenda==id_emenda] if not df_repasses.empty else df_repasses
                    id_repasse_sel = None
                    if not df_rep_filtrado.empty:
                        id_repasse_sel = st.selectbox("Repasse *", df_rep_filtrado['id_repasse'].tolist(), format_func=lambda x: map_rep.get(x,str(x)))
                    id_fase_sel = st.selectbox("Fase *", df_fases['id_fase'].tolist(), format_func=lambda x: map_fase.get(x,str(x))) if not df_fases.empty else None
                    id_sec_sel = st.selectbox("Secretaria *", df_secretarias['id_secretaria'].tolist(), format_func=lambda x: map_sec.get(x,str(x))) if not df_secretarias.empty else None
                    id_user_sel = st.selectbox("Responsável", [None] + df_usuarios['id_usuario'].tolist(), format_func=lambda x: "SEM RESPONSAVEL" if x is None else df_usuarios[df_usuarios.id_usuario==x].iloc[0]['nm_usuario']) if not df_usuarios.empty else None
                    c1,c2 = st.columns(2)
                    with c1:
                        vl_previsto = st.number_input("Previsto *", value=1000.0, step=500.0)
                        dt_prevista = st.date_input("Dt Prevista *", value=date.today(), format="DD/MM/YYYY")
                    with c2:
                        vl_executado = st.number_input("Executado", value=0.0, step=500.0)
                        dt_realizada = st.date_input("Dt Realizada", value=None, format="DD/MM/YYYY")
                    vl_saldo_calc = vl_previsto - vl_executado
                    st.metric("Saldo", f"R$ {vl_saldo_calc:,.2f}")
                    ds_obs = st.text_area("Observação", height=80)
                    if st.form_submit_button("💾 Incluir", type="primary", use_container_width=True):
                        nid, msg = insert_execucao_returning(None, id_emenda, id_fase_sel, id_sec_sel, id_repasse_sel, vl_previsto, dt_prevista, vl_executado, dt_realizada if dt_realizada else None, ds_obs, id_user_sel, vl_saldo_calc)
                        if nid: st.success(f"ID {nid} criado!"); st.balloons(); st.rerun()
                        else: st.error(msg)
        if st.button("⬅ Voltar", key=f"voltar_exec_{id_emenda}"):
            st.session_state['emenda_exec_foco']=None; st.session_state['exec_edit_id']=None; st.rerun()

    if active_tab == "📋 Listar Emendas":
        if st.session_state['emenda_exec_foco'] is not None:
            mostrar_execucoes_da_emenda(st.session_state['emenda_exec_foco'])
            return

        col_f1, col_f2, col_f3, col_f4, col_f5 = st.columns([2, 1, 1.2, 1.2, 0.6])
        with col_f1:
            busca = st.text_input("🔍 Buscar", placeholder="Nº emenda, remetente...", key="exec_busca")
        with col_f2:
            anos = sorted(df_emendas['nr_ano'].dropna().unique().tolist(), reverse=True) if not df_emendas.empty else []
            ano_filtro = st.selectbox("Ano", ["Todos"] + anos, key="exec_ano_filtro")
        with col_f3:
            tipos = sorted(df_emendas['tp_remetente'].dropna().unique().tolist()) if not df_emendas.empty else []
            tipo_filtro = st.selectbox("Tipo Remetente", ["Todos"] + tipos, key="exec_tipo_filtro")
        with col_f4:
            status_list = sorted(df_emendas['nm_status'].dropna().unique().tolist()) if not df_emendas.empty else []
            status_filtro = st.selectbox("Status", ["Todos"] + status_list, key="exec_status_filtro")
        with col_f5:
            st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
            if st.button("🔍", key="btn_lupa_exec", use_container_width=True):
                st.session_state['exec_filtros_aplicados'] = {"busca": busca, "ano": str(ano_filtro), "tipo": tipo_filtro, "status": status_filtro}
                st.session_state['exec_page'] = 0
                st.rerun()

        f = st.session_state['exec_filtros_aplicados']
        f.setdefault("busca",""); f.setdefault("ano","Todos"); f.setdefault("tipo","Todos"); f.setdefault("status","Todos")
        df_f = df_emendas.copy()
        if f["busca"]:
            b = f["busca"].upper()
            df_f = df_f[df_f['nr_emenda'].astype(str).str.upper().str.contains(b, na=False) | df_f['nm_remetente'].astype(str).str.upper().str.contains(b, na=False)]
        if f["ano"]!= "Todos":
            df_f = df_f[df_f['nr_ano'].astype(str) == f["ano"]]
        if f["tipo"]!= "Todos":
            df_f = df_f[df_f['tp_remetente'] == f["tipo"]]
        if f["status"]!= "Todos":
            df_f = df_f[df_f['nm_status'] == f["status"]]

        PAGE_SIZE=15
        total_pages = max(1, math.ceil(len(df_f)/PAGE_SIZE))
        if st.session_state['exec_page']>=total_pages: st.session_state['exec_page']=total_pages-1
        df_page = df_f.iloc[st.session_state['exec_page']*PAGE_SIZE:(st.session_state['exec_page']+1)*PAGE_SIZE]

        st.markdown("<div style='margin:10px 0 6px 0;'></div>", unsafe_allow_html=True)
        render_pagination("top", total_pages)

        h_cols = st.columns([1, 2, 1, 1, 1, 0.8])
        headers = ["Emenda","Remetente","Vl Emenda","Previsto","Executado","Ação"]
        for col, htxt in zip(h_cols, headers):
            col.markdown(f'<span translate="no" class="notranslate"><b>{htxt}</b></span>', unsafe_allow_html=True)

        for _, r in df_page.iterrows():
            c1,c2,c3,c4,c5,c6 = st.columns([1, 2, 1, 1, 1, 0.8])
            with c1: st.write(f"{r['nr_emenda']}/{r['nr_ano']}")
            with c2: st.write(f"{str(r['nm_remetente'] or '')[:30]}")
            with c3: st.write(f"R$ {float(r['vl_emenda'] or 0):,.2f}")
            with c4: st.write(f"R$ {float(r['vl_previsto_exec'] or 0):,.2f} ({int(r['qtd_exec'])}x)")
            with c5: st.write(f"R$ {float(r['vl_executado_exec'] or 0):,.2f}")
            with c6:
                if st.button("✏", key=f"ver_exec_{r['id_emenda']}", use_container_width=True):
                    st.session_state['emenda_exec_foco']=int(r['id_emenda']); st.session_state['exec_edit_id']=None; st.rerun()

        render_pagination("bottom", total_pages)

    elif active_tab == "📋 Listar Execuções":
        df_all = run_query("""
            SELECT ex.id_execucao, ex.vl_previsto, ex.vl_executado, ex.dt_prevista, ex.dt_realizada,
                   e.nr_emenda, e.nr_ano, f.nm_fase, sec.sigla_secretaria
            FROM bi_emenda_execucao ex
            LEFT JOIN bi_emenda e ON e.id_emenda = ex.id_emenda
            LEFT JOIN bi_execucao_fase f ON f.id_fase = ex.id_fase
            LEFT JOIN bi_secretaria sec ON sec.id_secretaria = ex.id_secretaria_executora
            ORDER BY ex.id_execucao DESC LIMIT 200
        """)
        if df_all.empty:
            st.info("Nenhuma execução.")
            return
        # mostra com data formatada
        df_all['dt_prevista'] = df_all['dt_prevista'].apply(fmt_data)
        df_all['dt_realizada'] = df_all['dt_realizada'].apply(fmt_data)
        st.dataframe(df_all, use_container_width=True, hide_index=True)

    else:
        if df_emendas.empty:
            st.warning("Nenhuma emenda.")
            return
        id_em = st.selectbox("Emenda *", df_emendas['id_emenda'].tolist(), format_func=lambda x: map_emenda_label.get(x,str(x)), key="exec_rapido_em")
        mostrar_execucoes_da_emenda(id_em)