import streamlit as st
import importlib
from core.database import run_query
from core.permissivos import get_visible_menu, is_gestor, get_grupos_usuario

st.set_page_config(page_title="Emendas Parlamentares", page_icon="🏛", layout="wide", initial_sidebar_state="expanded")

# ===== CSS BLINDADO ANTI-TRADUCAO + MENU ORIGINAL =====
st.markdown('<meta name="google" content="notranslate">', unsafe_allow_html=True)
st.components.v1.html("""
<script>
const css = `
section[data-testid="stSidebar"] { background: white!important; border-right: 1px solid #efede9!important; }
section[data-testid="stSidebar"] div[data-testid="stExpander"] {
    border: 1px solid #efede9!important;
    border-radius: 12px!important;
    margin-bottom: 10px!important;
    background: white!important;
}
section[data-testid="stSidebar"] div[data-testid="stExpander"] summary {
    background: #f8f7f4!important;
    padding: 12px 14px!important;
    font-weight: 800!important;
    font-size: 11.5px!important;
    letter-spacing: 0.6px!important;
    text-transform: uppercase!important;
    color: #444!important;
    border-radius: 12px!important;
}
.grupo-ativo div[data-testid="stExpander"] {
    border: 2px solid #06B6D4!important;
    box-shadow: 0 6px 18px rgba(6,182,212,0.25)!important;
}
.grupo-ativo summary {
    background: #06B6D4!important;
    color: white!important;
}
.grupo-ativo summary p,.grupo-ativo summary span,.grupo-ativo summary svg {
    color: white!important;
    fill: white!important;
    font-weight: 900!important;
}
section[data-testid="stSidebar"] div[data-testid="stExpander"] button {
    text-align: left!important;
    justify-content: flex-start!important;
    padding-left: 12px!important;
    border-radius: 8px!important;
    font-size: 13.5px!important;
    margin-bottom: 4px!important;
}
section[data-testid="stSidebar"] div[data-testid="stExpander"] button[kind="secondary"] {
    background: transparent!important;
    color: #444!important;
}
section[data-testid="stSidebar"] div[data-testid="stExpander"] button[kind="primary"] {
    background: #06B6D4!important;
    border-color: #06B6D4!important;
    color: white!important;
    font-weight: 700!important;
    box-shadow: 0 3px 10px rgba(6,182,212,0.35)!important;
    transform: scale(1.02);
}
`;
const parentDoc = window.parent.document;
let style = parentDoc.getElementById('fix-menu-style');
if (!style) {
  style = parentDoc.createElement('style');
  style.id = 'fix-menu-style';
  style.setAttribute('translate','no');
  style.className = 'notranslate';
  parentDoc.head.appendChild(style);
}
style.innerHTML = css;
</script>
""", height=0)

st.markdown("""
<style translate="no" class="notranslate">
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;800&display=swap');
html, body, [class*="css"] { font-family: 'Inter', sans-serif; }
.stApp, section.main > div, div[data-testid="stAppViewContainer"], div[data-testid="block-container"] { background: #F6F6F7!important; }
.card-white { background: white; border-radius: 14px; padding: 14px 16px; border: 1px solid #f0efe9; margin-bottom: 12px; text-align: left!important; }
.card-white * { text-align: left!important; }
.badge-grupo { background: #06B6D4; color: white; border-radius: 6px; padding: 2px 8px; font-size: 10px; font-weight: 800; letter-spacing: 0.5px; display: inline-block; margin-top: 6px; }
</style>
""", unsafe_allow_html=True)

def tela_login():
    c1,c2,c3 = st.columns([1,1.2,1])
    with c2:
        st.markdown('<div class="card-white notranslate" translate="no" style="margin-top:40px;"><h2>🏛 Emendas</h2><p style="color:#9a9994; font-size:13px;">Sistema de Gestão de Emendas Parlamentares</p></div>', unsafe_allow_html=True)
        with st.form("login"):
            email = st.text_input("Email")
            senha = st.text_input("Senha", type="password")
            entrar = st.form_submit_button("Entrar", type="primary", use_container_width=True)
            if entrar:
                from core.permissivos import autenticar
                user = autenticar(email, senha)
                if user:
                    st.session_state['id_usuario'] = int(user['id_usuario'])
                    st.session_state['nm_usuario'] = user['nm_usuario']
                    st.session_state['email'] = user['email']
                    st.session_state['logado'] = True
                    st.rerun()
                else:
                    st.error("Email ou senha inválidos")
        df_total = run_query(f"SELECT COUNT(*) as total FROM sec_usuario")
        if not df_total.empty and int(df_total.iloc[0]['total']) == 0:
            st.info("Nenhum usuário cadastrado. Crie o primeiro GESTOR.")
            with st.form("primeiro_gestor"):
                nm = st.text_input("Nome")
                em = st.text_input("Email Gestor")
                se = st.text_input("Senha", type="password")
                if st.form_submit_button("Criar GESTOR"):
                    import hashlib
                    try:
                        import bcrypt
                        h = bcrypt.hashpw(se.encode(), bcrypt.gensalt()).decode()
                    except:
                        h = hashlib.sha256(se.encode()).hexdigest()
                    h_clean = h.replace("'","''")
                    em_clean = em.lower().strip().replace("'","''")
                    nm_clean = nm.replace("'","''")
                    from core.database import exec_sql
                    exec_sql(f"INSERT INTO sec_usuario (nm_usuario, email, senha_hash) VALUES ('{nm_clean}', '{em_clean}', '{h_clean}')")
                    df_u = run_query(f"SELECT id_usuario FROM sec_usuario WHERE email='{em_clean}'")
                    if not df_u.empty:
                        uid = int(df_u.iloc[0]['id_usuario'])
                        df_g = run_query(f"SELECT id_grupo FROM sec_grupo WHERE nm_grupo='GESTOR'")
                        if not df_g.empty:
                            gid = int(df_g.iloc[0]['id_grupo'])
                            exec_sql(f"INSERT INTO sec_usuario_grupo VALUES ({uid}, {gid}) ON CONFLICT DO NOTHING")
                    st.success("Gestor criado! Faça login."); st.rerun()

