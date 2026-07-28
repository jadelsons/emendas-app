import streamlit as st
from core.database import run_query, exec_sql

def clean(txt):
    return txt.replace("'","''") if txt else ""

def render():
    from core.permissivos import is_gestor
    if not is_gestor(st.session_state.get('id_usuario')):
        st.error("Apenas GESTOR.")
        return

    st.markdown('<div class="card-white"><b>Aplicações</b> <span class="pill">sec_aplicacao</span><br><span style="font-size:12px; color:#9a9994;">Toda tela do sistema tem que estar aqui pra aparecer no menu e nas permissões.</span></div>', unsafe_allow_html=True)

    df = run_query(f"SELECT id_aplicacao, nm_aplicacao, id_modulo, grupo_menu, icon, tabela_ref, ordem, ativo FROM sec_aplicacao ORDER BY grupo_menu, ordem")
    st.dataframe(df, use_container_width=True, hide_index=True)

    tab1, tab2 = st.tabs(["Editar", "Nova Aplicação"])

    with tab1:
        if not df.empty:
            sel = st.selectbox("Selecione", df['nm_aplicacao'].tolist())
            row = df[df['nm_aplicacao']==sel].iloc[0]
            id_app = int(row['id_aplicacao'])

            c1,c2 = st.columns(2)
            with c1:
                nm = st.text_input("Nome Exibido", value=row['nm_aplicacao'])
                modulo = st.text_input("id_modulo (arquivo em app_pages)", value=row['id_modulo'])
                grupo = st.text_input("grupo_menu", value=row['grupo_menu'])
                icon = st.text_input("icon", value=row['icon'] or "📄")
            with c2:
                tabela = st.text_input("tabela_ref", value=row['tabela_ref'] or "")
                ordem = st.number_input("ordem", value=int(row['ordem'] or 0), step=10)
                ativo = st.checkbox("ativo", value=bool(row['ativo']))

            if st.button("Salvar", type="primary"):
                nm_c = clean(nm)
                mod_c = clean(modulo)
                gru_c = clean(grupo)
                ico_c = clean(icon)
                tab_c = clean(tabela)
                atv_s = str(ativo).lower()
                exec_sql(f"UPDATE sec_aplicacao SET nm_aplicacao='{nm_c}', id_modulo='{mod_c}', grupo_menu='{gru_c}', icon='{ico_c}', tabela_ref='{tab_c}', ordem={int(ordem)}, ativo={atv_s} WHERE id_aplicacao={id_app}")
                st.success("Atualizado!"); st.rerun()

            if st.button("Excluir"):
                exec_sql(f"DELETE FROM sec_grupo_aplicacao WHERE id_aplicacao={id_app}")
                exec_sql(f"DELETE FROM sec_aplicacao WHERE id_aplicacao={id_app}")
                st.warning("Excluído"); st.rerun()

    with tab2:
        with st.form("nova_app"):
            nm = st.text_input("Nome (ex: Relatórios)")
            modulo = st.text_input("id_modulo (ex: relatorios)")
            grupo = st.selectbox("grupo_menu", ["01 • VISÃO GERAL","02 • CADASTROS BÁSICOS","03 • REMETENTES","04 • EMENDAS E REPASSES (CORE)","05 • ADMINISTRAÇÃO","06 • RELATÓRIOS"])
            icon = st.text_input("icon", value="📄")
            tabela = st.text_input("tabela_ref (opcional)")
            ordem = st.number_input("ordem", value=300, step=10)
            if st.form_submit_button("Criar", type="primary", use_container_width=True):
                if not nm or not modulo:
                    st.error("Nome e id_modulo obrigatórios")
                else:
                    nm_c = clean(nm)
                    mod_c = clean(modulo)
                    gru_c = clean(grupo)
                    ico_c = clean(icon)
                    tab_c = clean(tabela)
                    # Cria app
                    exec_sql(f"INSERT INTO sec_aplicacao (nm_aplicacao, id_modulo, grupo_menu, icon, tabela_ref, ordem) VALUES ('{nm_c}', '{mod_c}', '{gru_c}', '{ico_c}', '{tab_c}', {int(ordem)}) ON CONFLICT DO NOTHING")
                    # Já dá permissão total pro GESTOR
                    df_new = run_query(f"SELECT id_aplicacao FROM sec_aplicacao WHERE id_modulo='{mod_c}'")
                    if not df_new.empty:
                        new_id = int(df_new.iloc[0]['id_aplicacao'])
                        df_g = run_query(f"SELECT id_grupo FROM sec_grupo WHERE nm_grupo='GESTOR'")
                        if not df_g.empty:
                            gid = int(df_g.iloc[0]['id_grupo'])
                            exec_sql(f"INSERT INTO sec_grupo_aplicacao (id_grupo, id_aplicacao, pode_visualizar, pode_incluir, pode_editar, pode_excluir) VALUES ({gid}, {new_id}, true, true, true, true) ON CONFLICT DO NOTHING")
                    st.success(f"Aplicação {nm} criada! Já liberada para GESTOR."); st.rerun()