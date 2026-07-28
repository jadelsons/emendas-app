
import streamlit as st
from core.database import run_query, exec_sql

def render():
    st.markdown("<div style='background:white; border-radius:18px; padding:22px; border:1px solid #efede8; margin-bottom:14px;'><b>🏛️ Cadastro de Secretarias</b><br><span style='font-size:12px; color:#9a9994;'>Tabela: bi_secretaria | ID, Sigla, Secretaria</span></div>", unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["📋 Listar", "➕ Nova Secretaria", "✏️ Editar / Atualizar"])

    with tab1:
        df = run_query("SELECT id_secretaria, sigla_secretaria, nm_secretaria FROM bi_secretaria ORDER BY nm_secretaria")
        if df.empty:
            st.info("Nenhuma secretaria cadastrada.")
        else:
            df_display = df.rename(columns={
                "id_secretaria": "ID",
                "sigla_secretaria": "Sigla",
                "nm_secretaria": "Secretaria"
            })
            df_display = df_display[["ID", "Sigla", "Secretaria"]]
            st.dataframe(df_display, use_container_width=True, hide_index=True)
            st.divider()
            st.write("**Excluir:**")
            c1,c2 = st.columns([3,1])
            with c1:
                id_del = st.selectbox("Selecione para excluir", df['id_secretaria'].tolist(), format_func=lambda x: f"{df[df.id_secretaria==x].iloc[0]['sigla_secretaria']} - {df[df.id_secretaria==x].iloc[0]['nm_secretaria']}", key="sec_del")
            with c2:
                st.write("")
                if st.button("🗑️ Excluir", key="sec_btn_del"):
                    ok,msg = exec_sql("DELETE FROM bi_secretaria WHERE id_secretaria=%s", (id_del,))
                    if ok:
                        st.success("Excluída!"); st.rerun()
                    else:
                        st.error(msg)

    with tab2:
        with st.form("form_secretaria"):
            sigla = st.text_input("Sigla *", placeholder="Ex: SMS", max_chars=50)
            nome = st.text_input("Secretaria *", placeholder="Ex: Secretaria Municipal de Saúde", max_chars=100)
            btn = st.form_submit_button("💾 Salvar Secretaria", type="primary", use_container_width=True)
            if btn:
                if not sigla or not nome:
                    st.error("Preencha sigla e nome")
                else:
                    ok,msg = exec_sql("INSERT INTO bi_secretaria (sigla_secretaria, nm_secretaria) VALUES (%s,%s)", (sigla.upper().strip(), nome.strip()))
                    if ok:
                        st.success(f"Secretaria {sigla.upper()} cadastrada!"); st.rerun()
                    else:
                        st.error(f"Erro SQL: {msg}")

    with tab3:
        df = run_query("SELECT id_secretaria, sigla_secretaria, nm_secretaria FROM bi_secretaria ORDER BY nm_secretaria")
        if df.empty:
            st.info("Nenhuma secretaria para editar.")
        else:
            id_edit = st.selectbox("Selecione a secretaria para editar", df['id_secretaria'].tolist(), format_func=lambda x: f"ID {x} | {df[df.id_secretaria==x].iloc[0]['sigla_secretaria']} - {df[df.id_secretaria==x].iloc[0]['nm_secretaria']}", key="sec_edit_sel")
            row = df[df.id_secretaria == id_edit].iloc[0]
            with st.form("form_edit_sec"):
                st.write(f"Editando ID **{row['id_secretaria']}**")
                sigla_edit = st.text_input("Sigla", value=str(row['sigla_secretaria']), max_chars=50)
                nome_edit = st.text_input("Secretaria", value=str(row['nm_secretaria']), max_chars=100)
                btn_edit = st.form_submit_button("💾 Atualizar Secretaria", type="primary", use_container_width=True)
                if btn_edit:
                    if not sigla_edit or not nome_edit:
                        st.error("Preencha sigla e nome")
                    else:
                        ok,msg = exec_sql("UPDATE bi_secretaria SET sigla_secretaria=%s, nm_secretaria=%s WHERE id_secretaria=%s", (sigla_edit.upper().strip(), nome_edit.strip(), int(id_edit)))
                        if ok:
                            st.success(f"Secretaria ID {id_edit} atualizada!"); st.rerun()
                        else:
                            st.error(f"Erro: {msg}")