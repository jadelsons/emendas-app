import streamlit as st
from core.database import run_query, exec_sql

def render():
    st.markdown("<div style='background:white; border-radius:18px; padding:22px; border:1px solid #efede8; margin-bottom:14px;'><b>🏛️ Cadastro de Casa Legislativa</b><br><span style='font-size:12px; color:#9a9994;'>Tabela: bi_casa_legislativa | ID, Nome, Sigla | id_casa, nm_casa, sigla_casa</span></div>", unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["📋 Listar", "➕ Nova Casa", "✏️ Editar / Atualizar"])

    with tab1:
        df = run_query("SELECT id_casa, nm_casa, sigla_casa FROM bi_casa_legislativa ORDER BY nm_casa")
        if df.empty:
            st.info("Nenhuma casa legislativa cadastrada.")
        else:
            df_display = df.rename(columns={
                "id_casa": "ID",
                "nm_casa": "Nome",
                "sigla_casa": "Sigla"
            })
            df_display = df_display[["ID", "Nome", "Sigla"]]
            st.dataframe(df_display, use_container_width=True, hide_index=True)
            st.divider()
            st.write("**Excluir:**")
            c1,c2 = st.columns([3,1])
            with c1:
                id_del = st.selectbox("Selecione para excluir", df['id_casa'].tolist(), format_func=lambda x: f"{df[df.id_casa==x].iloc[0]['nm_casa']} - {df[df.id_casa==x].iloc[0]['sigla_casa']}", key="casa_del")
            with c2:
                st.write("")
                if st.button("🗑️ Excluir", key="casa_btn_del"):
                    ok,msg = exec_sql("DELETE FROM bi_casa_legislativa WHERE id_casa=%s", (id_del,))
                    if ok:
                        st.success("Excluída!"); st.rerun()
                    else:
                        st.error(msg)

    with tab2:
        with st.form("form_casa"):
            nome = st.text_input("Nome *", placeholder="Ex: Câmara Municipal de São Paulo", max_chars=100)
            sigla = st.text_input("Sigla *", placeholder="Ex: CMSP, ALESP, SENADO", max_chars=20)
            btn = st.form_submit_button("💾 Salvar Casa Legislativa", type="primary", use_container_width=True)
            if btn:
                if not sigla or not nome:
                    st.error("Preencha nome e sigla")
                else:
                    ok,msg = exec_sql("INSERT INTO bi_casa_legislativa (nm_casa, sigla_casa) VALUES (%s,%s)", (nome.strip(), sigla.upper().strip()))
                    if ok:
                        st.success(f"Casa {nome} - {sigla.upper()} cadastrada!"); st.rerun()
                    else:
                        st.error(f"Erro SQL: {msg}")

    with tab3:
        df = run_query("SELECT id_casa, nm_casa, sigla_casa FROM bi_casa_legislativa ORDER BY nm_casa")
        if df.empty:
            st.info("Nenhuma casa para editar.")
        else:
            id_edit = st.selectbox("Selecione a casa para editar", df['id_casa'].tolist(), format_func=lambda x: f"ID {x} | {df[df.id_casa==x].iloc[0]['nm_casa']} - {df[df.id_casa==x].iloc[0]['sigla_casa']}", key="casa_edit_sel")
            row = df[df.id_casa == id_edit].iloc[0]
            with st.form("form_edit_casa"):
                st.write(f"Editando ID **{row['id_casa']}**")
                nome_edit = st.text_input("Nome", value=str(row['nm_casa']), max_chars=100)
                sigla_edit = st.text_input("Sigla", value=str(row['sigla_casa']), max_chars=20)
                btn_edit = st.form_submit_button("💾 Atualizar Casa Legislativa", type="primary", use_container_width=True)
                if btn_edit:
                    if not sigla_edit or not nome_edit:
                        st.error("Preencha nome e sigla")
                    else:
                        ok,msg = exec_sql("UPDATE bi_casa_legislativa SET nm_casa=%s, sigla_casa=%s WHERE id_casa=%s", (nome_edit.strip(), sigla_edit.upper().strip(), int(id_edit)))
                        if ok:
                            st.success(f"Casa ID {id_edit} atualizada!"); st.rerun()
                        else:
                            st.error(f"Erro: {msg}")