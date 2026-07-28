import streamlit as st
from core.database import run_query, exec_sql

def render():
    st.markdown("<div style='background:white; border-radius:18px; padding:22px; border:1px solid #efede8; margin-bottom:14px;'><b>🏳️ Cadastro de Partidos</b><br><span style='font-size:12px; color:#9a9994;'>Tabela: bi_partido | ID, Nome, Sigla</span></div>", unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["📋 Listar", "➕ Novo Partido", "✏️ Editar / Atualizar"])

    with tab1:
        df = run_query("SELECT id_partido, nm_partido, sigla_partido FROM bi_partido ORDER BY nm_partido")
        if df.empty:
            st.info("Nenhum partido cadastrado.")
        else:
            df_display = df.rename(columns={
                "id_partido": "ID",
                "nm_partido": "Nome",
                "sigla_partido": "Sigla"
            })
            df_display = df_display[["ID", "Nome", "Sigla"]]
            st.dataframe(df_display, use_container_width=True, hide_index=True)
            st.divider()
            st.write("**Excluir:**")
            c1,c2 = st.columns([3,1])
            with c1:
                id_del = st.selectbox("Selecione para excluir", df['id_partido'].tolist(), format_func=lambda x: f"{df[df.id_partido==x].iloc[0]['nm_partido']} - {df[df.id_partido==x].iloc[0]['sigla_partido']}", key="part_del")
            with c2:
                st.write("")
                if st.button("🗑️ Excluir", key="part_btn_del"):
                    ok,msg = exec_sql("DELETE FROM bi_partido WHERE id_partido=%s", (id_del,))
                    if ok:
                        st.success("Excluído!"); st.rerun()
                    else:
                        st.error(msg)

    with tab2:
        with st.form("form_partido"):
            nome = st.text_input("Nome *", placeholder="Ex: Partido dos Trabalhadores", max_chars=50)
            sigla = st.text_input("Sigla *", placeholder="Ex: PT, PL, MDB", max_chars=10)
            btn = st.form_submit_button("💾 Salvar Partido", type="primary", use_container_width=True)
            if btn:
                if not sigla or not nome:
                    st.error("Preencha nome e sigla")
                else:
                    ok,msg = exec_sql("INSERT INTO bi_partido (nm_partido, sigla_partido) VALUES (%s,%s)", (nome.strip(), sigla.upper().strip()))
                    if ok:
                        st.success(f"Partido {nome} - {sigla.upper()} cadastrado!"); st.rerun()
                    else:
                        st.error(f"Erro SQL: {msg}")

    with tab3:
        df = run_query("SELECT id_partido, nm_partido, sigla_partido FROM bi_partido ORDER BY nm_partido")
        if df.empty:
            st.info("Nenhum partido para editar.")
        else:
            id_edit = st.selectbox("Selecione o partido para editar", df['id_partido'].tolist(), format_func=lambda x: f"ID {x} | {df[df.id_partido==x].iloc[0]['nm_partido']} - {df[df.id_partido==x].iloc[0]['sigla_partido']}", key="part_edit_sel")
            row = df[df.id_partido == id_edit].iloc[0]
            with st.form("form_edit_part"):
                st.write(f"Editando ID **{row['id_partido']}**")
                nome_edit = st.text_input("Nome", value=str(row['nm_partido']), max_chars=50)
                sigla_edit = st.text_input("Sigla", value=str(row['sigla_partido']), max_chars=10)
                btn_edit = st.form_submit_button("💾 Atualizar Partido", type="primary", use_container_width=True)
                if btn_edit:
                    if not sigla_edit or not nome_edit:
                        st.error("Preencha nome e sigla")
                    else:
                        ok,msg = exec_sql("UPDATE bi_partido SET nm_partido=%s, sigla_partido=%s WHERE id_partido=%s", (nome_edit.strip(), sigla_edit.upper().strip(), int(id_edit)))
                        if ok:
                            st.success(f"Partido ID {id_edit} atualizado!"); st.rerun()
                        else:
                            st.error(f"Erro: {msg}")