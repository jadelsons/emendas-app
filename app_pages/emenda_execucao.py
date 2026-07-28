import streamlit as st
from core.database import run_query, exec_sql, get_conn
from datetime import date, datetime

def insert_execucao_returning(id_repasse_secretaria, id_emenda, id_fase, id_secretaria_executora, id_repasse, vl_previsto, dt_prevista, vl_executado, dt_realizada, ds_observacao, id_usuario_responsavel, vl_saldo):
    conn = get_conn()
    if not conn:
        return None, "Sem conexão"
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO bi_emenda_execucao 
            (id_repasse_secretaria, id_emenda, id_fase, id_secretaria_executora, id_repasse, vl_previsto, dt_prevista, vl_executado, dt_realizada, ds_observacao, id_usuario_responsavel, vl_saldo)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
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

def get_emendas():
    return run_query("""
        SELECT e.id_emenda, e.nr_emenda, e.nr_ano, e.vl_emenda,
               r.nm_remetente, s.nm_status,
               COALESCE((SELECT SUM(vl_previsto) FROM bi_emenda_execucao WHERE id_emenda = e.id_emenda),0) as vl_previsto_exec,
               COALESCE((SELECT SUM(vl_executado) FROM bi_emenda_execucao WHERE id_emenda = e.id_emenda),0) as vl_executado_exec,
               COALESCE((SELECT COUNT(*) FROM bi_emenda_execucao WHERE id_emenda = e.id_emenda),0) as qtd_exec
        FROM bi_emenda e
        LEFT JOIN bi_remetente r ON r.id_remetente = e.id_remetente
        LEFT JOIN bi_status_emenda s ON s.id_status = e.id_status
        ORDER BY e.nr_ano DESC, e.nr_emenda DESC
    """)

