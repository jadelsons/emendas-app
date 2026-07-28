import streamlit as st
from core.database import run_query, exec_sql

def render():
    st.markdown("<div style='background:white; border-radius:18px; padding:22px; border:1px solid #efede8; margin-bottom:14px;'><b>🔄 Cadastro de Fases de Execução</b><br><span style='font-size:12px; color:#9a9994;'>Tabela: bi_execucao_fase | ID, Nome, Ordem, Cor | id_fase, nm_fase, nr_ordem, cor</span></div>", unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["📋 Listar", "➕ Nova Fase", "✏️ Editar / Atualizar"])

    with tab1:
        df = run_query("SELECT id_fase, nm_fase, nr_ordem, cor FROM bi_execucao_fase ORDER BY nr_ordem, nm_fase")
        if df.empty:
            st.info("Nenhuma fase cadastrada.")
        else:
            df_display = df.rename(columns={
                "id_fase": "ID",
                "nm_fase": "Nome",
                "nr_ordem": "Ordem",
                "cor": "Cor"
            })
            df_display = df_display[["ID", "Nome", "Ordem", "Cor"]]
            st.dataframe(df_display, use_container_width=True, hide_index=True)
            
            # preview cores
            st.write("**Preview das cores:**")
            cols = st.columns(min(len(df), 6))
            for i, row in df.iterrows():
                with cols[i % 6]:
                    cor = row['cor'] if row['cor'] else "#CCCCCC"
                    st.markdown(f"<div style='background:{cor}; width:100%; height:40px; border-radius:8px; border:1px solid #ddd;'></div><div style='font-size:11px; text-align:center; margin-top:4px;'>{row['nm_fase']}<br><b>{cor}</b></div>", unsafe_allow_html=True)
            
            st.divider()
            st.write("**Excluir:**")
            c1,c2 = st.columns([3,1])
            with c1:
                id_del = st.selectbox("Selecione para excluir", df['id_fase'].tolist(), format_func=lambda x: f"{df[df.id_fase==x].iloc[0]['nr_ordem']} - {df[df.id_fase==x].iloc[0]['nm_fase']}", key="fase_del")
            with c2:
                st.write("")
                if st.button("🗑️ Excluir", key="fase_btn_del"):
                    ok,msg = exec_sql("DELETE FROM bi_execucao_fase WHERE id_fase=%s", (id_del,))
                    if ok:
                        st.success("Excluída!"); st.rerun()
                    else:
                        st.error(msg)

    with tab2:
        with st.form("form_fase"):
            nome = st.text_input("Nome da Fase *", placeholder="Ex: Empenho, Liquidação, Pagamento", max_chars=50)
            c1,c2 = st.columns(2)
            with c1:
                ordem = st.number_input("Ordem *", min_value=1, max_value=999, value=1, step=1, help="Ordem de execução da fase")
            with c2:
                cor = st.color_picker("Cor *", value="#3498db", help="Cor em hexadecimal ex: #3498db")
            btn = st.form_submit_button("💾 Salvar Fase", type="primary", use_container_width=True)
            if btn:
                if not nome:
                    st.error("Informe o nome da fase")
                else:
                    ok,msg = exec_sql("INSERT INTO bi_execucao_fase (nm_fase, nr_ordem, cor) VALUES (%s,%s,%s)", (nome.strip(), int(ordem), cor))
                    if ok:
                        st.success(f"Fase {nome} cadastrada!"); st.rerun()
                    else:
                        st.error(f"Erro SQL: {msg}")

    with tab3:
        df = run_query("SELECT id_fase, nm_fase, nr_ordem, cor FROM bi_execucao_fase ORDER BY nr_ordem")
        if df.empty:
            st.info("Nenhuma fase para editar.")
        else:
            id_edit = st.selectbox("Selecione a fase para editar", df['id_fase'].tolist(), format_func=lambda x: f"ID {x} | {df[df.id_fase==x].iloc[0]['nr_ordem']} - {df[df.id_fase==x].iloc[0]['nm_fase']}", key="fase_edit_sel")
            row = df[df.id_fase == id_edit].iloc[0]

            with st.form("form_edit_fase"):
                st.write(f"Editando ID **{row['id_fase']}**")
                nome_edit = st.text_input("Nome da Fase", value=str(row['nm_fase']), max_chars=50)
                c1,c2 = st.columns(2)
                with c1:
                    ordem_edit = st.number_input("Ordem", min_value=1, max_value=999, value=int(row['nr_ordem']) if str(row['nr_ordem']).isdigit() else 1, step=1)
                with c2:
                    cor_atual = str(row['cor']).strip() if row['cor'] else "#3498db"
                    if not cor_atual.startswith("#"):
                        cor_atual = "#3498db"
                    cor_edit = st.color_picker("Cor", value=cor_atual)
                btn_edit = st.form_submit_button("💾 Atualizar Fase", type="primary", use_container_width=True)
                if btn_edit:
                    if not nome_edit:
                        st.error("Informe o nome")
                    else:
                        ok,msg = exec_sql("UPDATE bi_execucao_fase SET nm_fase=%s, nr_ordem=%s, cor=%s WHERE id_fase=%s", (nome_edit.strip(), int(ordem_edit), cor_edit, int(id_edit)))
                        if ok:
                            st.success(f"Fase ID {id_edit} atualizada!"); st.rerun()
                        else:
                            st.error(f"Erro: {msg}")