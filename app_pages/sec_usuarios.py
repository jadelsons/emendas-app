import streamlit as st
from core.database import run_query, exec_sql
import hashlib
try:
    import bcrypt
    HAS_BCRYPT = True
except:
    HAS_BCRYPT = False

def hash_senha(senha: str):
    if HAS_BCRYPT:
        return bcrypt.hashpw(senha.encode(), bcrypt.gensalt()).decode()
    return hashlib.sha256(senha.encode()).hexdigest()

def clean(txt: str):
    return txt.replace("'", "''") if txt else ""

def render():
    from core.permissivos import get_permissao_modulo, is_gestor

    id_usuario_logado = st.session_state.get('id_usuario')
    if not is_gestor(id_usuario_logado):
        st.error("Apenas GESTOR acessa Usuários.")
        return

    perm = get_permissao_modulo(id_usuario_logado, 'sec_usuarios')

    st.markdown('<div class="card-white"><b>Gestão de Usuários</b> <span class="pill">sec_usuario</span> <span class="pill">sec_usuario_grupo</span><br><span style="font-size:12px; color:#9a9994;">Criar usuário, vincular grupos e resetar senha.</span></div>', unsafe_allow_html=True)

    df_users = run_query(f"""
        SELECT u.id_usuario, u.nm_usuario, u.email, u.ativo, u.dt_criacao, u.dt_ultimo_acesso,
               STRING_AGG(g.nm_grupo, ', ' ORDER BY g.nm_grupo) as grupos
        FROM sec_usuario u
        LEFT JOIN sec_usuario_grupo ug ON ug.id_usuario = u.id_usuario
        LEFT JOIN sec_grupo g ON g.id_grupo = ug.id_grupo
        GROUP BY u.id_usuario, u.nm_usuario, u.email, u.ativo, u.dt_criacao, u.dt_ultimo_acesso
        ORDER BY u.nm_usuario
    """)

    df_grupos = run_query(f"SELECT id_grupo, nm_grupo FROM sec_grupo ORDER BY nm_grupo")

    tab1, tab2 = st.tabs(["📋 Usuários", "➕ Novo Usuário"])

    with tab1:
        if df_users.empty:
            st.info("Nenhum usuário")
        else:
            st.dataframe(df_users, use_container_width=True, hide_index=True)

            st.markdown("#### Editar / Resetar")
            user_sel = st.selectbox("Selecione usuário", df_users['email'].tolist(), key="sel_user")
            if user_sel:
                u_row = df_users[df_users['email']==user_sel].iloc[0]
                u_id = int(u_row['id_usuario'])

                c1,c2 = st.columns(2)
                with c1:
                    st.markdown(f"<div class='card-white'><b>{u_row['nm_usuario']}</b><br><span style='font-size:12px'>{u_row['email']}</span><br><span class='pill active'>{u_row['grupos'] or 'SEM GRUPO'}</span> <span class='pill'>{'ATIVO' if u_row['ativo'] else 'INATIVO'}</span></div>", unsafe_allow_html=True)

                    novo_nome = st.text_input("Nome", value=u_row['nm_usuario'], key="edit_nome")
                    novo_email = st.text_input("Email", value=u_row['email'], key="edit_email")
                    ativo = st.checkbox("Ativo", value=bool(u_row['ativo']), key="edit_ativo")

                    if st.button("Salvar Alterações", type="primary", disabled=not perm['pode_editar']):
                        nome_c = clean(novo_nome)
                        email_c = clean(novo_email.lower().strip())
                        ativo_sql = str(ativo).lower()
                        exec_sql(f"UPDATE sec_usuario SET nm_usuario='{nome_c}', email='{email_c}', ativo={ativo_sql} WHERE id_usuario={u_id}")
                        st.success("Atualizado!"); st.rerun()

                    st.divider()
                    st.markdown("**Grupos**")
                    grupos_atuais_df = run_query(f"SELECT id_grupo FROM sec_usuario_grupo WHERE id_usuario={u_id}")
                    grupos_atuais = grupos_atuais_df['id_grupo'].tolist() if not grupos_atuais_df.empty else []

                    for _, gr in df_grupos.iterrows():
                        gid = int(gr['id_grupo'])
                        checked = gid in grupos_atuais
                        if st.checkbox(f"{gr['nm_grupo']}", value=checked, key=f"chk_gr_{u_id}_{gid}"):
                            if not checked:
                                exec_sql(f"INSERT INTO sec_usuario_grupo VALUES ({u_id}, {gid}) ON CONFLICT DO NOTHING")
                        else:
                            if checked:
                                exec_sql(f"DELETE FROM sec_usuario_grupo WHERE id_usuario={u_id} AND id_grupo={gid}")

                    if st.button("Atualizar Grupos", key="btn_at_gr"):
                        st.success("Grupos atualizados"); st.rerun()

                with c2:
                    st.markdown("<div class='card-white'><b>Reset de Senha</b><br><span style='font-size:12px; color:#9a9994;'>Gera nova senha com hash seguro.</span></div>", unsafe_allow_html=True)
                    nova_senha = st.text_input("Nova senha", type="password", key="nova_senha")
                    if st.button("Resetar Senha", type="secondary", disabled=not perm['pode_editar']):
                        if len(nova_senha) < 4:
                            st.error("Senha muito curta")
                        else:
                            h = clean(hash_senha(nova_senha))
                            exec_sql(f"UPDATE sec_usuario SET senha_hash='{h}' WHERE id_usuario={u_id}")
                            st.success(f"Senha resetada para {u_row['email']}")

                    st.divider()
                    if st.button("🗑️ Excluir Usuário", disabled=not perm['pode_excluir']):
                        if u_id == id_usuario_logado:
                            st.error("Você não pode excluir você mesmo")
                        else:
                            exec_sql(f"DELETE FROM sec_usuario_grupo WHERE id_usuario={u_id}")
                            exec_sql(f"DELETE FROM sec_usuario WHERE id_usuario={u_id}")
                            st.warning("Usuário excluído"); st.rerun()

    with tab2:
        if not perm['pode_incluir']:
            st.warning("Sem permissão para incluir")
            return
        with st.form("novo_user"):
            nm = st.text_input("Nome completo")
            email = st.text_input("Email (será o login)")
            senha = st.text_input("Senha inicial", type="password")
            grupos_sel = st.multiselect("Grupos", df_grupos['nm_grupo'].tolist(), default=["CONSULTA"])
            if st.form_submit_button("Criar Usuário", type="primary", use_container_width=True):
                if not nm or not email or not senha:
                    st.error("Preencha tudo")
                else:
                    email_c = clean(email.lower().strip())
                    nm_c = clean(nm)
                    h = clean(hash_senha(senha))
                    existe = run_query(f"SELECT 1 FROM sec_usuario WHERE email='{email_c}'")
                    if not existe.empty:
                        st.error("Email já existe")
                    else:
                        exec_sql(f"INSERT INTO sec_usuario (nm_usuario, email, senha_hash) VALUES ('{nm_c}', '{email_c}', '{h}')")
                        df_new = run_query(f"SELECT id_usuario FROM sec_usuario WHERE email='{email_c}'")
                        if not df_new.empty:
                            new_id = int(df_new.iloc[0]['id_usuario'])
                            for g_nome in grupos_sel:
                                g_nome_c = clean(g_nome)
                                df_g = run_query(f"SELECT id_grupo FROM sec_grupo WHERE nm_grupo='{g_nome_c}'")
                                if not df_g.empty:
                                    gid = int(df_g.iloc[0]['id_grupo'])
                                    exec_sql(f"INSERT INTO sec_usuario_grupo VALUES ({new_id}, {gid}) ON CONFLICT DO NOTHING")
                            st.success(f"Usuário {nm} criado!"); st.rerun()