if 'logado' not in st.session_state:
    st.session_state['logado'] = False
if not st.session_state['logado']:
    tela_login()
    st.stop()

id_usuario = st.session_state.get('id_usuario')

def get_grupo_da_pagina_atual(pagina_id, menu_df):
    row = menu_df[menu_df['id_modulo']==pagina_id]
    if not row.empty:
        return row.iloc[0]['grupo_menu']
    return None

MAPA_LABELS_FIX = {
    'repasses': 'REPASSES',
    'repassagens': 'REPASSES',
    'emendas': 'EMENDAS',
    'emendas_itens': 'ITENS EMENDA',
    'dashboard': 'DASHBOARD',
    'execucao': 'EXECUCAO',
}

with st.sidebar:
    grupos_user = get_grupos_usuario(id_usuario)
    grupo_txt = ", ".join(grupos_user) if grupos_user else "SEM GRUPO"

    st.markdown(f"""
    <div class='card-white notranslate' translate='no'>
        <b>{st.session_state.get('nm_usuario','')}</b><br>
        <span style='font-size:11px; color:#9a9994;'>{st.session_state.get('email','')}</span><br>
        <span class='badge-grupo notranslate' translate='no'>{grupo_txt}</span>
    </div>
    """, unsafe_allow_html=True)

    menu_df = get_visible_menu(id_usuario)

    if menu_df.empty:
        st.warning("Sem grupo vinculado. Avise o GESTOR.")
    else:
        if 'pagina_atual' not in st.session_state:
            st.session_state['pagina_atual'] = menu_df.iloc[0]['id_modulo']

        grupo_atual = get_grupo_da_pagina_atual(st.session_state['pagina_atual'], menu_df)
        grupos = menu_df['grupo_menu'].unique().tolist()

        for g in grupos:
            df_g = menu_df[menu_df['grupo_menu']==g]
            is_grupo_ativo = (g == grupo_atual)

            if is_grupo_ativo:
                st.markdown('<div class="grupo-ativo">', unsafe_allow_html=True)

            with st.expander(f"{g} • {len(df_g)}", expanded=True):
                for _, r in df_g.iterrows():
                    mod = r['id_modulo']
                    nome_raw = str(r['nm_aplicacao'] or mod).strip()
                    nome_lower = nome_raw.lower()
                    nome = MAPA_LABELS_FIX.get(nome_lower, nome_raw.upper())
                    if 'repass' in nome_lower:
                        nome = 'REPASSES'

                    is_active = st.session_state['pagina_atual'] == mod
                    if st.button(f"{nome}", key=f"menu_{mod}", use_container_width=True, type="primary" if is_active else "secondary"):
                        st.session_state['pagina_atual'] = mod
                        st.rerun()

            if is_grupo_ativo:
                st.markdown('</div>', unsafe_allow_html=True)

    st.divider()
    if st.button("Sair", use_container_width=True):
        for k in list(st.session_state.keys()):
            del st.session_state[k]
        st.rerun()

modulo_nome = st.session_state.get('pagina_atual', 'dashboard')
MAPA_ARQUIVOS = {
    'dashboard': 'dashboard',
    'usuarios': 'sec_usuarios',
    'sec_usuarios': 'sec_usuarios',
    'grupos': 'sec_grupos',
    'sec_grupos': 'sec_grupos',
    'aplicacoes': 'sec_aplicacoes',
    'sec_aplicacoes': 'sec_aplicacoes',
    'permissoes': 'sec_grupo_permissoes',
    'grupos_permissoes': 'sec_grupo_permissoes',
    'sec_grupo_permissoes': 'sec_grupo_permissoes',
    'grupo_permissoes': 'sec_grupo_permissoes',
    'municipios': 'municipios',
    'partidos': 'partidos',
    'parlamentares': 'parlamentares',
    'tipos_emenda': 'tipos_emenda',
    'fontes_recurso': 'fontes_recurso',
    'emendas': 'emendas',
    'emendas_itens': 'emendas_itens',
    'repasses': 'repasses',
    'repassagens': 'repasses',
    'execucao': 'execucao',
}
arquivo = MAPA_ARQUIVOS.get(modulo_nome, modulo_nome)

try:
    mod = importlib.import_module(f"app_pages.{arquivo}")
    mod.render()
except ModuleNotFoundError:
    tentativas = [arquivo, f"sec_{arquivo}", arquivo.replace("sec_","")]
    for t in tentativas:
        try:
            mod = importlib.import_module(f"app_pages.{t}")
            mod.render()
            break
        except:
            continue
    else:
        st.error(f"Arquivo não encontrado: app_pages/{arquivo}.py (id_modulo={modulo_nome})")
        st.info(f"Arquivos que o sistema tentou: {tentativas}")