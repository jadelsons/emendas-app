import streamlit as st
from core.database import run_query, exec_sql, get_conn
from datetime import datetime

def insert_emenda_returning(nr_emenda, nr_ano, id_remetente, id_status, vl_emenda, ds_objetivo, ds_justificativa, id_casa_origem):
    conn = get_conn()
    if not conn:
        return None, "Sem conexão"
    try:
        cur = conn.cursor()
        cur.execute('''
            INSERT INTO bi_emenda (nr_emenda, nr_ano, id_remetente, id_status, vl_emenda, ds_objetivo, ds_justificativa, id_casa_legislativa_origem, dt_cadastro, id_usuario_cadastro)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s, now(), 1)
            RETURNING id_emenda
        ''', (nr_emenda.strip() if nr_emenda else None, int(nr_ano) if nr_ano else None, int(id_remetente) if id_remetente else None, int(id_status) if id_status else None, float(vl_emenda) if vl_emenda else 0, ds_objetivo.strip() or None, ds_justificativa.strip() or None, int(id_casa_origem) if id_casa_origem else None))
        new_id = cur.fetchone()[0]
        conn.commit()
        cur.close()
        return new_id, "OK"
    except Exception as e:
        conn.rollback()
        return None, str(e)

def insert_plano_returning(id_emenda, nr_plano, ano_plano, id_status, vl_plano, ds_objeto, ds_arquivo):
    conn = get_conn()
    if not conn:
        return None, "Sem conexão"
    try:
        cur = conn.cursor()
        cur.execute('''
            INSERT INTO bi_plano_trabalho (id_emenda, nr_plano, ano_plano, id_status, vl_plano, ds_objeto, ds_arquivo, dt_cadastro)
            VALUES (%s,%s,%s,%s,%s,%s,%s, now())
            RETURNING id_plano
        ''', (int(id_emenda) if id_emenda else None, nr_plano.strip() if nr_plano else None, int(ano_plano) if ano_plano else None, int(id_status) if id_status else None, float(vl_plano) if vl_plano else 0, ds_objeto.strip() if ds_objeto else None, ds_arquivo.strip() if ds_arquivo else None))
        new_id = cur.fetchone()[0]
        conn.commit()
        cur.close()
        return new_id, "OK"
    except Exception as e:
        conn.rollback()
        return None, str(e)

