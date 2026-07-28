
import streamlit as st
from core.database import run_query, exec_sql

def render():
    st.markdown("<div style='background:white; border-radius:18px; padding:22px; border:1px solid #efede8; margin-bottom:14px;'><b>🏦 Cadastro de Bancos</b><br><span style='font-size:12px; color:#9a9994;'>Tabela: bi_banco | ID, Nro do Banco (varchar 3), Nome do Banco</span></div>", unsafe_allow_html=True)
    
    tab1, tab2, tab3 = st.tabs(["📋 Listar", "➕ Novo Banco", "✏️ Editar / Atualizar"])

    with tab1:
        df = run_query("SELECT id_banco, nr_banco, nm_banco FROM bi_banco ORDER BY nm_banco")
        if df.empty:
            st.info("Nenhum banco cadastrado.")
        else:
            df['nr_banco'] = df['nr_banco'].astype(str).apply(lambda x: x.zfill(3) if x.isdigit() else x)
            df_display = df.rename(columns={
                "id_banco": "ID",
                "nr_banco": "Nro do Banco",
                "nm_banco": "Nome do Banco"
            })
            st.dataframe(df_display, use_container_width=True, hide_index=True)
            st.divider()
            st.write("**Excluir banco:**")
            c1,c2 = st.columns([3,1])
            with c1:
                id_del = st.selectbox("Selecione para excluir", df['id_banco'].tolist(), format_func=lambda x: f"{df[df.id_banco==x].iloc[0]['nr_banco']} - {df[df.id_banco==x].iloc[0]['nm_banco']}" if not df[df.id_banco==x].empty else str(x), key="bco_del")
            with c2:
                st.write("")
                if st.button("🗑️ Excluir", key="bco_del_btn"):
                    ok,msg = exec_sql("DELETE FROM bi_banco WHERE id_banco=%s", (id_del,))
                    if ok:
                        st.success("Excluído!"); st.rerun()
                    else:
                        st.error(msg)

    with tab2:
        with st.form("form_banco"):
            nr = st.text_input("Número do Banco * (3 dígitos, ex: 001)", placeholder="001", max_chars=3)
            nome = st.text_input("Nome do Banco *", placeholder="Ex: Banco do Brasil", max_chars=50)
            btn = st.form_submit_button("💾 Salvar Banco", type="primary", use_container_width=True)
            if btn:
                if not nome or not nr:
                    st.error("Informe número e nome do banco")
                elif not nr.strip().isdigit():
                    st.error("Número do banco deve conter apenas dígitos")
                else:
                    nr_fmt = nr.strip().zfill(3)
                    ok,msg = exec_sql("INSERT INTO bi_banco (nr_banco, nm_banco) VALUES (%s,%s)", (nr_fmt, nome.strip()))
                    if ok:
                        st.success(f"Banco {nr_fmt} - {nome} cadastrado!"); st.rerun()
                    else:
                        st.error(f"Erro SQL: {msg}")

    with tab3:
        df = run_query("SELECT id_banco, nr_banco, nm_banco FROM bi_banco ORDER BY nm_banco")
        if df.empty:
            st.info("Nenhum banco para editar.")
        else:
            id_edit = st.selectbox("Selecione o banco para editar", df['id_banco'].tolist(), format_func=lambda x: f"ID {x} | {df[df.id_banco==x].iloc[0]['nr_banco']} - {df[df.id_banco==x].iloc[0]['nm_banco']}", key="bco_edit_sel")
            row = df[df.id_banco == id_edit].iloc[0]
            with st.form("form_edit_banco"):
                st.write(f"Editando ID **{row['id_banco']}**")
                nr_atual = str(row['nr_banco']).strip().zfill(3) if str(row['nr_banco']).strip().isdigit() else str(row['nr_banco'])
                nr_edit = st.text_input("Nro do Banco (3 dígitos)", value=nr_atual, max_chars=3)
                nome_edit = st.text_input("Nome do Banco", value=str(row['nm_banco']), max_chars=50)
                btn_edit = st.form_submit_button("💾 Atualizar Banco", type="primary", use_container_width=True)
                if btn_edit:
                    if not nome_edit or not nr_edit:
                        st.error("Informe número e nome")
                    elif not nr_edit.strip().isdigit():
                        st.error("Número deve conter apenas dígitos")
                    else:
                        nr_fmt = nr_edit.strip().zfill(3)
                        ok,msg = exec_sql("UPDATE bi_banco SET nr_banco=%s, nm_banco=%s WHERE id_banco=%s", (nr_fmt, nome_edit.strip(), int(id_edit)))
                        if ok:
                            st.success(f"Banco ID {id_edit} atualizado para {nr_fmt}!"); st.rerun()
                        else:
                            st.error(f"Erro: {msg}")