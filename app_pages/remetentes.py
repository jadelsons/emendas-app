import streamlit as st
from core.database import run_query, exec_sql, get_conn

def insert_parent_and_get_id(tp, nm, id_casa, ativo):
    conn = get_conn()
    if not conn:
        return None, "Sem conexão"
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO bi_remetente (tp_remetente, nm_remetente, id_casa_legislativa, ativo)
            VALUES (%s,%s,%s,%s) RETURNING id_remetente
        """, (tp, nm.strip(), id_casa, ativo))
        new_id = cur.fetchone()[0]
        conn.commit()
        cur.close()
        return new_id, "OK"
    except Exception as e:
        conn.rollback()
        return None, str(e)

def render():
    st.markdown("""
    <div style='background:white; border-radius:18px; padding:22px; border:1px solid #efede8; margin-bottom:14px;'>
    <b style='font-size:16px;'>👤 Cadastro de Remetentes - Modelo Pai/Filho</b><br>
    <span style='font-size:12px; color:#9a9994;'>bi_remetente (pai) + 3 filhas com CASCADE | Escolha o tipo antes de preencher</span>
    </div>""", unsafe_allow_html=True)

    df_casas = run_query("SELECT id_casa, nm_casa, sigla_casa FROM bi_casa_legislativa ORDER BY sigla_casa")
    df_partidos = run_query("SELECT id_partido, sigla_partido, nm_partido FROM bi_partido ORDER BY sigla_partido")
    map_casa = {row['id_casa']: f"{row['sigla_casa']} - {row['nm_casa']}" for _, row in df_casas.iterrows()} if not df_casas.empty else {}
    map_partido = {row['id_partido']: f"{row['sigla_partido']} - {row['nm_partido']}" for _, row in df_partidos.iterrows()} if not df_partidos.empty else {}

    tab1, tab2, tab3 = st.tabs(["📋 Listar", "➕ Novo Remetente", "✏️ Editar"])

    with tab1:
        df = run_query("""
            SELECT r.id_remetente, r.tp_remetente, r.nm_remetente, r.ativo,
                   c.sigla_casa,
                   COALESCE(ri.nr_cpf, '') as cpf,
                   COALESCE(ri.cd_email,'') as email,
                   p.sigla_partido,
                   COALESCE(rb.sg_uf,'') as uf,
                   COALESCE(rb.tp_bancada,'') as tp_bancada,
                   rb.qt_membros,
                   COALESCE(rc.nm_comissao_oficial,'') as nm_comissao
            FROM bi_remetente r
            LEFT JOIN bi_casa_legislativa c ON c.id_casa = r.id_casa_legislativa
            LEFT JOIN bi_remetente_individual ri ON ri.id_remetente = r.id_remetente
            LEFT JOIN bi_partido p ON p.id_partido = ri.id_partido
            LEFT JOIN bi_remetente_bancada rb ON rb.id_remetente = r.id_remetente
            LEFT JOIN bi_remetente_comissao rc ON rc.id_remetente = r.id_remetente
            ORDER BY r.tp_remetente, r.nm_remetente
        """)
        if df.empty:
            st.info("Nenhum remetente cadastrado.")
        else:
            st.dataframe(df, use_container_width=True, hide_index=True)
            st.divider()
            c1,c2 = st.columns([3,1])
            with c1:
                id_del = st.selectbox("Excluir", df['id_remetente'].tolist(), format_func=lambda x: f"ID {x} | {df[df.id_remetente==x].iloc[0]['tp_remetente']} - {df[df.id_remetente==x].iloc[0]['nm_remetente']}", key="rem_del")
            with c2:
                st.write("")
                if st.button("🗑️ Excluir", key="rem_btn_del"):
                    ok,msg = exec_sql("DELETE FROM bi_remetente WHERE id_remetente=%s", (id_del,))
                    if ok:
                        st.success(f"Remetente {id_del} excluído!"); st.rerun()
                    else:
                        st.error(msg)

    with tab2:
        st.markdown("### 1️⃣ Escolha o Tipo de Remetente")
        # Fora do form - isso faz atualizar na hora
        tp = st.radio(
            "Selecione o tipo para continuar",
            ["INDIVIDUAL", "BANCADA", "COMISSAO"],
            index=0,
            horizontal=True,
            key="tp_novo_remetente",
            help="INDIVIDUAL = vereador/deputado | BANCADA = grupo de parlamentares | COMISSAO = comissão permanente"
        )

        # Mostra card explicativo do tipo escolhido
        if tp == "INDIVIDUAL":
            st.info("👤 **INDIVIDUAL**: Vereador, Deputado ou Senador. Ex: Ver. João Silva. Precisa de Partido e Casa Legislativa.")
        elif tp == "BANCADA":
            st.warning("👥 **BANCADA**: Grupo de parlamentares do mesmo partido ou bloco. Ex: Bancada do PL, Bloco da Base, Frente da Saúde.")
        else:
            st.success("🏛️ **COMISSÃO**: Comissão permanente ou especial da Casa. Ex: Comissão de Finanças, Comissão de Saúde.")

        st.markdown(f"### 2️⃣ Preencha os dados de {tp}")
        with st.form(f"form_{tp.lower()}"):
            st.write(f"**Dados Gerais - Quem é o remetente ({tp})**")
            colA, colB = st.columns(2)
            with colA:
                nm = st.text_input("Nome do Remetente *", placeholder="Ex: Ver. João Silva | Bancada do PL | Comissão de Saúde", max_chars=100)
            with colB:
                if not df_casas.empty:
                    id_casa_sel = st.selectbox("Casa Legislativa * (onde atua)", df_casas['id_casa'].tolist(), format_func=lambda x: map_casa.get(x, str(x)))
                else:
                    id_casa_sel = st.number_input("ID Casa Legislativa *", min_value=1, value=1)
                ativo = st.checkbox("Ativo", value=True)

            st.divider()
            st.write(f"**Detalhes específicos de {tp}**")

            # Campos dinâmicos - só os do tipo escolhido aparecem
            if tp == "INDIVIDUAL":
                c1,c2 = st.columns(2)
                with c1:
                    cd_genero = st.selectbox("Gênero do Parlamentar", [0,1,2], format_func=lambda x: {0:"Não informado",1:"Masculino",2:"Feminino"}.get(x))
                    if not df_partidos.empty:
                        id_partido_sel = st.selectbox("Partido do Parlamentar *", df_partidos['id_partido'].tolist(), format_func=lambda x: map_partido.get(x, str(x)), key="part_ind_novo")
                    else:
                        id_partido_sel = st.number_input("ID Partido *", min_value=1, value=1)
                    nr_cpf = st.text_input("CPF do Parlamentar", placeholder="000.000.000-00", max_chars=14)
                with c2:
                    cd_email = st.text_input("E-mail Institucional", max_chars=200)
                    cd_telefone = st.text_input("Telefone / WhatsApp", max_chars=20)
                    cd_link_foto = st.text_input("Foto - URL da Imagem", placeholder="https://...")
                # guarda para uso no submit
                sg_uf = tp_bancada = nm_comissao_oficial = ds_competencia = ""
                qt_membros = 0

            elif tp == "BANCADA":
                c1,c2 = st.columns(2)
                with c1:
                    sg_uf = st.text_input("UF da Bancada *", placeholder="Ex: SP, RJ", max_chars=2)
                    tp_bancada = st.selectbox("Tipo de Bancada *", ["Partidária","Bloco Parlamentar","Frente Parlamentar","Bancada Temática","Outro"])
                with c2:
                    qt_membros = st.number_input("Quantidade de Membros *", min_value=1, value=5)
                    st.caption("Quantidade de parlamentares que compõem a bancada")
                # zera outros
                cd_genero = id_partido_sel = cd_link_foto = cd_email = cd_telefone = nr_cpf = nm_comissao_oficial = ds_competencia = None
                nr_cpf = cd_email = cd_telefone = cd_link_foto = ""

            else: # COMISSAO
                nm_comissao_oficial = st.text_input("Nome Oficial da Comissão * (conforme regimento)", max_chars=100, placeholder="Ex: Comissão de Finanças e Orçamento")
                ds_competencia = st.text_area("Competência da Comissão *", placeholder="Descreva a área de atuação da comissão...", height=100)
                cd_genero = id_partido_sel = cd_link_foto = cd_email = cd_telefone = nr_cpf = sg_uf = tp_bancada = None
                qt_membros = 0
                nr_cpf = cd_email = cd_telefone = cd_link_foto = sg_uf = tp_bancada = ""

            btn = st.form_submit_button(f"💾 Salvar {tp}", type="primary", use_container_width=True)
            if btn:
                if not nm:
                    st.error("Preencha o nome")
                else:
                    new_id, msg = insert_parent_and_get_id(tp, nm, int(id_casa_sel), ativo)
                    if not new_id:
                        st.error(f"Erro ao inserir pai: {msg}")
                    else:
                        ok_filha = True
                        msg_filha = "OK"
                        if tp == "INDIVIDUAL":
                            ok_filha, msg_filha = exec_sql(
                                "INSERT INTO bi_remetente_individual (id_remetente, cd_genero, id_partido, cd_link_foto, cd_email, cd_telefone, nr_cpf) VALUES (%s,%s,%s,%s,%s,%s,%s)",
                                (new_id, int(cd_genero) if cd_genero is not None else None, int(id_partido_sel) if id_partido_sel else None, cd_link_foto.strip() or None, cd_email.strip() or None, cd_telefone.strip() or None, nr_cpf.strip() or None)
                            )
                        elif tp == "BANCADA":
                            ok_filha, msg_filha = exec_sql(
                                "INSERT INTO bi_remetente_bancada (id_remetente, sg_uf, tp_bancada, qt_membros) VALUES (%s,%s,%s,%s)",
                                (new_id, sg_uf.upper().strip(), tp_bancada.strip(), int(qt_membros))
                            )
                        else:
                            ok_filha, msg_filha = exec_sql(
                                "INSERT INTO bi_remetente_comissao (id_remetente, nm_comissao_oficial, ds_competencia) VALUES (%s,%s,%s)",
                                (new_id, nm_comissao_oficial.strip() or nm.strip(), ds_competencia.strip() or None)
                            )
                        if ok_filha:
                            st.success(f"✅ {tp} ID {new_id} - {nm} cadastrado!"); st.rerun()
                        else:
                            exec_sql("DELETE FROM bi_remetente WHERE id_remetente=%s", (new_id,))
                            st.error(f"Erro filha {tp}: {msg_filha}")

    with tab3:
        df = run_query("SELECT id_remetente, tp_remetente, nm_remetente, id_casa_legislativa, ativo FROM bi_remetente ORDER BY nm_remetente")
        if df.empty:
            st.info("Nenhum para editar")
        else:
            id_edit = st.selectbox("Selecione para editar", df['id_remetente'].tolist(), format_func=lambda x: f"ID {x} | {df[df.id_remetente==x].iloc[0]['tp_remetente']} - {df[df.id_remetente==x].iloc[0]['nm_remetente']}", key="rem_edit_sel")
            row = df[df.id_remetente==id_edit].iloc[0]
            tp_atual = row['tp_remetente']

            df_filha = None
            if tp_atual == "INDIVIDUAL":
                df_filha = run_query(f"SELECT * FROM bi_remetente_individual WHERE id_remetente={int(id_edit)}")
            elif tp_atual == "BANCADA":
                df_filha = run_query(f"SELECT * FROM bi_remetente_bancada WHERE id_remetente={int(id_edit)}")
            elif tp_atual == "COMISSAO":
                df_filha = run_query(f"SELECT * FROM bi_remetente_comissao WHERE id_remetente={int(id_edit)}")

            with st.form("form_edit_rem"):
                st.write(f"Editando ID **{id_edit}** - Tipo **{tp_atual}** (tipo não pode ser trocado, exclua e recrie se precisar)")
                c1,c2 = st.columns(2)
                with c1:
                    nm_edit = st.text_input("Nome do Remetente", value=str(row['nm_remetente']), max_chars=100)
                with c2:
                    if not df_casas.empty:
                        try:
                            idx_casa = df_casas[df_casas.id_casa==int(row['id_casa_legislativa'])].index[0]
                            def_idx = int(df_casas.index.get_loc(idx_casa))
                        except:
                            def_idx = 0
                        id_casa_edit = st.selectbox("Casa", df_casas['id_casa'].tolist(), index=def_idx, format_func=lambda x: map_casa.get(x,str(x)), key="casa_edit")
                    else:
                        id_casa_edit = st.number_input("ID Casa", value=int(row['id_casa_legislativa'] or 1))
                    ativo_edit = st.checkbox("Ativo", value=bool(row['ativo']))

                st.divider()
                if tp_atual == "INDIVIDUAL" and df_filha is not None and not df_filha.empty:
                    f = df_filha.iloc[0]
                    c1,c2 = st.columns(2)
                    with c1:
                        gen_edit = st.selectbox("Gênero do Parlamentar", [0,1,2], index=int(f['cd_genero'] or 0), format_func=lambda x: {0:"Não informado",1:"Masculino",2:"Feminino"}.get(x))
                        if not df_partidos.empty:
                            try:
                                idx_part = df_partidos[df_partidos.id_partido==int(f['id_partido'])].index[0]
                                def_idx_part = int(df_partidos.index.get_loc(idx_part))
                            except:
                                def_idx_part = 0
                            part_edit = st.selectbox("Partido", df_partidos['id_partido'].tolist(), index=def_idx_part, format_func=lambda x: map_partido.get(x,str(x)), key="part_edit2")
                        else:
                            part_edit = st.number_input("ID Partido", value=int(f['id_partido'] or 1))
                        cpf_edit = st.text_input("CPF do Parlamentar", value=str(f['nr_cpf'] or ""), max_chars=14)
                    with c2:
                        email_edit = st.text_input("E-mail Institucional", value=str(f['cd_email'] or ""))
                        tel_edit = st.text_input("Telefone / WhatsApp", value=str(f['cd_telefone'] or ""))
                        foto_edit = st.text_input("Foto - URL da Imagem", value=str(f['cd_link_foto'] or ""))
                elif tp_atual == "BANCADA" and df_filha is not None and not df_filha.empty:
                    f = df_filha.iloc[0]
                    c1,c2 = st.columns(2)
                    with c1:
                        uf_edit = st.text_input("UF da Bancada", value=str(f['sg_uf'] or ""), max_chars=2)
                        tp_banc_edit = st.selectbox("Tipo Bancada", ["Partidária","Bloco Parlamentar","Frente Parlamentar","Bancada Temática","Outro"], index=0)
                    with c2:
                        qt_edit = st.number_input("Quantidade de Membros", value=int(f['qt_membros'] or 1), min_value=1)
                elif tp_atual == "COMISSAO" and df_filha is not None and not df_filha.empty:
                    f = df_filha.iloc[0]
                    nm_com_edit = st.text_input("Nome Oficial da Comissão", value=str(f['nm_comissao_oficial'] or ""))
                    comp_edit = st.text_area("Competência da Comissão", value=str(f['ds_competencia'] or ""))

                btn_up = st.form_submit_button("💾 Atualizar", type="primary", use_container_width=True)
                if btn_up:
                    ok1, msg1 = exec_sql("UPDATE bi_remetente SET nm_remetente=%s, id_casa_legislativa=%s, ativo=%s WHERE id_remetente=%s", (nm_edit.strip(), int(id_casa_edit), bool(ativo_edit), int(id_edit)))
                    if not ok1:
                        st.error(f"Erro pai: {msg1}")
                    else:
                        ok2 = True
                        msg2 = "OK"
                        if tp_atual == "INDIVIDUAL":
                            ok2, msg2 = exec_sql("UPDATE bi_remetente_individual SET cd_genero=%s, id_partido=%s, cd_link_foto=%s, cd_email=%s, cd_telefone=%s, nr_cpf=%s WHERE id_remetente=%s",
                                (int(gen_edit), int(part_edit), foto_edit.strip() or None, email_edit.strip() or None, tel_edit.strip() or None, cpf_edit.strip() or None, int(id_edit)))
                        elif tp_atual == "BANCADA":
                            ok2, msg2 = exec_sql("UPDATE bi_remetente_bancada SET sg_uf=%s, tp_bancada=%s, qt_membros=%s WHERE id_remetente=%s",
                                (uf_edit.upper().strip(), tp_banc_edit.strip(), int(qt_edit), int(id_edit)))
                        elif tp_atual == "COMISSAO":
                            ok2, msg2 = exec_sql("UPDATE bi_remetente_comissao SET nm_comissao_oficial=%s, ds_competencia=%s WHERE id_remetente=%s",
                                (nm_com_edit.strip(), comp_edit.strip() or None, int(id_edit)))
                        if ok2:
                            st.success(f"Remetente {id_edit} atualizado!"); st.rerun()
                        else:
                            st.error(f"Erro filha: {msg2}")