import streamlit as st
from core.database import run_query, exec_sql

def render():
    st.markdown("<div style='background:white; border-radius:18px; padding:22px; border:1px solid #efede8; margin-bottom:14px;'><b>🤝 Cadastro de Tipo de Envolvimento</b><br><span style='font-size:12px; color:#9a9994;'>Tabela: bi_tipo_envolvimento | ID, Nome | id_tipo_envolvimento, nm_tipo_envolvimento</span></div>", unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["📋 Listar", "➕ Novo Tipo", "✏️ Editar / Atualizar"])

    with tab1:
        df = run_query("SELECT id_tipo_envolvimento, nm_tipo_envolvimento FROM bi_tipo_envolvimento ORDER BY nm_tipo_envolvimento")
        if df.empty:
            st.info("Nenhum tipo de envolvimento cadastrado.")
        else:
            df_display = df.rename(columns={
                "id_tipo_envolvimento": "ID",
                "nm_tipo_envolvimento": "Tipo de Envolvimento"
            })
            df_display = df_display[["ID", "Tipo de Envolvimento"]]
            st.dataframe(df_display, use_container_width=True, hide_index=True)
            st.divider()
            st.write("**Excluir:**")
            c1,c2 = st.columns([3,1])
            with c1:
                id_del = st.selectbox("Selecione para excluir", df['id_tipo_envolvimento'].tolist(), format_func=lambda x: f"ID {x} | {df[df.id_tipo_envolvimento==x].iloc[0]['nm_tipo_envolvimento']}", key="tipo_env_del")
            with c2:
                st.write("")
                if st.button("🗑️ Excluir", key="tipo_env_btn_del"):
                    ok,msg = exec_sql("DELETE FROM bi_tipo_envolvimento WHERE id_tipo_envolvimento=%s", (id_del,))
                    if ok:
                        st.success("Excluído!"); st.rerun()
                    else:
                        st.error(msg)

    with tab2:
        with st.form("form_tipo_envolvimento"):
            nome = st.text_input("Tipo de Envolvimento *", placeholder="Ex: Autor, Co-autor, Apoiador, Beneficiário", max_chars=50)
            btn = st.form_submit_button("💾 Salvar Tipo", type="primary", use_container_width=True)
            if btn:
                if not nome:
                    st.error("Preencha o nome")
                else:
                    ok,msg = exec_sql("INSERT INTO bi_tipo_envolvimento (nm_tipo_envolvimento) VALUES (%s)", (nome.strip(),))
                    if ok:
                        st.success(f"Tipo '{nome.strip()}' cadastrado!"); st.rerun()
                    else:
                        st.error(f"Erro SQL: {msg}")

    with tab3:
        df = run_query("SELECT id_tipo_envolvimento, nm_tipo_envolvimento FROM bi_tipo_envolvimento ORDER BY nm_tipo_envolvimento")
        if df.empty:
            st.info("Nenhum tipo para editar.")
        else:
            id_edit = st.selectbox("Selecione o tipo para editar", df['id_tipo_envolvimento'].tolist(), format_func=lambda x: f"ID {x} | {df[df.id_tipo_envolvimento==x].iloc[0]['nm_tipo_envolvimento']}", key="tipo_env_edit_sel")
            row = df[df.id_tipo_envolvimento == id_edit].iloc[0]
            with st.form("form_edit_tipo_env"):
                st.write(f"Editando ID **{row['id_tipo_envolvimento']}**")
                nome_edit = st.text_input("Tipo de Envolvimento", value=str(row['nm_tipo_envolvimento']), max_chars=50)
                btn_edit = st.form_submit_button("💾 Atualizar Tipo", type="primary", use_container_width=True)
                if btn_edit:
                    if not nome_edit:
                        st.error("Preencha o nome")
                    else:
                        ok,msg = exec_sql("UPDATE bi_tipo_envolvimento SET nm_tipo_envolvimento=%s WHERE id_tipo_envolvimento=%s", (nome_edit.strip(), int(id_edit)))
                        if ok:
                            st.success(f"Tipo ID {id_edit} atualizado!"); st.rerun()
                        else:
                            st.error(f"Erro: {msg}")