def render():
    st.markdown("""
    <div style='background:white; border-radius:18px; padding:22px; border:1px solid #efede8; margin-bottom:14px;'>
    <b style='font-size:16px;'>🚀 Acompanhamento da Execução das Emendas</b><br>
    <span style='font-size:12px; color:#9a9994;'>Tabela: bi_emenda_execucao | FK: bi_emenda, bi_execucao_fase, bi_secretaria, bi_repasse, bi_repasse_secretaria | Fluxo: Emenda → Repasse → Execução por Fase/Secretaria</span>
    </div>""", unsafe_allow_html=True)

    df_emendas = get_emendas()
    df_fases = run_query("SELECT id_fase, nm_fase, nr_ordem, cor FROM bi_execucao_fase ORDER BY nr_ordem")
    df_secretarias = run_query("SELECT id_secretaria, sigla_secretaria, nm_secretaria FROM bi_secretaria ORDER BY nm_secretaria")
    df_repasses = run_query("SELECT id_repasse, id_emenda, nr_parcela, vl_repasse, ds_objeto_repasse FROM bi_repasse ORDER BY id_emenda, nr_parcela")
    df_rep_sec = run_query("SELECT id_repasse_secretaria, id_repasse, id_secretaria FROM bi_repasse_secretaria ORDER BY id_repasse_secretaria DESC LIMIT 200")
    df_usuarios = run_query("SELECT id_usuario, nm_usuario FROM bi_usuario ORDER BY nm_usuario LIMIT 100")

    map_emenda = {row['id_emenda']: f"{row['nr_emenda']}/{row['nr_ano']} | {row['nm_remetente']} | R$ {float(row['vl_emenda'] or 0):,.2f} | Exec: R$ {float(row['vl_executado_exec'] or 0):,.2f}" for _, row in df_emendas.iterrows()} if not df_emendas.empty else {}
    map_fase = {row['id_fase']: f"{row['nr_ordem']} - {row['nm_fase']}" for _, row in df_fases.iterrows()} if not df_fases.empty else {}
    map_fase_cor = {row['id_fase']: row['cor'] for _, row in df_fases.iterrows()} if not df_fases.empty else {}
    map_sec = {row['id_secretaria']: f"{row['sigla_secretaria']} - {row['nm_secretaria']}" for _, row in df_secretarias.iterrows()} if not df_secretarias.empty else {}
    map_rep = {row['id_repasse']: f"Repasse {row['id_repasse']} | Emenda {row['id_emenda']} Parc {row['nr_parcela']} - R$ {float(row['vl_repasse'] or 0):,.2f}" for _, row in df_repasses.iterrows()} if not df_repasses.empty else {}
    map_rep_sec = {}
    if not df_rep_sec.empty:
        for _, row in df_rep_sec.iterrows():
            sec_nome = map_sec.get(row['id_secretaria'], f"Sec {row['id_secretaria']}")
            map_rep_sec[row['id_repasse_secretaria']] = f"RS {row['id_repasse_secretaria']} | Rep {row['id_repasse']} | {sec_nome}"

    tab1, tab2, tab3, tab4 = st.tabs(["📋 Listar Execuções", "📑 Por Emenda", "➕ Nova Execução", "✏️ Editar / Baixa"])

    # ================= ABA 1 - LISTAR =================
    with tab1:
        df = run_query("""
            SELECT ex.id_execucao, ex.vl_previsto, ex.dt_prevista, ex.vl_executado, ex.dt_realizada, ex.vl_saldo, ex.ds_observacao, ex.dt_cadastro,
                   e.nr_emenda, e.nr_ano, e.vl_emenda as vl_total_emenda,
                   r.nm_remetente,
                   f.nm_fase, f.nr_ordem, f.cor as fase_cor,
                   sec.sigla_secretaria, sec.nm_secretaria,
                   rep.nr_parcela as rep_parcela, rep.vl_repasse as rep_valor,
                   u.nm_usuario as responsavel
            FROM bi_emenda_execucao ex
            LEFT JOIN bi_emenda e ON e.id_emenda = ex.id_emenda
            LEFT JOIN bi_remetente r ON r.id_remetente = e.id_remetente
            LEFT JOIN bi_execucao_fase f ON f.id_fase = ex.id_fase
            LEFT JOIN bi_secretaria sec ON sec.id_secretaria = ex.id_secretaria_executora
            LEFT JOIN bi_repasse rep ON rep.id_repasse = ex.id_repasse
            LEFT JOIN bi_usuario u ON u.id_usuario = ex.id_usuario_responsavel
            ORDER BY e.nr_ano DESC, e.nr_emenda DESC, f.nr_ordem ASC, ex.id_execucao DESC
        """)
        if df.empty:
            st.info("Nenhuma execução cadastrada ainda. Cadastre a primeira na aba ➕ Nova Execução.")
            st.caption("Dica: Primeiro cadastre Fases (em 02 • CADASTROS BÁSICOS > Fases Execução) e Secretarias.")
        else:
            total_prev = df['vl_previsto'].astype(float).sum()
            total_exec = df['vl_executado'].astype(float).sum()
            total_saldo = total_prev - total_exec
            perc = (total_exec/total_prev*100) if total_prev>0 else 0

            c1,c2,c3,c4 = st.columns(4)
            with c1:
                st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #06B6D4;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>💰 Total Previsto</div><div style='font-size:20px; font-weight:800; margin-top:6px;'>R$ {total_prev:,.2f}</div><div style='font-size:11px; color:#9a9994;'>{len(df)} execuções</div></div>", unsafe_allow_html=True)
            with c2:
                st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #27ae60;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>✅ Total Executado</div><div style='font-size:20px; font-weight:800; margin-top:6px;'>R$ {total_exec:,.2f}</div><div style='font-size:11px; color:#27ae60; font-weight:700;'>{perc:.1f}%</div></div>", unsafe_allow_html=True)
            with c3:
                st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #f39c12;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>⏰ Saldo</div><div style='font-size:20px; font-weight:800; margin-top:6px;'>R$ {total_saldo:,.2f}</div></div>", unsafe_allow_html=True)
            with c4:
                cor = "#27ae60" if perc>=100 else "#f39c12" if perc>=50 else "#e74c3c"
                st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid {cor};'><div style='font-size:11px; color:#9a9994; font-weight:700;'>📊 Execução</div><div style='font-size:20px; font-weight:800; margin-top:6px; color:{cor};'>{perc:.1f}%</div></div>", unsafe_allow_html=True)

            st.write("")
            # Filtros
            colF1, colF2 = st.columns(2)
            with colF1:
                filtro_emenda = st.selectbox("Filtrar por Emenda", ["Todas"] + df_emendas['id_emenda'].tolist(), format_func=lambda x: "Todas" if x=="Todas" else map_emenda.get(x,str(x)), key="filtro_emenda_list")
            with colF2:
                filtro_fase = st.selectbox("Filtrar por Fase", ["Todas"] + df_fases['id_fase'].tolist(), format_func=lambda x: "Todas" if x=="Todas" else map_fase.get(x,str(x)), key="filtro_fase_list")

            df_filtrado = df.copy()
            if filtro_emenda!="Todas":
                df_filtrado = df_filtrado[df_filtrado['nr_emenda'].isin(df_emendas[df_emendas.id_emenda==filtro_emenda]['nr_emenda'].tolist())]  # fallback simples
                # melhor filtrar direto por id via query se precisar, aqui filtra por emenda selecionada usando query
                df_filtrado = run_query(f"""
                    SELECT ex.id_execucao, ex.vl_previsto, ex.dt_prevista, ex.vl_executado, ex.dt_realizada, ex.vl_saldo, ex.ds_observacao,
                           e.nr_emenda, e.nr_ano, r.nm_remetente, f.nm_fase, sec.sigla_secretaria, rep.nr_parcela
                    FROM bi_emenda_execucao ex
                    LEFT JOIN bi_emenda e ON e.id_emenda = ex.id_emenda
                    LEFT JOIN bi_remetente r ON r.id_remetente = e.id_remetente
                    LEFT JOIN bi_execucao_fase f ON f.id_fase = ex.id_fase
                    LEFT JOIN bi_secretaria sec ON sec.id_secretaria = ex.id_secretaria_executora
                    LEFT JOIN bi_repasse rep ON rep.id_repasse = ex.id_repasse
                    WHERE ex.id_emenda = {int(filtro_emenda)}
                    ORDER BY f.nr_ordem, ex.id_execucao DESC
                """)

            df_show = df_filtrado.copy()
            rename_map = {
                "id_execucao": "ID Execução",
                "nr_emenda": "Nº Emenda",
                "nr_ano": "Ano Emenda",
                "nm_remetente": "Remetente",
                "nm_fase": "Fase Execução",
                "nr_ordem": "Ordem Fase",
                "sigla_secretaria": "Sigla Secretaria",
                "nm_secretaria": "Secretaria Executora",
                "vl_previsto": "Valor Previsto (R$)",
                "dt_prevista": "Data Prevista",
                "vl_executado": "Valor Executado (R$)",
                "dt_realizada": "Data Realizada",
                "vl_saldo": "Saldo (R$)",
                "ds_observacao": "Observação",
                "rep_parcela": "Parcela Repasse",
                "rep_valor": "Valor Repasse (R$)",
                "responsavel": "Responsável",
                "dt_cadastro": "Data Cadastro"
            }
            df_show = df_show.rename(columns={k:v for k,v in rename_map.items() if k in df_show.columns})
            st.dataframe(df_show, use_container_width=True, hide_index=True,
                         column_config={
                             "Valor Previsto (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                             "Valor Executado (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                             "Saldo (R$)": st.column_config.NumberColumn(format="R$ %.2f"),
                         })

            st.divider()
            c1,c2 = st.columns([3,1])
            with c1:
                id_del = st.selectbox("Excluir execução", df['id_execucao'].tolist(), format_func=lambda x: f"ID {x} | Emenda {df[df.id_execucao==x].iloc[0]['nr_emenda']}/{df[df.id_execucao==x].iloc[0]['nr_ano']} Fase {df[df.id_execucao==x].iloc[0]['nm_fase']} - R$ {float(df[df.id_execucao==x].iloc[0]['vl_previsto'] or 0):,.2f}", key="exec_del")
            with c2:
                st.write("")
                if st.button("🗑️ Excluir", key="exec_btn_del"):
                    ok,msg = exec_sql("DELETE FROM bi_emenda_execucao WHERE id_execucao=%s", (id_del,))
                    if ok: st.success(f"Execução {id_del} excluída!"); st.rerun()
                    else: st.error(msg)

    # ================= ABA 2 - POR EMENDA =================
    with tab2:
        if df_emendas.empty:
            st.info("Nenhuma emenda cadastrada.")
        else:
            id_emenda_view = st.selectbox("Selecione a Emenda para acompanhar", df_emendas['id_emenda'].tolist(), format_func=lambda x: map_emenda.get(x,str(x)), key="emenda_exec_view")
            emenda = df_emendas[df_emendas.id_emenda==id_emenda_view].iloc[0]
            vl_total = float(emenda['vl_emenda'] or 0)
            vl_prev = float(emenda['vl_previsto_exec'] or 0)
            vl_exec = float(emenda['vl_executado_exec'] or 0)
            vl_saldo_em = vl_total - vl_exec
            perc = (vl_exec/vl_total*100) if vl_total>0 else 0

            st.markdown(f"""
            <div style='background:white; border-radius:18px; padding:22px; border:1px solid #efede8; border-left:5px solid #06B6D4; margin-bottom:14px;'>
            <b>📄 Emenda {emenda['nr_emenda']}/{emenda['nr_ano']}</b> - {emenda['nm_remetente']} | Status: {emenda['nm_status']}<br>
            <span style='font-size:12px; color:#9a9994;'>Valor Emenda: R$ {vl_total:,.2f} | Previsto Execução: R$ {vl_prev:,.2f} | Executado: R$ {vl_exec:,.2f}</span>
            </div>""", unsafe_allow_html=True)

            c1,c2,c3,c4 = st.columns(4)
            with c1: st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #06B6D4;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>💰 Total Emenda</div><div style='font-size:18px; font-weight:800;'>R$ {vl_total:,.2f}</div></div>", unsafe_allow_html=True)
            with c2: st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #3498db;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>📋 Previsto Execução</div><div style='font-size:18px; font-weight:800;'>R$ {vl_prev:,.2f}</div></div>", unsafe_allow_html=True)
            with c3: st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #27ae60;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>✅ Executado</div><div style='font-size:18px; font-weight:800;'>R$ {vl_exec:,.2f}</div><div style='font-size:11px; color:#27ae60;'>{perc:.1f}%</div></div>", unsafe_allow_html=True)
            with c4: st.markdown(f"<div style='background:white; border-radius:18px; padding:18px; border:1px solid #efede8; border-left:5px solid #f39c12;'><div style='font-size:11px; color:#9a9994; font-weight:700;'>⏰ Saldo Emenda</div><div style='font-size:18px; font-weight:800;'>R$ {vl_saldo_em:,.2f}</div></div>", unsafe_allow_html=True)

            st.write("")
            # Repasses da emenda
            st.markdown(f"#### 💸 Repasses da Emenda {emenda['nr_emenda']}/{emenda['nr_ano']}")
            df_rep_em = run_query(f"SELECT id_repasse, nr_parcela, vl_repasse, dt_prevista, dt_pagamento FROM bi_repasse WHERE id_emenda={int(id_emenda_view)} ORDER BY nr_parcela")
            if df_rep_em.empty:
                st.info("Nenhum repasse para esta emenda.")
            else:
                df_rep_em_show = df_rep_em.rename(columns={"id_repasse":"ID Repasse","nr_parcela":"Nº Parcela","vl_repasse":"Valor Repasse (R$)","dt_prevista":"Data Prevista","dt_pagamento":"Data Pagamento"})
                st.dataframe(df_rep_em_show, use_container_width=True, hide_index=True)

            st.markdown("#### 🚀 Execuções por Fase")
            df_exec_em = run_query(f"""
                SELECT ex.id_execucao, ex.vl_previsto, ex.vl_executado, ex.vl_saldo, ex.dt_prevista, ex.dt_realizada, ex.ds_observacao,
                       f.nm_fase, f.nr_ordem, f.cor as fase_cor,
                       sec.sigla_secretaria, sec.nm_secretaria,
                       rep.nr_parcela
                FROM bi_emenda_execucao ex
                LEFT JOIN bi_execucao_fase f ON f.id_fase = ex.id_fase
                LEFT JOIN bi_secretaria sec ON sec.id_secretaria = ex.id_secretaria_executora
                LEFT JOIN bi_repasse rep ON rep.id_repasse = ex.id_repasse
                WHERE ex.id_emenda = {int(id_emenda_view)}
                ORDER BY f.nr_ordem ASC, ex.id_execucao ASC
            """)
            if df_exec_em.empty:
                st.info("Nenhuma execução lançada para esta emenda. Cadastre na aba ➕ Nova Execução.")
            else:
                # Timeline por fase
                for _, row in df_exec_em.iterrows():
                    cor = row['fase_cor'] or "#3498db"
                    vl_p = float(row['vl_previsto'] or 0)
                    vl_e = float(row['vl_executado'] or 0)
                    perc_f = (vl_e/vl_p*100) if vl_p>0 else 0
                    st.markdown(f"""
                    <div style='background:white; border-radius:12px; padding:14px; border:1px solid #efede8; border-left:5px solid {cor}; margin-bottom:8px;'>
                    <div style='display:flex; justify-content:space-between;'>
                    <div><b style='color:{cor};'>{row['nr_ordem']} - {row['nm_fase']}</b> | {row['sigla_secretaria'] or ''} - {row['nm_secretaria'] or 'Sem secretaria'} | Parcela Repasse: {row['nr_parcela'] or '-'}<br>
                    <span style='font-size:11px; color:#9a9994;'>Previsto: R$ {vl_p:,.2f} | Executado: R$ {vl_e:,.2f} | Saldo: R$ {float(row['vl_saldo'] or 0):,.2f} | {perc_f:.1f}%</span><br>
                    <span style='font-size:11px;'>{row['ds_observacao'] or ''}</span></div>
                    <div style='text-align:right; font-size:11px; color:#9a9994;'>ID {row['id_execucao']}<br>Prev: {str(row['dt_prevista'] or '')[:10]}<br>Real: {str(row['dt_realizada'] or '')[:10]}</div>
                    </div></div>
                    """, unsafe_allow_html=True)

                st.dataframe(df_exec_em.rename(columns={
                    "id_execucao":"ID","nm_fase":"Fase","sigla_secretaria":"Sigla Sec","nm_secretaria":"Secretaria","vl_previsto":"Previsto (R$)","vl_executado":"Executado (R$)","vl_saldo":"Saldo (R$)","dt_prevista":"Data Prevista","dt_realizada":"Data Realizada"
                }), use_container_width=True, hide_index=True)

    # ================= ABA 3 - NOVA =================
    with tab3:
        if df_emendas.empty:
            st.warning("Cadastre emendas primeiro.")
            return
        st.markdown("### 1️⃣ Emenda e Repasse")
        col1,col2 = st.columns(2)
        with col1:
            id_emenda_sel = st.selectbox("Emenda *", df_emendas['id_emenda'].tolist(), format_func=lambda x: map_emenda.get(x,str(x)), key="exec_emenda_sel")
            # Filtra repasses da emenda selecionada
            df_rep_filtrado = df_repasses[df_repasses.id_emenda==id_emenda_sel] if not df_repasses.empty else df_repasses
            if not df_rep_filtrado.empty:
                id_repasse_sel = st.selectbox("Repasse vinculado *", df_rep_filtrado['id_repasse'].tolist(), format_func=lambda x: map_rep.get(x,str(x)), key="exec_repasse_sel")
            else:
                id_repasse_sel = st.number_input("ID Repasse * (nenhum repasse desta emenda)", min_value=1, value=1)
                st.caption("Dica: Cadastre repasse para esta emenda em Repasses primeiro.")

            if not df_rep_sec.empty:
                df_rs_filt = df_rep_sec[df_rep_sec.id_repasse==id_repasse_sel] if 'id_repasse_sel' in locals() else df_rep_sec
                if not df_rs_filt.empty:
                    id_rep_sec_sel = st.selectbox("Repasse Secretaria (opcional)", [None] + df_rs_filt['id_repasse_secretaria'].tolist(), format_func=lambda x: "Nenhum" if x is None else map_rep_sec.get(x,str(x)), key="exec_repsec_sel")
                else:
                    id_rep_sec_sel = None
            else:
                id_rep_sec_sel = None

        with col2:
            if not df_fases.empty:
                id_fase_sel = st.selectbox("Fase de Execução *", df_fases['id_fase'].tolist(), format_func=lambda x: map_fase.get(x,str(x)), key="exec_fase_sel")
                # Mostra cor da fase
                cor_f = map_fase_cor.get(id_fase_sel, "#3498db")
                st.markdown(f"<div style='background:{cor_f}; height:8px; border-radius:4px;'></div>", unsafe_allow_html=True)
            else:
                id_fase_sel = st.number_input("ID Fase * (cadastre fases primeiro)", min_value=1, value=1)

            if not df_secretarias.empty:
                id_sec_sel = st.selectbox("Secretaria Executora *", df_secretarias['id_secretaria'].tolist(), format_func=lambda x: map_sec.get(x,str(x)), key="exec_sec_sel")
            else:
                id_sec_sel = st.number_input("ID Secretaria *", min_value=1, value=1)

            if not df_usuarios.empty:
                id_user_sel = st.selectbox("Usuário Responsável", [None] + df_usuarios['id_usuario'].tolist(), format_func=lambda x: "Nenhum" if x is None else df_usuarios[df_usuarios.id_usuario==x].iloc[0]['nm_usuario'], key="exec_user_sel")
            else:
                id_user_sel = None

        st.markdown("### 2️⃣ Valores e Datas")
        with st.form("form_execucao"):
            colA,colB,colC = st.columns(3)
            with colA:
                vl_previsto = st.number_input("Valor Previsto * (R$)", min_value=0.01, value=1000.0, step=500.0, format="%.2f")
                dt_prevista = st.date_input("Data Prevista *", value=date.today())
            with colB:
                vl_executado = st.number_input("Valor Executado (R$)", min_value=0.0, value=0.0, step=500.0, format="%.2f")
                dt_realizada = st.date_input("Data Realizada", value=None)
            with colC:
                vl_saldo_calc = vl_previsto - vl_executado
                st.metric("Saldo Calculado", f"R$ {vl_saldo_calc:,.2f}")
                vl_saldo_input = st.number_input("Valor Saldo (R$) - auto", value=vl_saldo_calc, format="%.2f")

            ds_obs = st.text_area("Observação", placeholder="Descreva detalhes da execução...", height=100)

            btn = st.form_submit_button("💾 Salvar Execução", type="primary", use_container_width=True)
            if btn:
                if not id_emenda_sel or not id_fase_sel or not id_sec_sel:
                    st.error("Preencha Emenda, Fase e Secretaria")
                else:
                    dt_prev_str = dt_prevista.strftime("%Y-%m-%d") if dt_prevista else None
                    dt_real_str = dt_realizada.strftime("%Y-%m-%d") if dt_realizada else None
                    nid, msg = insert_execucao_returning(id_rep_sec_sel, id_emenda_sel, id_fase_sel, id_sec_sel, id_repasse_sel, vl_previsto, dt_prev_str, vl_executado, dt_real_str, ds_obs, id_user_sel, vl_saldo_input)
                    if nid:
                        st.success(f"✅ Execução ID {nid} cadastrada! Previsto R$ {vl_previsto:,.2f} Executado R$ {vl_executado:,.2f}")
                        st.balloons(); st.rerun()
                    else:
                        st.error(f"Erro: {msg}")

    # ================= ABA 4 - EDITAR =================
    with tab4:
        df = run_query("SELECT * FROM bi_emenda_execucao ORDER BY id_execucao DESC LIMIT 100")
        if df.empty:
            st.info("Nenhuma execução para editar")
        else:
            id_edit = st.selectbox("Selecione execução para editar/baixa", df['id_execucao'].tolist(), format_func=lambda x: f"ID {x} | Emenda {df[df.id_execucao==x].iloc[0]['id_emenda']} Fase {df[df.id_execucao==x].iloc[0]['id_fase']} - Prev R$ {float(df[df.id_execucao==x].iloc[0]['vl_previsto'] or 0):,.2f} Exec R$ {float(df[df.id_execucao==x].iloc[0]['vl_executado'] or 0):,.2f}", key="exec_edit_sel")
            row = df[df.id_execucao==id_edit].iloc[0]

            with st.form("form_edit_exec"):
                st.write(f"Editando Execução ID **{id_edit}**")
                col1,col2 = st.columns(2)
                with col1:
                    vl_prev_edit = st.number_input("Valor Previsto (R$)", value=float(row['vl_previsto'] or 0), format="%.2f")
                    dt_prev_edit = st.date_input("Data Prevista", value=row['dt_prevista'] if row['dt_prevista'] else date.today())
                    vl_exec_edit = st.number_input("Valor Executado (R$)", value=float(row['vl_executado'] or 0), format="%.2f")
                    dt_real_edit = st.date_input("Data Realizada", value=row['dt_realizada'] if row['dt_realizada'] else None)
                with col2:
                    vl_saldo_edit = st.number_input("Saldo (R$)", value=float(row['vl_saldo'] or 0), format="%.2f")
                    ds_obs_edit = st.text_area("Observação", value=str(row['ds_observacao'] or ""), height=150)

                btn_up = st.form_submit_button("💾 Atualizar / Dar Baixa", type="primary", use_container_width=True)
                if btn_up:
                    dt_prev_str = dt_prev_edit.strftime("%Y-%m-%d") if dt_prev_edit else None
                    dt_real_str = dt_real_edit.strftime("%Y-%m-%d") if dt_real_edit else None
                    ok,msg = exec_sql("""
                        UPDATE bi_emenda_execucao SET vl_previsto=%s, dt_prevista=%s, vl_executado=%s, dt_realizada=%s, vl_saldo=%s, ds_observacao=%s
                        WHERE id_execucao=%s
                    """, (float(vl_prev_edit), dt_prev_str, float(vl_exec_edit), dt_real_str, float(vl_saldo_edit), ds_obs_edit.strip() or None, int(id_edit)))
                    if ok:
                        st.success(f"Execução {id_edit} atualizada!"); st.rerun()
                    else:
                        st.error(f"Erro: {msg}")