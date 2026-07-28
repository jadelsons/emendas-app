import streamlit as st
from core.database import run_query, exec_sql
import hashlib

# Tenta usar bcrypt se tiver instalado, senão usa sha256
try:
    import bcrypt
    HAS_BCRYPT = True
except:
    HAS_BCRYPT = False

def hash_senha(senha: str):
    if HAS_BCRYPT:
        return bcrypt.hashpw(senha.encode(), bcrypt.gensalt()).decode()
    else:
        return hashlib.sha256(senha.encode()).hexdigest()

def check_senha(senha_digitada: str, senha_hash_banco: str):
    if HAS_BCRYPT and senha_hash_banco.startswith("$2b$"):
        return bcrypt.checkpw(senha_digitada.encode(), senha_hash_banco.encode())
    else:
        return hashlib.sha256(senha_digitada.encode()).hexdigest() == senha_hash_banco

def render_login():
    st.markdown("""
    <style>
   .login-card {background:white; border-radius:20px; padding:30px; border:1px solid #efede8; max-width:420px; margin: 40px auto;}
   .login-title {font-size:22px; font-weight:700; text-align:center; margin-bottom:6px;}
   .login-sub {font-size:13px; color:#9a9994; text-align:center; margin-bottom:20px;}
    </style>
    """, unsafe_allow_html=True)

    # Se já logado, não mostra login
    if st.session_state.get('logado'):
        return True

    # Verifica se existe algum usuário, se não, cria o primeiro GESTOR
    df_users = run_query("SELECT COUNT(*) as total FROM sec_usuario")
    if not df_users.empty and int(df_users.iloc[0]['total']) == 0:
        st.warning("Nenhum usuário cadastrado. Crie o primeiro administrador.")
        with st.form("primeiro_user"):
            nm = st.text_input("Nome")
            email = st.text_input("Email")
            senha = st.text_input("Senha", type="password")
            if st.form_submit_button("Criar Administrador GESTOR", type="primary", use_container_width=True):
                if not nm or not email or not senha:
                    st.error("Preencha tudo")
                else:
                    senha_hash = hash_senha(senha)
                    ok, msg = exec_sql("INSERT INTO sec_usuario (nm_usuario, email, senha_hash) VALUES (%s,%s,%s) RETURNING id_usuario", (nm, email.lower().strip(), senha_hash))
                    # Como exec_sql não retorna id, fazemos select
                    df_id = run_query("SELECT id_usuario FROM sec_usuario WHERE email=%s", (email.lower().strip(),))
                    if not df_id.empty:
                        id_new = int(df_id.iloc[0]['id_usuario'])
                        # Coloca no grupo GESTOR
                        df_gestor = run_query("SELECT id_grupo FROM sec_grupo WHERE nm_grupo='GESTOR'")
                        if not df_gestor.empty:
                            exec_sql("INSERT INTO sec_usuario_grupo (id_usuario, id_grupo) VALUES (%s,%s) ON CONFLICT DO NOTHING", (id_new, int(df_gestor.iloc[0]['id_grupo'])))
                        st.success("Admin criado! Faça login agora.")
                        st.rerun()
                    else:
                        st.error(f"Erro: {msg}")
        return False

    # TELA DE LOGIN NORMAL
    c1,c2,c3 = st.columns([1,1.2,1])
    with c2:
        st.markdown("""
        <div class="login-card">
            <div class="login-title">🔒 Emendas APP</div>
            <div class="login-sub">Acesso restrito - sec_usuario</div>
        </div>
        """, unsafe_allow_html=True)

        with st.form("form_login"):
            email = st.text_input("📧 Email", placeholder="seu@email.com")
            senha = st.text_input("🔑 Senha", type="password", placeholder="••••")
            btn = st.form_submit_button("Entrar", type="primary", use_container_width=True)

            if btn:
                if not email or not senha:
                    st.error("Informe email e senha")
                else:
                    df = run_query("SELECT * FROM sec_usuario WHERE email=%s AND ativo=true", (email.lower().strip(),))

                    if df.empty:
                        st.error("Usuário não encontrado ou inativo")
                    else:
                        user = df.iloc[0]
                        if not check_senha(senha, user['senha_hash']):
                            st.error("Senha incorreta")
                        else:
                            # Login OK - busca grupos
                            df_grupos = run_query("""
                                SELECT g.nm_grupo FROM sec_usuario_grupo ug
                                JOIN sec_grupo g ON g.id_grupo=ug.id_grupo
                                WHERE ug.id_usuario=%s
                            """, (int(user['id_usuario']),))

                            grupos = df_grupos['nm_grupo'].tolist() if not df_grupos.empty else []

                            if not grupos:
                                st.error("Usuário sem grupo. Avise o GESTOR.")
                            else:
                                # Grava sessão
                                st.session_state['logado'] = True
                                st.session_state['id_usuario'] = int(user['id_usuario'])
                                st.session_state['nm_usuario'] = user['nm_usuario']
                                st.session_state['email'] = user['email']
                                st.session_state['grupos'] = grupos
                                st.session_state['grupo_principal'] = grupos[0] # primeiro grupo como principal

                                # Atualiza último acesso
                                exec_sql("UPDATE sec_usuario SET dt_ultimo_acesso=now() WHERE id_usuario=%s", (int(user['id_usuario']),))

                                st.success(f"Bem-vindo, {user['nm_usuario']}!")
                                st.rerun()

        st.markdown("<div style='text-align:center; font-size:11px; color:#bbb; margin-top:15px;'>Tabela: sec_usuario | Esqueceu a senha? Peça ao GESTOR para resetar.</div>", unsafe_allow_html=True)

    return False

def logout():
    """Chame isso no botão Sair"""
    for k in ['logado','id_usuario','nm_usuario','email','grupos','grupo_principal','pagina']:
        if k in st.session_state:
            del st.session_state[k]
    st.rerun()