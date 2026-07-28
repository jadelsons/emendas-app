import streamlit as st
from core.database import run_query, exec_sql

def clean(txt):
    return txt.replace("'","''") if txt else ""

def render():
    from core.permissivos import is_gestor
    if not is_gestor(st.session_state.get('id_usuario')):
        st.error("Apenas GESTOR.")
        return

    st.markdown('<div class="card-white"><b>Grupos</b> <span class="pill">sec_grupo</span><br><span style="font-size:12px; color:#9a9994;">GESTOR, ADMIN, OPERADOR, CONSULTA ou crie outros como FINANCEIRO, GABINETE.</span></div>', unsafe_allow_html=True)

    df = run_query(f"SELECT id_grupo, nm_grupo, ds_grupo FROM sec_grupo ORDER BY nm_grupo")
    st.dataframe(df, use_container_width=True, hide_index=True)

    tab1, tab2 = st.tabs(["Editar", "Novo Grupo"])

    with tab1:
        if not df.empty:
            sel = st.selectbox("Selecione", df['nm_grupo'].tolist())
            row = df[df['nm_grupo']==sel].iloc[0]
            gid = int(row['id_grupo'])
            nome = st.text_input("Nome do Grupo", value=row['nm_grupo'])
            desc = st.text_input("Descrição", value=row['ds_grupo'] or "")

            c1,c2 = st.columns(2)
            with c1:
                if st.button("Salvar", type="primary"):
                    n = clean(nome.upper().strip())
                    d = clean(desc)
                    exec_sql(f"UPDATE sec_grupo SET nm_grupo='{n}', ds_grupo='{d}' WHERE id_grupo={gid}")
                    st.success("Atualizado"); st.rerun()
            with c2:
                if st.button("Excluir"):
                    if nome in ["GESTOR","ADMIN","OPERADOR","CONSULTA"]:
                        st.error("Não pode excluir grupo padrão")
                    else:
                        exec_sql(f"DELETE FROM sec_usuario_grupo WHERE id_grupo={gid}")
                        exec_sql(f"DELETE FROM sec_grupo_aplicacao WHERE id_grupo={gid}")
                        exec_sql(f"DELETE FROM sec_grupo WHERE id_grupo={gid}")
                        st.warning("Excluído"); st.rerun()

    with tab2:
        with st.form("novo_grupo"):
            nm = st.text_input("Nome (ex: FINANCEIRO)")
            ds = st.text_input("Descrição")
            if st.form_submit_button("Criar", type="primary", use_container_width=True):
                n = clean(nm.upper().strip())
                d = clean(ds)
                if not n:
                    st.error("Nome obrigatório")
                else:
                    exec_sql(f"INSERT INTO sec_grupo (nm_grupo, ds_grupo) VALUES ('{n}', '{d}') ON CONFLICT (nm_grupo) DO NOTHING")
                    st.success(f"Grupo {n} criado"); st.rerun()