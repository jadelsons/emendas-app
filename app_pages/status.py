import streamlit as st
from core.database import run_query, exec_sql

def render():
    st.markdown("<div style='background:white; border-radius:18px; padding:22px; border:1px solid #efede8; margin-bottom:14px;'><b>📊 Cadastro de Status da Emenda</b><br><span style='font-size:12px; color:#9a9994;'>Tabela: bi_status_emenda | ID, Nome, Cor, Ordem | id_status, nm_status, ds_cor, nr_ordem</span></div>", unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["📋 Listar", "➕ Novo Status", "✏️ Editar / Atualizar"])

    with tab1:
        df = run_query("SELECT id_status, nm_status, ds_cor, nr_ordem FROM bi_status_emenda ORDER BY nr_ordem, nm_status")
        if df.empty:
            st.info("Nenhum status cadastrado.")
        else:
            df_display = df.rename(columns={
                "id_status": "ID",
                "nm_status": "Nome",
                "ds_cor": "Cor",
                "nr_ordem": "Ordem"
            })
            df_display = df_display[["ID", "Nome", "Cor", "Ordem"]]
            st.dataframe(df_display, use_container_width=True, hide_index=True)
            
            # preview cores
            st.write("**Preview das cores:**")
            cols = st.columns(min(len(df), 6))
            for i, row in df.iterrows():
                with cols[i % 6]:
                    cor = row['ds_cor'] if row['ds_cor'] else "#CCCCCC"
                    st.markdown(f"<div style='background:{cor}; width:100%; height:40px; border-radius:8px; border:1px solid #ddd;'></div><div style='font-size:11px; text-align:center; margin-top:4px;'>{row['nm_status']}<br><b>{cor}</b> | Ordem {row['nr_ordem']}</div>", unsafe_allow_html=True)
            
            st.divider()
            st.write("**Excluir:**")
            c1,c2 = st.columns([3,1])
            with c1:
                id_del = st.selectbox("Selecione para excluir", df['id_status'].tolist(), format_func=lambda x: f"{df[df.id_status==x].iloc[0]['nr_ordem']} - {df[df.id_status==x].iloc[0]['nm_status']}", key="status_del")
            with c2:
                st.write("")
                if st.button("🗑️ Excluir", key="status_btn_del"):
                    ok,msg = exec_sql("DELETE FROM bi_status_emenda WHERE id_status=%s", (id_del,))
                    if ok:
                        st.success("Excluído!"); st.rerun()
                    else:
                        st.error(msg)

    with tab2:
        with st.form("form_status"):
            nome = st.text_input("Nome do Status *", placeholder="Ex: Em Análise, Aprovado, Pago", max_chars=50)
            c1,c2 = st.columns(2)
            with c1:
                ordem = st.number_input("Ordem *", min_value=1, max_value=999, value=1, step=1)
            with c2:
                cor = st.color_picker("Cor *", value="#2ecc71", help="Cor do status")
            btn = st.form_submit_button("💾 Salvar Status", type="primary", use_container_width=True)
            if btn:
                if not nome:
                    st.error("Informe o nome")
                else:
                    ok,msg = exec_sql("INSERT INTO bi_status_emenda (nm_status, ds_cor, nr_ordem) VALUES (%s,%s,%s)", (nome.strip(), cor, int(ordem)))
                    if ok:
                        st.success(f"Status {nome} cadastrado!"); st.rerun()
                    else:
                        st.error(f"Erro SQL: {msg}")

    with tab3:
        df = run_query("SELECT id_status, nm_status, ds_cor, nr_ordem FROM bi_status_emenda ORDER BY nr_ordem")
        if df.empty:
            st.info("Nenhum status para editar.")
        else:
            id_edit = st.selectbox("Selecione o status para editar", df['id_status'].tolist(), format_func=lambda x: f"ID {x} | {df[df.id_status==x].iloc[0]['nr_ordem']} - {df[df.id_status==x].iloc[0]['nm_status']}", key="status_edit_sel")
            row = df[df.id_status == id_edit].iloc[0]

            with st.form("form_edit_status"):
                st.write(f"Editando ID **{row['id_status']}**")
                nome_edit = st.text_input("Nome", value=str(row['nm_status']), max_chars=50)
                c1,c2 = st.columns(2)
                with c1:
                    ordem_edit = st.number_input("Ordem", min_value=1, max_value=999, value=int(row['nr_ordem']) if str(row['nr_ordem']).isdigit() else 1, step=1)
                with c2:
                    cor_atual = str(row['ds_cor']).strip() if row['ds_cor'] else "#2ecc71"
                    if not cor_atual.startswith("#"):
                        cor_atual = "#2ecc71"
                    cor_edit = st.color_picker("Cor", value=cor_atual)
                btn_edit = st.form_submit_button("💾 Atualizar Status", type="primary", use_container_width=True)
                if btn_edit:
                    if not nome_edit:
                        st.error("Informe o nome")
                    else:
                        ok,msg = exec_sql("UPDATE bi_status_emenda SET nm_status=%s, ds_cor=%s, nr_ordem=%s WHERE id_status=%s", (nome_edit.strip(), cor_edit, int(ordem_edit), int(id_edit)))
                        if ok:
                            st.success(f"Status ID {id_edit} atualizado!"); st.rerun()
                        else:
                            st.error(f"Erro: {msg}")