import streamlit as st
from core.database import run_query, exec_sql
from datetime import datetime
import math

def fmt_data(d):
    if d is None or str(d) == "NaT" or str(d) == "":
        return "-"
    try:
        if hasattr(d, "strftime"):
            return d.strftime("%d/%m/%Y")
        return datetime.strptime(str(d)[:10], "%Y-%m-%d").strftime("%d/%m/%Y")
    except:
        return str(d)

def render():
    st.markdown('<meta name="google" content="notranslate">', unsafe_allow_html=True)
    st.markdown("""
    <div translate="no" class="notranslate" style='background:white; border-radius:18px; padding:22px; border:1px solid #efede8; margin-bottom:14px;'>
    <b style='font-size:16px;'>💸 Repasses da Emenda / Plano</b><br>
    <span style='font-size:12px; color:#9a9994;'>Emenda -> Plano (opcional) -> Parcelas | Banco/Agência/Conta + Datas</span>
    </div>""", unsafe_allow_html=True)

    if 'pending_rep_tab' not in st.session_state: st.session_state['pending_rep_tab'] = None
    if 'pending_rep_emenda_foco' not in st.session_state: st.session_state['pending_rep_emenda_foco'] = None
    if st.session_state['pending_rep_tab'] is not None:
        st.session_state['rep_tab'] = st.session_state['pending_rep_tab']
        st.session_state['pending_rep_tab'] = None
        if st.session_state['pending_rep_emenda_foco'] == "CLEAR":
            st.session_state['emenda_rep_foco'] = None
            st.session_state['rep_edit_id'] = None
            st.session_state['pending_rep_emenda_foco'] = None

    df_emendas = run_query("""
        SELECT e.id_emenda, e.nr_emenda, e.nr_ano, e.vl_emenda,
               r.nm_remetente, r.tp_remetente, s.nm_status
        FROM bi_emenda e
        LEFT JOIN bi_remetente r ON r.id_remetente = e.id_remetente
        LEFT JOIN bi_status_emenda s ON s.id_status = e.id_status
        ORDER BY e.nr_ano DESC, e.nr_emenda DESC
    """)
    df_planos_all = run_query("SELECT id_plano, id_emenda, nr_plano, ano_plano, vl_plano FROM bi_plano_trabalho ORDER BY ano_plano DESC, nr_plano DESC")
    df_bancos = run_query("SELECT id_banco, nm_banco, sigla_banco FROM bi_banco ORDER BY nm_banco")
    df_status_rep = run_query("SELECT id_status, nm_status FROM bi_status_repasse ORDER BY nm_status")
    df_status_em = run_query("SELECT id_status, nm_status FROM bi_status_emenda ORDER BY nm_status")
    if df_status_rep.empty: df_status_rep = df_status_em

    map_status = {row['id_status']: row['nm_status'] for _, row in df_status_rep.iterrows()} if not df_status_rep.empty else {}
    map_banco = {row['id_banco']: f"{row['sigla_banco'] or ''} - {row['nm_banco']}" for _, row in df_bancos.iterrows()} if not df_bancos.empty else {}
    map_emenda_label = {r['id_emenda']: f"{r['nr_emenda']}/{r['nr_ano']} | {r['nm_remetente']} | R$ {float(r['vl_emenda'] or 0):,.2f}" for _, r in df_emendas.iterrows()} if not df_emendas.empty else {}
    map_plano_label = {r['id_plano']: f"Plano {r['nr_plano']}/{r['ano_plano']} - R$ {float(r['vl_plano'] or 0):,.2f}" for _, r in df_planos_all.iterrows()} if not df_planos_all.empty else {}

    df_cards = run_query("""
        SELECT
            (SELECT COUNT(*) FROM bi_repasse) as total_rep,
            (SELECT COALESCE(SUM(vl_repasse),0) FROM bi_repasse) as vl_total,
            (SELECT COALESCE(SUM(vl_repasse),0) FROM bi_repasse WHERE dt_pagamento IS NOT NULL) as vl_pago,
            (SELECT COALESCE(SUM(vl_repasse),0) FROM bi_repasse WHERE dt_pagamento IS NULL) as vl_previsto,
            (SELECT COUNT(DISTINCT id_emenda) FROM bi_repasse) as qtd_emendas_com_rep
    """)
    total_rep = int(df_cards.iloc[0]['total_rep'] or 0) if not df_cards.empty else 0
    vl_total = float(df_cards.iloc[0]['vl_total'] or 0) if not df_cards.empty else 0
    vl_pago = float(df_cards.iloc[0]['vl_pago'] or 0) if not df_cards.empty else 0
    vl_previsto = float(df_cards.iloc[0]['vl_previsto'] or 0) if not df_cards.empty else 0
    qtd_com_rep = int(df_cards.iloc[0]['qtd_emendas_com_rep'] or 0) if not df_cards.empty else 0

    c1,c2,c3,c4 = st.columns(4)
    with c1: st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #06B6D4;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>💸 Total Repasses</div><div style='font-size:22px; font-weight:800;'>{total_rep} parcelas</div><div style='font-size:11px;'>{qtd_com_rep} emendas</div></div>", unsafe_allow_html=True)
    with c2: st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #27ae60;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>✅ Pago</div><div style='font-size:22px; font-weight:800;'>R$ {vl_pago:,.2f}</div></div>", unsafe_allow_html=True)
    with c3: st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #f39c12;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>⏰ A Receber</div><div style='font-size:22px; font-weight:800;'>R$ {vl_previsto:,.2f}</div></div>", unsafe_allow_html=True)
    with c4: st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #8e44ad;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>💰 Total Geral</div><div style='font-size:22px; font-weight:800;'>R$ {vl_total:,.2f}</div></div>", unsafe_allow_html=True)

    st.write("")
    if 'rep_tab' not in st.session_state: st.session_state['rep_tab'] = "📋 Listar Emendas"
    if 'emenda_rep_foco' not in st.session_state: st.session_state['emenda_rep_foco'] = None
    if 'rep_edit_id' not in st.session_state: st.session_state['rep_edit_id'] = None
    if 'rep_page' not in st.session_state: st.session_state['rep_page'] = 0
    if 'rep_filtros_aplicados' not in st.session_state:
        st.session_state['rep_filtros_aplicados'] = {"busca": "", "ano": "Todos", "tipo": "Todos", "status": "Todos"}

    def render_pagination(key_prefix, total_pages):
        # TODOS CENTRALIZADOS E MESMO TAMANHO
        st.markdown("""
        <style>
        div[data-testid="column"] button[kind="secondary"] {min-height: 38px!important;}
        </style>
        """, unsafe_allow_html=True)
        _, c1, c2, c3, c4, _ = st.columns([2, 1, 1, 1, 1, 2])
        with c1:
            if st.button("⏮", key=f"{key_prefix}_first", disabled=st.session_state['rep_page']==0, use_container_width=True):
                st.session_state['rep_page']=0; st.rerun()
        with c2:
            if st.button("◀", key=f"{key_prefix}_prev", disabled=st.session_state['rep_page']==0, use_container_width=True):
                st.session_state['rep_page']-=1; st.rerun()
        with c3:
            if st.button("▶", key=f"{key_prefix}_next", disabled=st.session_state['rep_page']>=total_pages-1, use_container_width=True):
                st.session_state['rep_page']+=1; st.rerun()
        with c4:
            if st.button("⏭", key=f"{key_prefix}_last", disabled=st.session_state['rep_page']>=total_pages-1, use_container_width=True):
                st.session_state['rep_page']=total_pages-1; st.rerun()
        st.markdown(f"<div style='text-align:center; font-size:11px; color:#9a9994; margin-top:4px;'>Pagina {st.session_state['rep_page']+1} de {total_pages}</div>", unsafe_allow_html=True)

    tab_options = ["📋 Listar Emendas", "📋 Listar Repasses", "➕ Novo Repasse"]
    st.segmented_control("Navegação", options=tab_options, key="rep_tab")
    active_tab = st.session_state['rep_tab']

    def mostrar_repasses_da_emenda(id_emenda):
        emenda = df_emendas[df_emendas.id_emenda==id_emenda].iloc[0]
        df_planos_emenda = df_planos_all[df_planos_all.id_emenda==id_emenda] if not df_planos_all.empty else []
        df_rep = run_query(f"""
            SELECT r.*, p.nr_plano, p.ano_plano, b.nm_banco, b.sigla_banco,
                   COALESCE(sr.nm_status, se.nm_status) as nm_status_rep
            FROM bi_repasse r
            LEFT JOIN bi_plano_trabalho p ON p.id_plano = r.id_plano
            LEFT JOIN bi_banco b ON b.id_banco = r.id_banco
            LEFT JOIN bi_status_repasse sr ON sr.id_status = r.id_status
            LEFT JOIN bi_status_emenda se ON se.id_status = r.id_status
            WHERE r.id_emenda = {int(id_emenda)}
            ORDER BY r.nr_parcela ASC, r.dt_prevista ASC
        """)
        vl_emenda = float(emenda['vl_emenda'] or 0)
        vl_rep_total = float(df_rep['vl_repasse'].sum() or 0) if not df_rep.empty else 0
        vl_pago_em = float(df_rep[df_rep['dt_pagamento'].notna()]['vl_repasse'].sum() or 0) if not df_rep.empty else 0

        st.markdown(f"""
        <div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; margin-bottom:14px; border-left:5px solid #06B6D4;'>
            <b>Emenda {emenda['nr_emenda']}/{emenda['nr_ano']} | {emenda['nm_remetente']}</b><br>
            <span style='font-size:12px;'>Valor Emenda: R$ {vl_emenda:,.2f} | Repasses: R$ {vl_rep_total:,.2f} (Pago R$ {vl_pago_em:,.2f}) | {len(df_planos_emenda)} planos | {len(df_rep)} parcelas</span>
        </div>""", unsafe_allow_html=True)

        col_lista, col_form = st.columns([1.3, 0.7])
        with col_lista:
            st.markdown('<span translate="no" class="notranslate"><b>💸 Parcelas desta Emenda</b></span>', unsafe_allow_html=True)
            if df_rep.empty:
                st.info("Nenhum repasse lançado.")
            else:
                for _, r in df_rep.iterrows():
                    pago = r['dt_pagamento'] is not None
                    is_edit = st.session_state['rep_edit_id'] == int(r['id_repasse'])
                    st.markdown(f"""
                    <div style='background:white; border-radius:12px; padding:12px; border:1px solid #efede8; margin-bottom:8px; border-left:5px solid {"#27ae60" if pago else "#f39c12"}; {"outline:2px solid #06B6D4;" if is_edit else ""}'>
                        <div style='display:flex; justify-content:space-between;'><b>Parcela {r['nr_parcela']} | {r['nr_plano'] or 'SEM PLANO'}/{r['ano_plano'] or ''}</b><span style='font-size:11px; background:{"#27ae60" if pago else "#f39c12"}; color:white; padding:2px 8px; border-radius:10px;'>{"PAGO" if pago else "PREVISTO"}</span></div>
                        <div style='font-weight:800; color:{"#27ae60" if pago else "#f39c12"};'>R$ {float(r['vl_repasse'] or 0):,.2f} | {r['nm_status_rep'] or ''}</div>
                        <div style='font-size:12px;'>{r['ds_objeto_repasse'] or ''}</div>
                        <div style='font-size:11px; color:#9a9994;'>Prev: {fmt_data(r['dt_prevista'])} | Pag: {fmt_data(r['dt_pagamento'])} | {r['sigla_banco'] or ''} Ag {r['nr_agencia'] or ''}</div>
                    </div>""", unsafe_allow_html=True)
                    c1,c2 = st.columns(2)
                    with c1:
                        if st.button("✏ Editar" if not is_edit else "❌ Cancelar", key=f"ed_rep_{r['id_repasse']}_{id_emenda}", use_container_width=True):
                            st.session_state['rep_edit_id'] = None if is_edit else int(r['id_repasse']); st.rerun()
                    with c2:
                        if st.button("🗑 Excluir", key=f"del_rep_{r['id_repasse']}_{id_emenda}", use_container_width=True):
                            ok,msg = exec_sql("DELETE FROM bi_repasse WHERE id_repasse=%s", (int(r['id_repasse']),))
                            if ok: st.success("Excluído!"); st.rerun()
                            else: st.error(msg)

        with col_form:
            if st.session_state['rep_edit_id']:
                df_e = run_query(f"SELECT * FROM bi_repasse WHERE id_repasse={int(st.session_state['rep_edit_id'])}")
                if not df_e.empty:
                    row = df_e.iloc[0]
                    st.markdown(f"#### ✏ Editar Parcela {row['nr_parcela']}")
                    with st.form(f"form_edit_rep_{row['id_repasse']}_{id_emenda}"):
                        planos_filtrados = df_planos_all[df_planos_all.id_emenda==id_emenda] if not df_planos_all.empty else df_planos_all
                        lista_planos = [None] + (planos_filtrados['id_plano'].tolist() if not planos_filtrados.empty else [])
                        idx_atual = 0
                        if row['id_plano'] is not None:
                            try: idx_atual = lista_planos.index(int(row['id_plano']))
                            except: idx_atual = 0
                        id_plano_sel = st.selectbox("Plano (Opcional)", lista_planos, index=idx_atual, format_func=lambda x: "SEM PLANO" if x is None else map_plano_label.get(x,str(x)))
                        ds_obj = st.text_input("Objeto *", value=str(row['ds_objeto_repasse'] or ""))
                        c1,c2 = st.columns(2)
                        with c1:
                            vl = st.number_input("Valor R$", value=float(row['vl_repasse'] or 0), step=100.0)
                            nr_parc = st.number_input("Nº Parcela", value=int(row['nr_parcela'] or 1), step=1)
                        with c2:
                            dt_prev = st.date_input("Dt Prevista", value=row['dt_prevista'] if row['dt_prevista'] else datetime.now().date(), format="DD/MM/YYYY")
                            dt_pag = st.date_input("Dt Pagamento", value=row['dt_pagamento'] if row['dt_pagamento'] else None, format="DD/MM/YYYY")
                        id_st = st.selectbox("Status", df_status_rep['id_status'].tolist(), format_func=lambda x: map_status.get(x,str(x))) if not df_status_rep.empty else None
                        id_banco_sel = st.selectbox("Banco", [None] + (df_bancos['id_banco'].tolist() if not df_bancos.empty else []), format_func=lambda x: "Sem banco" if x is None else map_banco.get(x,str(x)))
                        ag = st.text_input("Agência", value=str(row['nr_agencia'] or ""))
                        cc = st.text_input("Conta", value=str(row['nr_conta'] or ""))
                        btn_up = st.form_submit_button("💾 Salvar", type="primary", use_container_width=True)
                        if btn_up:
                            ok,msg = exec_sql("""
                                UPDATE bi_repasse SET id_plano=%s, ds_objeto_repasse=%s, vl_repasse=%s, nr_parcela=%s,
                                dt_prevista=%s, dt_pagamento=%s, id_status=%s, id_banco=%s, nr_agencia=%s, nr_conta=%s
                                WHERE id_repasse=%s
                            """, (int(id_plano_sel) if id_plano_sel else None, ds_obj.strip(), float(vl), int(nr_parc), dt_prev, dt_pag if dt_pag else None, int(id_st) if id_st else None, int(id_banco_sel) if id_banco_sel else None, ag.strip() or None, cc.strip() or None, int(row['id_repasse'])))
                            if ok: st.success("Atualizado!"); st.session_state['rep_edit_id']=None; st.rerun()
                            else: st.error(f"Erro: {msg}")
            else:
                st.markdown("#### ➕ Novo Repasse nesta Emenda")
                with st.form(f"form_new_rep_{id_emenda}"):
                    planos_filtrados = df_planos_all[df_planos_all.id_emenda==id_emenda] if not df_planos_all.empty else df_planos_all
                    if planos_filtrados.empty:
                        st.caption("Sem Plano vinculado.")
                        id_plano_sel = None
                    else:
                        lista_planos = [None] + planos_filtrados['id_plano'].tolist()
                        id_plano_sel = st.selectbox("Plano (Opcional)", lista_planos, format_func=lambda x: "SEM PLANO" if x is None else map_plano_label.get(x,str(x)))
                    ds_obj = st.text_input("Objeto *", placeholder="Ex: Parcela 1")
                    c1,c2 = st.columns(2)
                    with c1:
                        vl = st.number_input("Valor R$ *", value=0.0, step=500.0)
                        nr_parc = st.number_input("Nº Parcela *", value=1, step=1)
                    with c2:
                        dt_prev = st.date_input("Dt Prevista *", value=datetime.now().date(), format="DD/MM/YYYY")
                        dt_pag = st.date_input("Dt Pagamento", value=None, format="DD/MM/YYYY")
                    id_st = st.selectbox("Status *", df_status_rep['id_status'].tolist(), format_func=lambda x: map_status.get(x,str(x))) if not df_status_rep.empty else None
                    id_banco_sel = st.selectbox("Banco", [None] + (df_bancos['id_banco'].tolist() if not df_bancos.empty else []), format_func=lambda x: "Sem banco" if x is None else map_banco.get(x,str(x)))
                    ag = st.text_input("Agência")
                    cc = st.text_input("Conta")
                    btn_new = st.form_submit_button("💾 Incluir Repasse", type="primary", use_container_width=True)
                    if btn_new:
                        if not ds_obj.strip() or vl<=0:
                            st.error("Objeto e Valor obrigatórios")
                        else:
                            ok,msg = exec_sql("""
                                INSERT INTO bi_repasse (id_plano, ds_objeto_repasse, vl_repasse, nr_parcela, dt_prevista, dt_pagamento, id_status, id_emenda, id_banco, nr_agencia, nr_conta)
                                VALUES (%s,%s,%s,%s,%s)
                            """, (int(id_plano_sel) if id_plano_sel else None, ds_obj.strip(), float(vl), int(nr_parc), dt_prev, dt_pag if dt_pag else None, int(id_st) if id_st else None, int(id_emenda), int(id_banco_sel) if id_banco_sel else None, ag.strip() or None, cc.strip() or None))
                            if ok: st.success("Incluído!"); st.balloons(); st.rerun()
                            else: st.error(f"Erro: {msg}")

        if st.button("⬅ Voltar", key=f"voltar_{id_emenda}"):
            st.session_state['emenda_rep_foco']=None; st.session_state['rep_edit_id']=None; st.rerun()

    if active_tab == "📋 Listar Emendas":
        if st.session_state['emenda_rep_foco'] is not None:
            mostrar_repasses_da_emenda(st.session_state['emenda_rep_foco'])
            return

        col_f1, col_f2, col_f3, col_f4, col_f5 = st.columns([2, 1, 1.2, 1.2, 0.6])
        with col_f1:
            busca = st.text_input("🔍 Buscar", placeholder="Nº emenda, remetente...", key="rep_busca")
        with col_f2:
            anos = sorted(df_emendas['nr_ano'].dropna().unique().tolist(), reverse=True) if not df_emendas.empty else []
            ano_filtro = st.selectbox("Ano", ["Todos"] + anos, key="rep_ano_filtro")
        with col_f3:
            tipos = sorted(df_emendas['tp_remetente'].dropna().unique().tolist()) if not df_emendas.empty and 'tp_remetente' in df_emendas.columns else []
            tipo_filtro = st.selectbox("Tipo Remetente", ["Todos"] + tipos, key="rep_tipo_filtro")
        with col_f4:
            status_list = sorted(df_emendas['nm_status'].dropna().unique().tolist()) if not df_emendas.empty and 'nm_status' in df_emendas.columns else []
            status_filtro = st.selectbox("Status", ["Todos"] + status_list, key="rep_status_filtro")
        with col_f5:
            st.markdown("<div style='height:26px'></div>", unsafe_allow_html=True)
            if st.button("🔍", key="btn_lupa_rep", use_container_width=True):
                st.session_state['rep_filtros_aplicados'] = {"busca": busca, "ano": str(ano_filtro), "tipo": tipo_filtro, "status": status_filtro}
                st.session_state['rep_page'] = 0
                st.rerun()

        f_aplicados = st.session_state['rep_filtros_aplicados']
        df_f = df_emendas.copy()
        if f_aplicados["busca"]:
            b = f_aplicados["busca"].upper()
            df_f = df_f[df_f['nr_emenda'].astype(str).str.upper().str.contains(b, na=False) | df_f['nm_remetente'].astype(str).str.upper().str.contains(b, na=False)]
        if f_aplicados["ano"]!= "Todos":
            df_f = df_f[df_f['nr_ano'].astype(str) == f_aplicados["ano"]]
        if f_aplicados["tipo"]!= "Todos":
            df_f = df_f[df_f['tp_remetente'] == f_aplicados["tipo"]]
        if f_aplicados["status"]!= "Todos":
            df_f = df_f[df_f['nm_status'] == f_aplicados["status"]]

        df_resumo = run_query("SELECT id_emenda, COUNT(*) as qtd, COALESCE(SUM(vl_repasse),0) as total, COALESCE(SUM(CASE WHEN dt_pagamento IS NOT NULL THEN vl_repasse ELSE 0 END),0) as pago FROM bi_repasse GROUP BY id_emenda")
        map_qtd = {r['id_emenda']: int(r['qtd']) for _,r in df_resumo.iterrows()} if not df_resumo.empty else {}
        map_total = {r['id_emenda']: float(r['total']) for _,r in df_resumo.iterrows()} if not df_resumo.empty else {}
        map_pago = {r['id_emenda']: float(r['pago']) for _,r in df_resumo.iterrows()} if not df_resumo.empty else {}

        PAGE_SIZE=15
        total_pages = max(1, math.ceil(len(df_f)/PAGE_SIZE))
        if st.session_state['rep_page']>=total_pages: st.session_state['rep_page']=total_pages-1
        df_page = df_f.iloc[st.session_state['rep_page']*PAGE_SIZE:(st.session_state['rep_page']+1)*PAGE_SIZE]

        st.markdown("<div style='margin:10px 0 6px 0;'></div>", unsafe_allow_html=True)
        render_pagination("top", total_pages)

        h_cols = st.columns([1, 2, 1, 1.2, 1, 0.8])
        headers = ["Emenda","Remetente","Vl Emenda","Repasses","Pago","Ação"]
        for col, h in zip(h_cols, headers):
            col.markdown(f'<span translate="no" class="notranslate"><b>{h}</b></span>', unsafe_allow_html=True)

        for _, r in df_page.iterrows():
            qtd = map_qtd.get(r['id_emenda'],0); tot = map_total.get(r['id_emenda'],0); pago = map_pago.get(r['id_emenda'],0)
            c1,c2,c3,c4,c5,c6 = st.columns([1, 2, 1, 1.2, 1, 0.8])
            with c1: st.write(f"{r['nr_emenda']}/{r['nr_ano']}")
            with c2: st.write(f"{str(r['nm_remetente'] or '')[:30]}")
            with c3: st.write(f"R$ {float(r['vl_emenda'] or 0):,.2f}")
            with c4: st.write(f"{'🟢' if qtd>0 else '🔴'} {qtd}x | R$ {tot:,.2f}")
            with c5: st.write(f"R$ {pago:,.2f}")
            with c6:
                if st.button("✏", key=f"ver_rep_{r['id_emenda']}", use_container_width=True):
                    st.session_state['emenda_rep_foco']=int(r['id_emenda']); st.session_state['rep_edit_id']=None; st.rerun()

        render_pagination("bottom", total_pages)

    elif active_tab == "📋 Listar Repasses":
        df_all = run_query("""
            SELECT r.id_repasse, r.nr_parcela, r.vl_repasse, r.dt_prevista, r.dt_pagamento, r.ds_objeto_repasse,
                   e.nr_emenda, e.nr_ano, rm.nm_remetente,
                   p.nr_plano, p.ano_plano, b.sigla_banco,
                   COALESCE(sr.nm_status, se.nm_status) as nm_status_rep
            FROM bi_repasse r
            LEFT JOIN bi_emenda e ON e.id_emenda = r.id_emenda
            LEFT JOIN bi_remetente rm ON rm.id_remetente = e.id_remetente
            LEFT JOIN bi_plano_trabalho p ON p.id_plano = r.id_plano
            LEFT JOIN bi_banco b ON b.id_banco = r.id_banco
            LEFT JOIN bi_status_repasse sr ON sr.id_status = r.id_status
            LEFT JOIN bi_status_emenda se ON se.id_status = r.id_status
            ORDER BY r.dt_prevista DESC
        """)
        if df_all.empty:
            st.info("Nenhum repasse cadastrado.")
            return

        h_cols = st.columns([0.6, 0.8, 1.2, 1, 1, 2, 0.8])
        headers = ["ID","Parcela","Valor","Prevista","Pago","Objeto","Ação"]
        for col, h in zip(h_cols, headers):
            col.markdown(f'<span translate="no" class="notranslate"><b>{h}</b></span>', unsafe_allow_html=True)

        for _, r in df_all.iterrows():
            c1,c2,c3,c4,c5,c6,c7 = st.columns([0.6, 0.8, 1.2, 1, 1, 2, 0.8])
            with c1: st.write(f"{r['id_repasse']}")
            with c2: st.write(f"{r['nr_parcela']}")
            with c3: st.write(f"R$ {float(r['vl_repasse'] or 0):,.2f}")
            with c4: st.write(f"{fmt_data(r['dt_prevista'])}")
            with c5: st.write(f"{fmt_data(r['dt_pagamento'])}")
            with c6: st.write(f"{str(r['ds_objeto_repasse'] or '')[:30]}")
            with c7:
                if st.button("✏", key=f"edit_all_{r['id_repasse']}", use_container_width=True):
                    emenda_id = run_query(f"SELECT id_emenda FROM bi_repasse WHERE id_repasse={int(r['id_repasse'])}")
                    if not emenda_id.empty:
                        st.session_state['emenda_rep_foco'] = int(emenda_id.iloc[0]['id_emenda'])
                    st.session_state['rep_edit_id'] = int(r['id_repasse'])
                    st.session_state['rep_tab'] = "📋 Listar Emendas"
                    st.rerun()

    else:
        if df_emendas.empty:
            st.warning("Nenhuma emenda.")
            return
        id_em = st.selectbox("Emenda *", df_emendas['id_emenda'].tolist(), format_func=lambda x: map_emenda_label.get(x,str(x)), key="rep_rapido_em")
        mostrar_repasses_da_emenda(id_em)