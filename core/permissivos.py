from core.database import run_query
import hashlib
try:
    import bcrypt
    HAS_BCRYPT = True
except:
    HAS_BCRYPT = False

MAPA_ARQUIVOS = {
    'dashboard': 'dashboard',
    'sec_usuarios': 'sec_usuarios',
    'sec_grupos': 'sec_grupos',
    'sec_aplicacoes': 'sec_aplicacoes',
    'sec_grupo_permissoes': 'sec_grupo_permissoes',
    'municipios': 'municipios',
    'partidos': 'partidos',
    'parlamentares': 'parlamentares',
    'tipos_emenda': 'tipos_emenda',
    'fontes_recurso': 'fontes_recurso',
    'emendas': 'emendas',
    'emendas_itens': 'emendas_itens',
    'repasses': 'repasses',
}

def clean(txt):
    return txt.replace("'","''") if txt else ""

def check_senha(senha_digitada: str, hash_banco: str):
    if not hash_banco:
        return False
    # tenta bcrypt
    if HAS_BCRYPT and hash_banco.startswith("$2"):
        try:
            return bcrypt.checkpw(senha_digitada.encode(), hash_banco.encode())
        except:
            pass
    # fallback sha256
    return hashlib.sha256(senha_digitada.encode()).hexdigest() == hash_banco

def autenticar(email: str, senha: str):
    if not email or not senha:
        return None
    email_c = clean(email.lower().strip())
    df = run_query(f"SELECT id_usuario, nm_usuario, email, senha_hash, ativo FROM sec_usuario WHERE email='{email_c}'")
    if df.empty:
        return None
    row = df.iloc[0]
    if not row['ativo']:
        return None
    if check_senha(senha, row['senha_hash']):
        # atualiza ultimo acesso
        from core.database import exec_sql
        try:
            exec_sql(f"UPDATE sec_usuario SET dt_ultimo_acesso=NOW() WHERE id_usuario={int(row['id_usuario'])}")
        except:
            pass
        return {
            'id_usuario': int(row['id_usuario']),
            'nm_usuario': row['nm_usuario'],
            'email': row['email']
        }
    return None

def get_grupos_usuario(id_usuario: int):
    if not id_usuario:
        return []
    df = run_query(f"SELECT g.nm_grupo FROM sec_usuario_grupo ug JOIN sec_grupo g ON g.id_grupo=ug.id_grupo WHERE ug.id_usuario={int(id_usuario)}")
    if df.empty:
        return []
    return df['nm_grupo'].tolist()

def is_gestor(id_usuario: int):
    grupos = get_grupos_usuario(id_usuario)
    return 'GESTOR' in grupos

def get_visible_menu(id_usuario: int):
    if not id_usuario:
        return run_query(f"SELECT * FROM sec_aplicacao WHERE 1=0")
    # Usa a view que já une permissões
    if is_gestor(id_usuario):
        # GESTOR vê tudo que está ativo
        df = run_query(f"""
            SELECT DISTINCT a.id_aplicacao, a.nm_aplicacao, a.id_modulo, a.grupo_menu, a.icon, a.ordem
            FROM sec_aplicacao a
            WHERE a.ativo=true
            ORDER BY a.grupo_menu, a.ordem
        """)
        return df
    else:
        df = run_query(f"""
            SELECT a.id_aplicacao, a.nm_aplicacao, a.id_modulo, a.grupo_menu, a.icon, a.ordem,
                   MAX(v.pode_visualizar::int) as pode_ver
            FROM vw_usuario_permissoes v
            JOIN sec_aplicacao a ON a.id_aplicacao = v.id_aplicacao
            WHERE v.id_usuario={int(id_usuario)} AND v.pode_visualizar=true AND a.ativo=true
            GROUP BY a.id_aplicacao, a.nm_aplicacao, a.id_modulo, a.grupo_menu, a.icon, a.ordem
            ORDER BY a.grupo_menu, a.ordem
        """)
        return df

def get_permissao_modulo(id_usuario: int, id_modulo: str):
    # Retorna dict com pode_visualizar, incluir, editar, excluir
    default = {'pode_visualizar': False, 'pode_incluir': False, 'pode_editar': False, 'pode_excluir': False}
    if not id_usuario or not id_modulo:
        return default
    if is_gestor(id_usuario):
        return {'pode_visualizar': True, 'pode_incluir': True, 'pode_editar': True, 'pode_excluir': True}

    mod_c = clean(id_modulo)
    df = run_query(f"""
        SELECT
            BOOL_OR(v.pode_visualizar) as pode_visualizar,
            BOOL_OR(v.pode_incluir) as pode_incluir,
            BOOL_OR(v.pode_editar) as pode_editar,
            BOOL_OR(v.pode_excluir) as pode_excluir
        FROM vw_usuario_permissoes v
        JOIN sec_aplicacao a ON a.id_aplicacao=v.id_aplicacao
        WHERE v.id_usuario={int(id_usuario)} AND a.id_modulo='{mod_c}'
        GROUP BY a.id_modulo
    """)
    if df.empty:
        return default
    r = df.iloc[0]
    return {
        'pode_visualizar': bool(r['pode_visualizar']),
        'pode_incluir': bool(r['pode_incluir']),
        'pode_editar': bool(r['pode_editar']),
        'pode_excluir': bool(r['pode_excluir']),
    }