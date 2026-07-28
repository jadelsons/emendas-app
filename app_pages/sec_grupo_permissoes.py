import streamlit as st
from core.database import run_query, exec_sql

def clean(txt):
    return txt.replace("'","''") if txt else ""

def render():
    from core.permissivos import is_gestor
    id_logado = st.session_state.get('id_usuario')
    if not is_gestor(id_logado):
        st.error("Apenas GESTOR.")
        return

    st.markdown('<div class="card-white"><b>Permissões por Grupo</b> <span class="pill">sec_grupo_aplicacao</span> <span class="pill">sec_aplicacao</span><br><span style="font-size:12px; color:#9a9994;">Marque quem pode Ver / Incluir / Editar / Excluir em cada módulo. Isso alimenta a vw_usuario_permissoes.</span></div>', unsafe_allow_html=True)

    df_grupos = run_query(f"SELECT id_grupo, nm_grupo FROM sec_grupo ORDER BY nm_grupo")
    df_apps = run_query(f"SELECT id_aplicacao, nm_aplicacao, id_modulo, grupo_menu, ordem FROM sec_aplicacao ORDER BY grupo_menu, ordem")

    if df_grupos.empty or df_apps.empty:
        st.warning("Popule sec_grupo e sec_aplicacao primeiro.")
        return

    grupo_sel = st.selectbox("Selecione o Grupo", df_grupos['nm_grupo'].tolist(), index=0)
    df_g = df_grupos[df_grupos['nm_grupo']==grupo_sel]
    id_grupo = int(df_g.iloc[0]['id_grupo'])

    st.markdown(f"### Editando: <span style='color:#06B6D4'>{grupo_sel}</span>", unsafe_allow_html=True)

    # Busca permissões atuais
    df_perm = run_query(f"""
        SELECT a.id_aplicacao, a.nm_aplicacao, a.grupo_menu,
               COALESCE(ga.pode_visualizar,false) as pode_visualizar,
               COALESCE(ga.pode_incluir,false) as pode_incluir,
               COALESCE(ga.pode_editar,false) as pode_editar,
               COALESCE(ga.pode_excluir,false) as pode_excluir
        FROM sec_aplicacao a
        LEFT JOIN sec_grupo_aplicacao ga ON ga.id_aplicacao = a.id_aplicacao AND ga.id_grupo={id_grupo}
        ORDER BY a.grupo_menu, a.ordem
    """)

    # Agrupa por menu
    grupos_menu = df_perm['grupo_menu'].unique().tolist()

    with st.form(f"form_perm_{id_grupo}"):
        for gm in grupos_menu:
            st.markdown(f"<div style='background:#f8f7f4; padding:8px 12px; border-radius:8px; font-weight:800; font-size:11px; margin-top:12px; letter-spacing:0.5px;'> {gm}</div>", unsafe_allow_html=True)
            df_gm = df_perm[df_perm['grupo_menu']==gm]

            for _, r in df_gm.iterrows():
                c1,c2,c3,c4,c5 = st.columns([3,1,1,1,1])
                with c1:
                    st.write(f"{r['nm_aplicacao']}")
                with c2:
                    vis = st.checkbox("Ver", value=bool(r['pode_visualizar']), key=f"ver_{id_grupo}_{r['id_aplicacao']}")
                with c3:
                    inc = st.checkbox("Incluir", value=bool(r['pode_incluir']), key=f"inc_{id_grupo}_{r['id_aplicacao']}")
                with c4:
                    edi = st.checkbox("Editar", value=bool(r['pode_editar']), key=f"edi_{id_grupo}_{r['id_aplicacao']}")
                with c5:
                    exc = st.checkbox("Excluir", value=bool(r['pode_excluir']), key=f"exc_{id_grupo}_{r['id_aplicacao']}")

                # Guarda no session_state para salvar depois
                st.session_state[f"perm_{id_grupo}_{r['id_aplicacao']}"] = (vis, inc, edi, exc)

        if st.form_submit_button(f"💾 Salvar Permissões de {grupo_sel}", type="primary", use_container_width=True):
            for _, r in df_perm.iterrows():
                key = f"perm_{id_grupo}_{r['id_aplicacao']}"
                if key in st.session_state:
                    vis, inc, edi, exc = st.session_state[key]
                    vis_s = str(vis).lower()
                    inc_s = str(inc).lower()
                    edi_s = str(edi).lower()
                    exc_s = str(exc).lower()
                    id_app = int(r['id_aplicacao'])
                    # Upsert
                    exec_sql(f"""
                        INSERT INTO sec_grupo_aplicacao (id_grupo, id_aplicacao, pode_visualizar, pode_incluir, pode_editar, pode_excluir)
                        VALUES ({id_grupo}, {id_app}, {vis_s}, {inc_s}, {edi_s}, {exc_s})
                        ON CONFLICT (id_grupo, id_aplicacao) DO UPDATE SET
                        pode_visualizar={vis_s}, pode_incluir={inc_s}, pode_editar={edi_s}, pode_excluir={exc_s}
                    """)
            st.success(f"Permissões do grupo {grupo_sel} salvas!"); st.rerun()

    st.divider()
    st.markdown("#### Atalhos rápidos")
    c1,c2,c3 = st.columns(3)
    with c1:
        if st.button(f"Dar TUDO para {grupo_sel}"):
            exec_sql(f"""
                INSERT INTO sec_grupo_aplicacao (id_grupo, id_aplicacao, pode_visualizar, pode_incluir, pode_editar, pode_excluir)
                SELECT {id_grupo}, id_aplicacao, true, true FROM sec_aplicacao
                ON CONFLICT (id_grupo, id_aplicacao) DO UPDATE SET pode_visualizar=true, pode_incluir=true, pode_editar=true, pode_excluir=true
            """)
            st.success("Tudo liberado"); st.rerun()
    with c2:
        if st.button(f"Só Visualização para {grupo_sel}"):
            exec_sql(f"""
                INSERT INTO sec_grupo_aplicacao (id_grupo, id_aplicacao, pode_visualizar, pode_incluir, pode_editar, pode_excluir)
                SELECT {id_grupo}, id_aplicacao, true, false, false, false FROM sec_aplicacao
                ON CONFLICT (id_grupo, id_aplicacao) DO UPDATE SET pode_visualizar=true, pode_incluir=false, pode_editar=false, pode_excluir=false
            """)
            st.success("Só leitura"); st.rerun()
    with c3:
        if st.button(f"Remover tudo de {grupo_sel}"):
            exec_sql(f"DELETE FROM sec_grupo_aplicacao WHERE id_grupo={id_grupo}")
            st.warning("Permissões removidas"); st.rerun()