def render():
    st.markdown('''
    <div style='background:white; border-radius:18px; padding:22px; border:1px solid #efede8; margin-bottom:14px;'>
    <b style='font-size:16px;'>📄 Cadastro de Emenda Parlamentar + Planos de Trabalho</b><br>
    <span style='font-size:12px; color:#9a9994;'>Lista única com busca e edição em 1 clique | Ao editar emenda, gerencie TODOS os Planos de Trabalho da emenda na mesma tela | 1 Emenda = N Planos</span>
    </div>''', unsafe_allow_html=True)

    df_rem = run_query("SELECT id_remetente, nm_remetente, tp_remetente FROM bi_remetente WHERE ativo = true ORDER BY tp_remetente, nm_remetente")
    df_status = run_query("SELECT id_status, nm_status FROM bi_status_emenda ORDER BY nm_status")
    df_casas = run_query("SELECT id_casa, nm_casa, sigla_casa FROM bi_casa_legislativa ORDER BY sigla_casa")

    map_rem = {row['id_remetente']: f"{row['tp_remetente']} - {row['nm_remetente']}" for _, row in df_rem.iterrows()} if not df_rem.empty else {}
    map_status = {row['id_status']: f"{row['nm_status']}" for _, row in df_status.iterrows()} if not df_status.empty else {}
    map_casa = {row['id_casa']: f"{row['sigla_casa']} - {row['nm_casa']}" for _, row in df_casas.iterrows()} if not df_casas.empty else {}

    # 4 CARDS - padrão histórico
    df_cards = run_query("SELECT COUNT(*) as qtd_total, COALESCE(SUM(vl_emenda),0) as vl_total, COALESCE(AVG(vl_emenda),0) as vl_medio, COUNT(DISTINCT nr_ano) as qtd_anos, COUNT(DISTINCT id_remetente) as qtd_remetentes FROM bi_emenda")
    df_ano_atual = run_query(f"SELECT COUNT(*) as qtd, COALESCE(SUM(vl_emenda),0) as vl FROM bi_emenda WHERE nr_ano = {datetime.now().year}")
    df_cards_planos = run_query("SELECT COUNT(*) as qtd_planos, COALESCE(SUM(vl_plano),0) as vl_planos FROM bi_plano_trabalho")
    df_cards_hist = run_query("SELECT COUNT(DISTINCT id_emenda) as qtd_liberadas FROM bi_emenda_historico")

    if not df_cards.empty:
        total_qtd = int(df_cards.iloc[0]['qtd_total'] or 0)
        total_vl = float(df_cards.iloc[0]['vl_total'] or 0)
        medio = float(df_cards.iloc[0]['vl_medio'] or 0)
        qtd_anos = int(df_cards.iloc[0]['qtd_anos'] or 0)
    else:
        total_qtd = total_vl = medio = qtd_anos = 0

    qtd_ano_atual = int(df_ano_atual.iloc[0]['qtd'] or 0) if not df_ano_atual.empty else 0
    vl_ano_atual = float(df_ano_atual.iloc[0]['vl'] or 0) if not df_ano_atual.empty else 0
    qtd_planos = int(df_cards_planos.iloc[0]['qtd_planos'] or 0) if not df_cards_planos.empty else 0
    vl_planos = float(df_cards_planos.iloc[0]['vl_planos'] or 0) if not df_cards_planos.empty else 0
    qtd_liberadas = int(df_cards_hist.iloc[0]['qtd_liberadas'] or 0) if not df_cards_hist.empty else 0

    c1,c2,c3,c4 = st.columns(4)
    with c1:
        st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #06B6D4;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>💰 Total Previsto Emendas</div><div style='font-size:22px; font-weight:800; margin-top:6px;'>R$ {total_vl:,.2f}</div><div style='font-size:11px; color:#9a9994;'>{total_qtd} emendas | {qtd_anos} anos | {qtd_liberadas} liberadas</div></div>", unsafe_allow_html=True)
    with c2:
        st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #27ae60;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>📅 Ano Atual ({datetime.now().year})</div><div style='font-size:22px; font-weight:800; margin-top:6px;'>{qtd_ano_atual} emendas</div><div style='font-size:11px; color:#27ae60; font-weight:700;'>R$ {vl_ano_atual:,.2f}</div></div>", unsafe_allow_html=True)
    with c3:
        st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #f39c12;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>📑 Total Planos de Trabalho</div><div style='font-size:22px; font-weight:800; margin-top:6px;'>{qtd_planos} planos</div><div style='font-size:11px; color:#f39c12;'>R$ {vl_planos:,.2f} em planos</div></div>", unsafe_allow_html=True)
    with c4:
        st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #8e44ad;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>📊 Ticket Médio Emenda</div><div style='font-size:22px; font-weight:800; margin-top:6px;'>R$ {medio:,.2f}</div><div style='font-size:11px; color:#8e44ad;'>Média por emenda</div></div>", unsafe_allow_html=True)

    st.write("")

    if 'emenda_tab' not in st.session_state:
        st.session_state['emenda_tab'] = "📋 Listar Emendas"
    if 'emenda_edit_target' not in st.session_state:
        st.session_state['emenda_edit_target'] = None
    if 'plano_edit_target' not in st.session_state:
        st.session_state['plano_edit_target'] = None

    tab_options = ["📋 Listar Emendas", "➕ Nova Emenda", "✏️ Editar Emenda"]
    selected_tab = st.segmented_control("Navegação", options=tab_options, default=st.session_state['emenda_tab'], key="emenda_tab_control")
    if selected_tab:
        st.session_state['emenda_tab'] = selected_tab
    active_tab = st.session_state['emenda_tab']

    if active_tab == "📋 Listar Emendas":
        df_all = run_query('''
            SELECT e.id_emenda, e.nr_emenda, e.nr_ano, e.vl_emenda, e.ds_objetivo,
                   r.nm_remetente, r.tp_remetente, s.nm_status, c.sigla_casa as casa_origem,
                   COALESCE((SELECT COUNT(*) FROM bi_plano_trabalho p WHERE p.id_emenda = e.id_emenda),0) as qtd_planos,
                   COALESCE((SELECT SUM(vl_plano) FROM bi_plano_trabalho p WHERE p.id_emenda = e.id_emenda),0) as vl_em_planos,
                   COALESCE((SELECT COUNT(*) FROM bi_emenda_historico h WHERE h.id_emenda = e.id_emenda),0) as qtd_hist
            FROM bi_emenda e
            LEFT JOIN bi_remetente r ON r.id_remetente = e.id_remetente
            LEFT JOIN bi_status_emenda s ON s.id_status = e.id_status
            LEFT JOIN bi_casa_legislativa c ON c.id_casa = e.id_casa_legislativa_origem
            ORDER BY e.nr_ano DESC, e.nr_emenda DESC
        ''')

        if df_all.empty:
            st.info("Nenhuma emenda cadastrada.")
        else:
            col_f1, col_f2, col_f3, col_f4 = st.columns([2, 1.2, 1.2, 1.2])
            with col_f1:
                busca = st.text_input("🔍 Buscar", placeholder="Nº, remetente, objeto...", key="emenda_busca")
            with col_f2:
                anos = sorted(df_all['nr_ano'].dropna().unique().tolist(), reverse=True)
                ano_filtro = st.selectbox("Ano Emenda", ["Todos"] + anos, key="emenda_ano_filtro")
            with col_f3:
                status_list = sorted(df_all['nm_status'].dropna().unique().tolist()) if 'nm_status' in df_all.columns else []
                status_filtro = st.selectbox("Status", ["Todos"] + status_list, key="emenda_status_filtro")
            with col_f4:
                tipo_list = sorted(df_all['tp_remetente'].dropna().unique().tolist()) if 'tp_remetente' in df_all.columns else []
                tipo_filtro = st.selectbox("Tipo", ["Todos"] + tipo_list, key="emenda_tipo_filtro")

            df_filtrada = df_all.copy()
            if busca:
                b = busca.upper()
                df_filtrada = df_filtrada[
                    df_filtrada['nr_emenda'].astype(str).str.upper().str.contains(b, na=False) |
                    df_filtrada['nm_remetente'].astype(str).str.upper().str.contains(b, na=False) |
                    df_filtrada['ds_objetivo'].astype(str).str.upper().str.contains(b, na=False) |
                    df_filtrada['id_emenda'].astype(str).str.contains(b, na=False)
                ]
            if ano_filtro != "Todos":
                try:
                    df_filtrada = df_filtrada[df_filtrada['nr_ano'] == int(ano_filtro)]
                except:
                    pass
            if status_filtro != "Todos":
                df_filtrada = df_filtrada[df_filtrada['nm_status'] == status_filtro]
            if tipo_filtro != "Todos":
                df_filtrada = df_filtrada[df_filtrada['tp_remetente'] == tipo_filtro]

            df_page = df_filtrada.head(100)

            # ===== ÁREA DE EDIÇÃO EXPANDIDA COM PLANOS =====
            if st.session_state['emenda_edit_target']:
                id_target = st.session_state['emenda_edit_target']
                if id_target in df_all['id_emenda'].tolist():
                    df_edit_full = run_query(f"SELECT id_emenda, nr_emenda, nr_ano, id_remetente, id_status, vl_emenda, ds_objetivo, ds_justificativa, id_casa_legislativa_origem FROM bi_emenda WHERE id_emenda={int(id_target)}")
                    if not df_edit_full.empty:
                        row_emenda = df_edit_full.iloc[0]

                        # Busca dados da emenda completa para saldo
                        info_emenda = df_all[df_all.id_emenda==id_target].iloc[0]
                        vl_total_emenda = float(info_emenda['vl_emenda'] or 0)
                        qtd_planos_emenda = int(info_emenda['qtd_planos'] or 0)
                        vl_ja_em_planos = float(info_emenda['vl_em_planos'] or 0)
                        vl_saldo = vl_total_emenda - vl_ja_em_planos
                        qtd_hist = int(info_emenda['qtd_hist'] or 0)
                        is_mix = "MIX" in f"{str(info_emenda['ds_objetivo'] or '')} {str(info_emenda['nr_emenda'] or '')}".upper()
                        liberada = qtd_hist>0 or is_mix

                        st.markdown(f"<div style='background:#06B6D4; color:white; border-radius:12px; padding:14px 18px; margin:12px 0; display:flex; justify-content:space-between;'><div><b>✏️ Editando Emenda ID {id_target} - {info_emenda['nr_emenda']}/{info_emenda['nr_ano']} | {info_emenda['nm_remetente']} | R$ {vl_total_emenda:,.2f}</b></div><div style='font-size:12px;'>{'✅ Liberada' if liberada else '❌ Sem histórico'} | {qtd_planos_emenda} plano(s) | Saldo Plano R$ {vl_saldo:,.2f}</div></div>", unsafe_allow_html=True)

                        # FORM EDIT EMENDA
                        with st.form(f"form_edit_inline_{id_target}"):
                            col1,col2,col3 = st.columns(3)
                            with col1:
                                nr_emenda_edit = st.text_input("Número da Emenda", value=str(row_emenda['nr_emenda'] or ""), max_chars=20)
                                nr_ano_edit = st.number_input("Ano", min_value=2000, max_value=2035, value=int(row_emenda['nr_ano'] or datetime.now().year), key=f"ano_inline_{id_target}")
                            with col2:
                                if not df_rem.empty:
                                    try:
                                        idx_rem = df_rem[df_rem.id_remetente==int(row_emenda['id_remetente'])].index[0]
                                        def_idx_rem = int(df_rem.index.get_loc(idx_rem))
                                    except:
                                        def_idx_rem = 0
                                    id_rem_edit = st.selectbox("Remetente", df_rem['id_remetente'].tolist(), index=def_idx_rem, format_func=lambda x: map_rem.get(x,str(x)), key=f"rem_inline_{id_target}")
                                else:
                                    id_rem_edit = st.number_input("ID Remetente", value=int(row_emenda['id_remetente'] or 1), key=f"rem_num_inline_{id_target}")
                                if not df_casas.empty:
                                    try:
                                        idx_casa = df_casas[df_casas.id_casa==int(row_emenda['id_casa_legislativa_origem'])].index[0]
                                        def_idx_casa = int(df_casas.index.get_loc(idx_casa))
                                    except:
                                        def_idx_casa = 0
                                    id_casa_edit = st.selectbox("Casa Origem", df_casas['id_casa'].tolist(), index=def_idx_casa, format_func=lambda x: map_casa.get(x,str(x)), key=f"casa_inline_{id_target}")
                                else:
                                    id_casa_edit = st.number_input("ID Casa Origem", value=int(row_emenda['id_casa_legislativa_origem'] or 1), key=f"casa_num_inline_{id_target}")
                            with col3:
                                if not df_status.empty:
                                    try:
                                        idx_status = df_status[df_status.id_status==int(row_emenda['id_status'])].index[0]
                                        def_idx_status = int(df_status.index.get_loc(idx_status))
                                    except:
                                        def_idx_status = 0
                                    id_status_edit = st.selectbox("Status", df_status['id_status'].tolist(), index=def_idx_status, format_func=lambda x: map_status.get(x,str(x)), key=f"status_inline_{id_target}")
                                else:
                                    id_status_edit = st.number_input("ID Status", value=int(row_emenda['id_status'] or 1), key=f"status_num_inline_{id_target}")
                                vl_edit = st.number_input("Valor Emenda R$", value=float(row_emenda['vl_emenda'] or 0), min_value=0.0, step=1000.0, format="%.2f", key=f"vl_inline_{id_target}")
                            ds_obj_edit = st.text_area("Objetivo", value=str(row_emenda['ds_objetivo'] or ""), height=80, key=f"obj_inline_{id_target}")
                            ds_just_edit = st.text_area("Justificativa", value=str(row_emenda['ds_justificativa'] or ""), height=80, key=f"just_inline_{id_target}")
                            col_s1, col_s2 = st.columns([1,1])
                            with col_s1:
                                btn_up = st.form_submit_button("💾 Salvar Alterações Emenda", type="primary", use_container_width=True)
                            with col_s2:
                                btn_cancel = st.form_submit_button("❌ Fechar Edição", use_container_width=True)
                            if btn_up:
                                ok,msg = exec_sql("UPDATE bi_emenda SET nr_emenda=%s, nr_ano=%s, id_remetente=%s, id_status=%s, vl_emenda=%s, ds_objetivo=%s, ds_justificativa=%s, id_casa_legislativa_origem=%s, dt_atualizacao=now() WHERE id_emenda=%s", (nr_emenda_edit.strip(), int(nr_ano_edit), int(id_rem_edit), int(id_status_edit), float(vl_edit), ds_obj_edit.strip() or None, ds_just_edit.strip() or None, int(id_casa_edit), int(id_target)))
                                if ok:
                                    st.success(f"Emenda {id_target} atualizada!"); st.rerun()
                                else:
                                    st.error(f"Erro: {msg}")
                            if btn_cancel:
                                st.session_state['emenda_edit_target'] = None
                                st.session_state['plano_edit_target'] = None
                                st.rerun()

                        # ===== PLANOS DE TRABALHO DESTA EMENDA - DENTRO DA EDIÇÃO =====
                        st.markdown("---")
                        st.markdown(f"### 📑 Planos de Trabalho da Emenda {info_emenda['nr_emenda']}/{info_emenda['nr_ano']} - {qtd_planos_emenda} plano(s) | Saldo: R$ {vl_saldo:,.2f}")

                        df_planos = run_query(f'''
                            SELECT p.id_plano, p.nr_plano, p.ano_plano, p.vl_plano, p.ds_objeto, p.ds_arquivo, p.dt_cadastro,
                                   s.nm_status, s.id_status,
                                   (SELECT COALESCE(SUM(vl_repasse),0) FROM bi_repasse WHERE id_plano = p.id_plano) as vl_repassado
                            FROM bi_plano_trabalho p
                            LEFT JOIN bi_status_emenda s ON s.id_status = p.id_status
                            WHERE p.id_emenda = {int(id_target)}
                            ORDER BY p.ano_plano DESC, p.nr_plano DESC
                        ''')

                        col_list, col_form = st.columns([1.6, 1])

                        with col_list:
                            if df_planos.empty:
                                st.info("Nenhum plano de trabalho cadastrado para esta emenda. Crie o primeiro ao lado.")
                                if not liberada:
                                    st.warning("⚠️ Emenda ainda NÃO liberada (sem histórico e não é MIX). Você ainda pode criar plano, mas ideal é liberar primeiro no Histórico da Emenda.")
                            else:
                                st.markdown(f"**{len(df_planos)} plano(s) cadastrado(s) - Total R$ {float(df_planos['vl_plano'].astype(float).sum()):,.2f}**")
                                for _, prow in df_planos.iterrows():
                                    dt = prow['dt_cadastro']
                                    dt_str = dt.strftime("%d/%m/%Y") if hasattr(dt, 'strftime') else str(dt or '')[:10]
                                    perc = (float(prow['vl_repassado'] or 0) / float(prow['vl_plano'] or 1) * 100) if prow['vl_plano'] else 0
                                    is_editing_this = st.session_state.get('plano_edit_target') == int(prow['id_plano'])

                                    if is_editing_this:
                                        st.markdown(f"<div style='background:#e0f2fe; border-radius:12px; padding:12px; border:2px solid #06B6D4; margin-bottom:8px;'><b>✏️ Editando Plano {prow['nr_plano']}/{prow['ano_plano']}</b></div>", unsafe_allow_html=True)
                                        with st.form(f"form_edit_plano_{prow['id_plano']}"):
                                            c1,c2 = st.columns(2)
                                            with c1:
                                                nr_p_edit = st.text_input("Nº Plano", value=str(prow['nr_plano'] or ""), key=f"nr_p_edit_{prow['id_plano']}")
                                                ano_p_edit = st.number_input("Ano", min_value=2000, max_value=2035, value=int(prow['ano_plano'] or datetime.now().year), key=f"ano_p_edit_{prow['id_plano']}")
                                                vl_p_edit = st.number_input("Valor R$", value=float(prow['vl_plano'] or 0), format="%.2f", key=f"vl_p_edit_{prow['id_plano']}")
                                            with c2:
                                                if not df_status.empty:
                                                    try:
                                                        idx_s = df_status[df_status.id_status==int(prow['id_status'])].index[0]
                                                        def_s = int(df_status.index.get_loc(idx_s))
                                                    except:
                                                        def_s = 0
                                                    id_status_p_edit = st.selectbox("Status", df_status['id_status'].tolist(), index=def_s, format_func=lambda x: map_status.get(x,str(x)), key=f"status_p_edit_{prow['id_plano']}")
                                                else:
                                                    id_status_p_edit = st.number_input("ID Status", value=int(prow['id_status'] or 1), key=f"status_p_num_{prow['id_plano']}")
                                                ds_arq_p_edit = st.text_input("Arquivo/Link", value=str(prow['ds_arquivo'] or ""), key=f"arq_p_edit_{prow['id_plano']}")
                                            ds_obj_p_edit = st.text_area("Objeto", value=str(prow['ds_objeto'] or ""), height=80, key=f"obj_p_edit_{prow['id_plano']}")
                                            cc1, cc2, cc3 = st.columns(3)
                                            with cc1:
                                                b_save_p = st.form_submit_button("💾 Salvar", type="primary", use_container_width=True)
                                            with cc2:
                                                b_cancel_p = st.form_submit_button("❌ Cancelar", use_container_width=True)
                                            with cc3:
                                                b_del_p = st.form_submit_button("🗑️ Excluir", use_container_width=True)
                                            if b_save_p:
                                                ok,msg = exec_sql("UPDATE bi_plano_trabalho SET nr_plano=%s, ano_plano=%s, vl_plano=%s, id_status=%s, ds_objeto=%s, ds_arquivo=%s WHERE id_plano=%s", (nr_p_edit.strip(), int(ano_p_edit), float(vl_p_edit), int(id_status_p_edit), ds_obj_p_edit.strip() or None, ds_arq_p_edit.strip() or None, int(prow['id_plano'])))
                                                if ok:
                                                    st.success("Plano atualizado!"); st.session_state['plano_edit_target']=None; st.rerun()
                                                else:
                                                    st.error(msg)
                                            if b_cancel_p:
                                                st.session_state['plano_edit_target']=None; st.rerun()
                                            if b_del_p:
                                                ok,msg = exec_sql("DELETE FROM bi_plano_trabalho WHERE id_plano=%s", (int(prow['id_plano']),))
                                                if ok:
                                                    st.success("Plano excluído!"); st.session_state['plano_edit_target']=None; st.rerun()
                                                else:
                                                    st.error(f"Erro: {msg} - Verifique repasses vinculados")
                                    else:
                                        st.markdown(f'''
                                        <div style='background:white; border-radius:12px; padding:12px; border:1px solid #efede8; margin-bottom:8px; border-left:4px solid #06B6D4;'>
                                            <div style='display:flex; justify-content:space-between;'><b style='font-size:13px;'>Plano {prow['nr_plano']}/{prow['ano_plano']} - R$ {float(prow['vl_plano'] or 0):,.2f}</b><span style='font-size:10px; color:#9a9994;'>{dt_str} | {prow['nm_status'] or ''}</span></div>
                                            <div style='font-size:11px; color:#555; margin-top:4px;'>{str(prow['ds_objeto'] or '')[:120]}</div>
                                            <div style='font-size:10px; margin-top:6px;'><span style='background:#dcfce7; padding:3px 7px; border-radius:6px;'>Repassado: R$ {float(prow['vl_repassado'] or 0):,.2f} ({perc:.0f}%)</span> {f"📎 <a href='{prow['ds_arquivo']}' target='_blank'>Arquivo</a>" if prow['ds_arquivo'] else ""}</div>
                                        </div>''', unsafe_allow_html=True)
                                        cb1, cb2 = st.columns(2)
                                        with cb1:
                                            if st.button("✏️ Editar", key=f"btn_edit_p_{prow['id_plano']}", use_container_width=True):
                                                st.session_state['plano_edit_target']=int(prow['id_plano']); st.rerun()
                                        with cb2:
                                            if st.button("🗑️ Excluir", key=f"btn_del_p_{prow['id_plano']}", use_container_width=True):
                                                ok,msg = exec_sql("DELETE FROM bi_plano_trabalho WHERE id_plano=%s", (int(prow['id_plano']),))
                                                if ok:
                                                    st.success("Excluído!"); st.rerun()
                                                else:
                                                    st.error(f"Erro: {msg}")

                        with col_form:
                            st.markdown("#### ➕ Novo Plano desta Emenda")
                            st.caption(f"Emenda {info_emenda['nr_emenda']}/{info_emenda['nr_ano']} | Saldo disponível: R$ {vl_saldo:,.2f} | Total emenda: R$ {vl_total_emenda:,.2f}")
                            with st.form(f"form_new_plano_emenda_{id_target}"):
                                nr_plano_n = st.text_input("Nº Plano *", placeholder="Ex: 001/2025", key=f"nr_new_{id_target}")
                                ano_plano_n = st.number_input("Ano *", min_value=2000, max_value=2035, value=datetime.now().year, key=f"ano_new_{id_target}")
                                if not df_status.empty:
                                    id_status_n = st.selectbox("Status *", df_status['id_status'].tolist(), format_func=lambda x: map_status.get(x,str(x)), key=f"status_new_{id_target}")
                                else:
                                    id_status_n = st.number_input("ID Status *", min_value=1, value=1, key=f"status_new_num_{id_target}")
                                vl_plano_n = st.number_input("Valor R$ *", min_value=0.01, value=min(10000.0, vl_saldo if vl_saldo>0 else 1000.0), step=1000.0, format="%.2f", key=f"vl_new_{id_target}")
                                ds_arq_n = st.text_input("Arquivo / Link", placeholder="https://...", key=f"arq_new_{id_target}")
                                ds_obj_n = st.text_area("Objeto *", placeholder="Descreva objeto do plano...", height=100, key=f"obj_new_{id_target}")
                                btn_new_plano = st.form_submit_button("💾 Criar Plano", type="primary", use_container_width=True)
                                if btn_new_plano:
                                    if not nr_plano_n or not ds_obj_n:
                                        st.error("Preencha Nº e Objeto")
                                    elif vl_plano_n > vl_saldo and vl_saldo>0:
                                        st.error(f"Valor R$ {vl_plano_n:,.2f} maior que saldo R$ {vl_saldo:,.2f}")
                                    else:
                                        new_id, msg = insert_plano_returning(id_target, nr_plano_n, ano_plano_n, id_status_n, vl_plano_n, ds_obj_n, ds_arq_n)
                                        if new_id:
                                            st.success(f"✅ Plano {nr_plano_n}/{ano_plano_n} ID {new_id} criado!")
                                            st.balloons()
                                            st.rerun()
                                        else:
                                            st.error(f"Erro: {msg}")

                        st.divider()

            # LISTA DIRETA
            h_cols = st.columns([0.6, 1, 2, 1, 1.2, 0.7, 1.1, 0.6, 0.8])
            headers = ["ID","Nº/Ano","Remetente","Tipo","Status","Casa","Valor","Planos","Ação"]
            for col, h in zip(h_cols, headers):
                col.markdown(f"**{h}**")
            for _, row in df_page.iterrows():
                c1,c2,c3,c4,c5,c6,c7,c8,c9 = st.columns([0.6, 1, 2, 1, 1.2, 0.7, 1.1, 0.6, 0.8])
                with c1: st.write(f"{row['id_emenda']}")
                with c2: st.write(f"{row['nr_emenda']}/{row['nr_ano']}")
                with c3: st.write(f"{str(row['nm_remetente'] or '')[:24]}")
                with c4: st.write(f"{str(row['tp_remetente'] or '')[:8]}")
                with c5: st.write(f"{str(row['nm_status'] or '')[:14]}")
                with c6: st.write(f"{row['casa_origem'] or ''}")
                with c7: st.write(f"R$ {float(row['vl_emenda'] or 0):,.0f}")
                with c8: st.write(f"{int(row['qtd_planos'] or 0)}")
                with c9:
                    if st.button("✏️", key=f"btn_edit_list_{row['id_emenda']}", use_container_width=True):
                        st.session_state['emenda_edit_target'] = int(row['id_emenda'])
                        st.session_state['plano_edit_target'] = None
                        st.rerun()

            st.divider()
            with st.expander("🗑️ Excluir Emenda"):
                id_del = st.selectbox("Excluir emenda", df_all['id_emenda'].tolist(), format_func=lambda x: f"ID {x} | {df_all[df_all.id_emenda==x].iloc[0]['nr_emenda']}/{df_all[df_all.id_emenda==x].iloc[0]['nr_ano']}", key="emenda_del")
                if st.button("🗑️ Excluir Emenda", key="emenda_btn_del"):
                    ok,msg = exec_sql("DELETE FROM bi_emenda WHERE id_emenda=%s", (id_del,))
                    if ok:
                        st.success(f"Emenda {id_del} excluída!"); st.rerun()
                    else:
                        st.error(f"Erro: {msg} - Verifique planos/repasses vinculados")

    elif active_tab == "➕ Nova Emenda":
        if df_rem.empty:
            st.warning("Nenhum remetente ativo. Cadastre em Remetentes.")
        else:
            with st.form("form_emenda_new"):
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
                            st.session_state['emenda_edit_target'] = int(new_id)
                            st.session_state['emenda_tab'] = "📋 Listar Emendas"
                            st.rerun()
                        else:
                            st.error(f"Erro: {msg}")

    else:  # Editar manual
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
            if st.button("Abrir edição com Planos", type="primary"):
                st.session_state['emenda_edit_target'] = int(id_edit)
                st.session_state['emenda_tab'] = "📋 Listar Emendas"
                st.rerun()