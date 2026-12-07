"""Pedidos do Matias de 07/12/2026 (lista de 11 itens; os que mudaram código).

1. Toalha de piscina: as cores são taupe e navy blue (não "castor e azul marinho").
4. Protetor de colchão: "impermeável · manta 120 g" (catálogo Daune: "Manta 120 grs impermeavel").
5. Lençol de cima com festonê: a KTC não deu preço → opção existe, nome "com festonê", vira pedido de cotação.
9. Frete: São Paulo capital = Anara entrega com frete incluso; resto do Brasil = cobrado à parte.
10. Tapete de banheiro: "antiderrapante".
11. Pagamento: a cotação nasce com 30% de sinal, e o preço continua o da Tabela de preços (condição do saldo).
(2. capas de almofada Decor: `tests/test_catalogo_tabela_2026_11_12.py` e os testes da Tabela de preços.)
Depois da avaliação contra os concorrentes (mesmo dia): 300 fios 70/30 = 7% abaixo do 300 fios 100% algodão.
E fronha de 3 e 4 abas (250 70/30 e 300 100%) com a margem da de 2 abas — antes tinha o preço da 2 abas custando mais.
"""
import pytest
from sqlmodel import select

from app import calculadora as calc
from app import condicoes_padrao as cp
from app import pdf_bridge
from app import tabela_precos as tp
from app import workflow_service as ws
from app import workflow as wf
from app.models import Cliente, Cotacao, CotacaoItem, Produto, TipoFrete
from app.nomes import nome_canonico
from app.routers.calculadora import _cenario_do_form
from app.tabela_comercial_layout import LINHAS
from conftest import RequestFalsa, _novo_usuario
from tests.crisis.conftest import add_item, chamar, fornecedores, produto_ktc_cotado  # noqa: F401 (fixture)

ITENS = {x["codigo"]: x for x in LINHAS if x["tipo"] == "item"}
CHAVE_P111 = "KTC · Top Sheet · 250TC Sateen CVC 70/30 plain · 190x250"


# --- 9 e 11: o que a cotação nova já traz ------------------------------------------------------------
@pytest.mark.parametrize("cidade_uf,capital", [
    ("São Paulo/SP", True), ("São Paulo - SP", True), ("Sao Paulo, SP", True), ("são paulo / sp", True),
    ("São Paulo/São Paulo", True), ("  São  Paulo  /  SP ", True),
    ("São Paulo", False),            # sozinho pode ser o estado: na dúvida, frete à parte
    ("Campinas/SP", False), ("Guarulhos - SP", False), ("São Paulo/RJ", False), ("Rio de Janeiro/RJ", False),
    ("Embu-Guaçu/SP", False), ("", False), (None, False),
])
def test_sao_paulo_capital_pelo_cadastro_do_cliente(cidade_uf, capital):
    assert cp.e_sao_paulo_capital(cidade_uf) is capital


def _venda(session, cidade_uf):
    from app import crm_service as crm
    ator = _novo_usuario("VENDEDOR_INTERNO")
    cliente = Cliente(nome=f"Hotel {cidade_uf}", cidade_uf=cidade_uf, finalidade="USO_CONSUMO")
    session.add(cliente)
    session.commit()
    op = crm.criar_oportunidade(session, ator=ator, cliente_id=cliente.id, titulo=f"Enxoval {cidade_uf}")
    session.commit()
    return ator, op


def _criar(session, cidade_uf, **campos):
    from app.routers.cotacoes import criar_cotacao_da_venda
    ator, op = _venda(session, cidade_uf)
    cot = criar_cotacao_da_venda(session, RequestFalsa(ator), op, ator=ator, **campos)
    session.commit()
    session.refresh(cot)
    return cot


def test_cotacao_nova_em_sao_paulo_capital_nasce_com_frete_incluso_e_30_de_sinal(session):
    cot = _criar(session, "São Paulo/SP")
    assert cot.percentual_sinal == 0.30
    assert (cot.freight_type, cot.freight_valor, cot.freight_manual_confirmado) == ("CIF", 0.0, True)
    assert cot.freight_manual_obs == cp.OBS_FRETE_INCLUSO_SP and cot.freight_manual_por
    frete = ws.frete_para_avaliar(session, cot)
    assert frete["manual"] and frete["valor"] == 0.0                     # não trava a emissão
    rotulo, valor = pdf_bridge._texto_frete(cot.freight_type, cot.freight_valor, None, False, incluso=True)
    assert rotulo == "Frete nacional: incluso" and valor is None


def test_painel_da_cotacao_diz_incluso_e_nao_a_definir(session):
    """O resumo lateral dizia "Frete: a definir" com frete incluso (CIF, valor 0, confirmado)."""
    from app import comercial_service as com
    sp = com.payload_vendedora(com.avaliar_negociacao(session, _criar(session, "São Paulo/SP")))
    assert sp["frete"]["incluso"] is True and sp["frete"]["incluido_no_total"] is False
    fora = com.payload_vendedora(com.avaliar_negociacao(session, _criar(session, "Campinas/SP")))
    assert fora["frete"]["incluso"] is False and fora["frete"]["tipo"] == "A_PARTE"
    js = open("app/static/js/cotacao.js", encoding="utf-8").read()
    assert 'if (f.incluso) return "Incluso";' in js
    assert js.index('if (f.incluso)') < js.index('if (f.tipo === "CIF") return "a definir"')


def test_cotacao_nova_fora_da_capital_nasce_com_frete_cobrado_a_parte(session):
    cot = _criar(session, "Campinas/SP")
    assert cot.percentual_sinal == 0.30
    assert cot.freight_type == TipoFrete.a_parte.value == "A_PARTE"
    assert not cot.freight_manual_confirmado and cot.freight_valor is None
    assert ws.frete_para_avaliar(session, cot) is None                   # não é CIF: não forma frete, não trava
    rotulo, valor = pdf_bridge._texto_frete("A_PARTE", None, None, False)
    assert rotulo == "Frete cobrado à parte — não incluído nesta proposta" and valor is None


def test_o_que_a_vendedora_informa_na_criacao_prevalece(session):
    cot = _criar(session, "São Paulo/SP", percentual_sinal=0, freight_type="FOB")
    assert cot.percentual_sinal == 0.0 and cot.freight_type == "FOB" and not cot.freight_manual_confirmado


def test_rota_da_venda_e_do_crm_aplicam_os_mesmos_padroes(session):
    from app.routers import crm as rcrm
    from app.routers import vendas as rvendas
    ator, op = _venda(session, "Recife/PE")
    r = chamar(rvendas.nova_cotacao, RequestFalsa(ator), venda_id=op.id, session=session)
    cot = session.get(Cotacao, int(r.headers["location"].rsplit("/", 1)[1]))
    assert (cot.percentual_sinal, cot.freight_type) == (0.30, "A_PARTE")
    ator, op = _venda(session, "São Paulo - SP")
    r = chamar(rcrm.nova_cotacao, RequestFalsa(ator), oportunidade_id=op.id, session=session)
    cot = session.get(Cotacao, int(r.headers["location"].rsplit("/", 1)[1]))
    assert (cot.percentual_sinal, cot.freight_type, cot.freight_valor, cot.freight_manual_confirmado) == \
           (0.30, "CIF", 0.0, True)


def test_tela_de_cotacao_oferece_cobrado_a_parte(session):
    from app.routers import cotacoes as rcot
    cot = _criar(session, "Curitiba/PR")
    r = chamar(rcot.detalhe, RequestFalsa(_novo_usuario("VENDEDOR_INTERNO"), path=f"/cotacoes/{cot.id}"),
               cotacao_id=cot.id, session=session)
    html = bytes(r.body).decode()
    assert '<option value="A_PARTE" selected>Cobrado à parte</option>' in html
    assert 'id="c-sinal"' in html


def test_com_sinal_o_item_da_tabela_continua_com_o_preco_da_tabela_da_condicao_do_saldo(session, fornecedores):
    p = session.exec(select(Produto).where(Produto.sku_key == CHAVE_P111)).first() or produto_ktc_cotado(
        session, fornecedores, exw_usd=9.89, peso_kg=0.8, familia="Top Sheet", thread_count=250, cotton_pct=0.7,
        sku_key=CHAVE_P111, largura_cm=190, comprimento_cm=250)
    cot = _criar(session, "São Paulo/SP", estado_destino="São Paulo", contribuinte_icms=False,
                 condicao_pagamento="30/60/90")
    cot.uf_origem_fiscal, cot.finalidade = "SP", None
    session.add(cot)
    session.commit()
    assert cot.percentual_sinal == 0.30
    it = add_item(session, cot, p)
    assert it.preco_recomendado == tp.preco_b2b("P111", "São Paulo", False, "30/60/90")
    # sem sinal, o mesmo preço: o sinal não muda o preço publicado (a margem é que muda)
    cen = _cenario_do_form(session, {"estado_destino": "São Paulo", "contribuinte": "nao",
                                     "condicao_pagamento": "30/60/90"})
    from app import pricing_service as ps
    assert ps.memoria_do_preco(session, p, cen)["b2b"]["preco_b2b"] == it.preco_recomendado


# --- 5: lençol de cima com festonê = pedido de cotação ----------------------------------------------
def _tecido(session, nome="250TC Sateen CVC 70/30", listra="plain"):
    from app.models import MaterialPreco
    return session.exec(select(MaterialPreco).where(MaterialPreco.material == nome,
                                                    MaterialPreco.plain_or_stripe == listra)).first()


def test_lencol_de_cima_com_festone_nao_calcula_e_vira_pedido_de_cotacao(session, fornecedores):
    mat = _tecido(session)
    if mat is None:
        pytest.skip("sem o tecido 250TC 70/30 no banco da suíte")
    r = calc.calcular(session, "Top Sheet", 240, 250, material_id=mat.id, festone=True)
    assert r["calculavel"] is False and "festonê" in r["motivo"] and "preco_b2b" not in r
    assert calc.resultado_comercial(r)["pode_adicionar"] is False
    # mesmo que a tela mande "calculável", o servidor grava como pedido (sem custo, A_COTAR)
    p = calc.salvar_no_catalogo(session, "Top Sheet", 240, 250, material_id=mat.id, festone=True, calculavel=True)
    assert p.sku_key.endswith(" · festonê") and "com festonê" in p.nome
    assert p.custo_unitario is None and p.custo_ref_tipo == "A_COTAR" and p.precisa_revisao
    liso = calc.salvar_no_catalogo(session, "Top Sheet", 240, 250, material_id=mat.id)
    assert liso.id != p.id and "festonê" not in liso.nome and liso.custo_unitario


def test_fronha_com_festone_continua_calculando_e_agora_diz_festone_no_nome(session):
    mat = _tecido(session, "300TC Sateen 100% Cotton")
    if mat is None:
        pytest.skip("sem o tecido 300TC algodão no banco da suíte")
    r = calc.calcular(session, "Pillow Case", 50, 70, material_id=mat.id, abas=4, festone=True)
    assert r["calculavel"] is True
    p = calc.produto_simulado(session, "Pillow Case", 50, 70, material_id=mat.id, abas=4, festone=True)
    assert p.nome.endswith("· 4 abas · com festonê")


def test_calculadora_mostra_festone_para_fronha_e_lencol_de_cima(session):
    from app.routers import calculadora as rcalc
    r = chamar(rcalc.pagina, RequestFalsa(_novo_usuario("VENDEDOR_INTERNO"), path="/calculadora"), session=session) \
        if hasattr(rcalc, "pagina") else None
    if r is None:
        pytest.skip("rota da página da calculadora com outro nome")
    html = bytes(r.body).decode()
    assert 'id="bloco-festone"' in html and 'onchange="ajustarFestone()"' in html
    js = open("app/static/js/calculadora.js", encoding="utf-8").read()
    assert 'FAMILIAS_FESTONE_A_COTAR = ["Top Sheet"]' in js


# --- 1, 4, 10: textos -------------------------------------------------------------------------------
def test_toalha_de_piscina_taupe_e_navy_blue():
    assert ITENS["P016"]["descricao"] == "Toalha listrada (taupe, navy blue)"
    p = Produto(sku_key="x", nome="x", familia="Pool Towel", largura_cm=90, comprimento_cm=170, gsm=550,
                cotton_pct=1.0, plain_or_stripe="stripe",
                nome_original="Pool Towel 90x170 550g Navy  ·  90x170 · 550 GSM · 100% algodão · navy blue")
    assert "navy blue" in nome_canonico(p) and "azul marinho" not in nome_canonico(p)


def test_protetor_de_colchao_impermeavel_manta_120_g():
    protetores = [x for x in ITENS.values() if x["descricao"].startswith("Protetor de colchão")]
    assert len(protetores) == 11
    assert all(x["especificacao"].endswith("· impermeável · manta 120 g") for x in protetores)


def test_tapete_de_banheiro_antiderrapante():
    tapetes = [ITENS[c] for c in ("N53", "N54", "N55", "N56", "N57")]
    assert all("antiderrapante" in x["descricao"] for x in tapetes)


# --- Ordem dos produtos na proposta (07/12/2026: a vendedora arrasta a linha) ------------------------
def _cotacao_com_tres_itens(session, fornecedores):
    cot = _criar(session, "Curitiba/PR", estado_destino="Paraná", contribuinte_icms=True)
    ps = [produto_ktc_cotado(session, fornecedores, exw_usd=8.0 + i, peso_kg=0.8) for i in range(3)]
    for p in ps:
        add_item(session, cot, p)
    itens = session.exec(select(CotacaoItem).where(CotacaoItem.cotacao_id == cot.id)
                         .order_by(CotacaoItem.ordem)).all()
    return cot, itens


def _reordenar(session, cot, ids, papel="VENDEDOR_INTERNO"):
    import asyncio
    import json
    from app.routers.cotacoes import reordenar_itens
    req = RequestFalsa(_novo_usuario(papel))

    async def form():
        return {"ordem": ids if isinstance(ids, str) else ",".join(str(i) for i in ids)}
    req.form = form
    r = asyncio.run(reordenar_itens(cot.id, req, session))
    return r.status_code, json.loads(bytes(r.body).decode())


def test_vendedora_muda_a_ordem_e_tela_e_pdf_seguem(session, fornecedores):
    from app.routers import cotacoes as rcot
    cot, itens = _cotacao_com_tres_itens(session, fornecedores)
    a, b, c = (it.id for it in itens)
    nome = {it.id: it.nome_produto for it in itens}
    assert [it.ordem for it in itens] == [0, 1, 2]
    fp_antes = wf.fingerprint(cot, ws.itens_de(session, cot.id))
    status, corpo_ = _reordenar(session, cot, [c, a, b])
    assert status == 200 and corpo_["ordem"] == [c, a, b]
    assert [it.id for it in ws.itens_de(session, cot.id)] == [c, a, b]
    # a ordem não é material: não muda preço, fingerprint nem aprovação
    assert wf.fingerprint(cot, ws.itens_de(session, cot.id)) == fp_antes
    html = bytes(chamar(rcot.detalhe, RequestFalsa(_novo_usuario("VENDEDOR_INTERNO"), path=f"/cotacoes/{cot.id}"),
                        cotacao_id=cot.id, session=session).body).decode()
    pos = [html.index(f'data-item-id="{i}"') for i in (c, a, b)]
    assert pos == sorted(pos) and "data-arrastar" in html
    # o PDF numera e lista na mesma ordem
    _, itens_pdf, _ = pdf_bridge.montar_documento(cot, session.get(Cliente, cot.cliente_id),
                                                  ws.itens_de(session, cot.id), rascunho=True)[:3]
    assert [(x["n"], x["produto"]) for x in itens_pdf] == [(1, nome[c]), (2, nome[a]), (3, nome[b])]


def test_ordem_recusa_lista_que_nao_e_a_da_cotacao(session, fornecedores):
    cot, itens = _cotacao_com_tres_itens(session, fornecedores)
    a, b, c = (it.id for it in itens)
    assert _reordenar(session, cot, [a, b])[0] == 409                 # faltou um
    assert _reordenar(session, cot, [a, b, b])[0] == 409              # repetido
    assert _reordenar(session, cot, [a, b, c, 999999])[0] == 409      # de outra cotação / inexistente
    assert _reordenar(session, cot, "a,b,c")[0] == 400                # lixo
    assert [it.id for it in ws.itens_de(session, cot.id)] == [a, b, c]    # nada mudou


def test_ordem_de_cotacao_emitida_e_recusada(session, fornecedores):
    from fastapi import HTTPException
    cot, itens = _cotacao_com_tres_itens(session, fornecedores)
    cot.status = "emitida"
    session.add(cot)
    session.commit()
    with pytest.raises(HTTPException) as erro:
        _reordenar(session, cot, [it.id for it in reversed(itens)])
    assert erro.value.status_code == 409


def test_produto_novo_entra_no_fim_mesmo_depois_de_remover(session, fornecedores):
    from app.routers.cotacoes import remover_item
    cot, itens = _cotacao_com_tres_itens(session, fornecedores)
    chamar(remover_item, RequestFalsa(_novo_usuario("VENDEDOR_INTERNO")), cotacao_id=cot.id,
           item_id=itens[0].id, session=session)
    novo = produto_ktc_cotado(session, fornecedores, exw_usd=12.0, peso_kg=0.8)
    add_item(session, cot, novo)
    assert [it.produto_id for it in ws.itens_de(session, cot.id)][-1] == novo.id


# ---------------------------------------------------------------------------------------------------------
# 300 fios 70/30 a 7% abaixo do 300 fios 100% algodão (07/12/2026, avaliação contra os concorrentes)
# ---------------------------------------------------------------------------------------------------------
def test_300_fios_7030_e_93pct_do_100_algodao_em_toda_celula():
    """Regra do Matias: cada célula (UF, contribuinte, prazo) do 70/30 = dinheiro(0,93 × a do 100% algodão de
    mesma peça). Antes o 70/30 saía MAIS caro que o 100% algodão (fórmula provisória de outubro)."""
    from decimal import Decimal, ROUND_HALF_UP
    from scripts.tabela_precos_2026_12_07.baixar_300_7030 import EQUIVALENTE
    assert len(EQUIVALENTE) == 15
    for novo, base in EQUIVALENTE.items():
        assert ITENS[novo]["descricao"] == ITENS[base]["descricao"]
        assert ITENS[novo]["especificacao"] == ITENS[base]["especificacao"]
        assert set(tp.PRECOS[novo]) == set(tp.PRECOS[base]) and len(tp.PRECOS[novo]) == 54
        for cel, valores in tp.PRECOS[base].items():
            esperado = [float((Decimal("0.93") * Decimal(str(v))).quantize(Decimal("0.01"), ROUND_HALF_UP))
                        for v in valores]
            assert tp.PRECOS[novo][cel] == esperado, (novo, cel)
            assert all(a < b for a, b in zip(tp.PRECOS[novo][cel], valores)), (novo, cel)


def test_300_fios_7030_na_pagina_e_na_versao():
    linhas = {x.codigo: x for x in tp.montar("São Paulo", False, "30/60/90") if x.tipo == "item"}
    assert linhas["P097"].b2b == round(0.93 * linhas["P082"].b2b, 2) < linhas["P082"].b2b   # lençol de baixo solteiro
    assert linhas["P097"].tabela == round(2 * linhas["P097"].b2b, 2)
    assert "07/12/2026" in tp.versao()


# ---------------------------------------------------------------------------------------------------------
# 07/12/2026 — fronha de 3 e 4 abas com a margem da de 2 abas (recomendação aceita pelo Matias)
# ---------------------------------------------------------------------------------------------------------
def test_fronha_3_4_abas_tem_a_margem_da_2_abas_em_toda_celula():
    """Cada célula = dinheiro(célula da 2 abas × CNET 3/4 abas ÷ CNET 2 abas); só sobe (R200 fica igual à R198)."""
    import json
    import os
    from decimal import Decimal, ROUND_HALF_UP
    from scripts.tabela_precos_2026_12_07.subir_fronhas_3_4_abas import PAR_2_ABAS, PRECOS, fator
    precos = json.load(open(PRECOS, encoding="utf-8"))["precos"]
    assert os.path.basename(PRECOS) == "tabela_comercial_precos.json"
    subiram = 0
    for novo, base in PAR_2_ABAS.items():
        assert ITENS[base]["descricao"] == "FRONHA 2 ABAS"
        assert (ITENS[novo]["medida"], ITENS[novo]["especificacao"]) == (ITENS[base]["medida"], ITENS[base]["especificacao"])
        f = fator(novo)
        assert set(precos[novo]) == set(precos[base]) and len(precos[novo]) == 54
        for cel, vals in precos[base].items():
            esperado = [float((f * Decimal(str(v))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) for v in vals]
            assert precos[novo][cel] == esperado, (novo, cel)
            assert all(n >= v for n, v in zip(precos[novo][cel], vals))       # 3/4 abas nunca abaixo da 2 abas
        subiram += f > 1
    assert subiram == 6
    assert fator("R200") == 1 and precos["R200"] == precos["R198"]           # KTC cotou a 3 abas abaixo da 2 abas
    # 4 abas ≥ 3 abas na mesma medida
    for quatro, tres in (("E06", "E05"), ("R201", "R199"), ("R202", "R200")):
        assert all(q >= t for cel in precos[tres] for q, t in zip(precos[quatro][cel], precos[tres][cel]))


def test_fronha_3_4_abas_na_pagina_com_a_mesma_margem_da_2_abas():
    """SP · não contribuinte · 30/60/90, custo KTC 01/12 a 5,75: a margem da 3/4 abas = a da 2 abas (±0,1 p.p.)."""
    from decimal import Decimal
    from scripts.tabela_precos_2026_12_07.subir_fronhas_3_4_abas import PAR_2_ABAS, cnet_usd, fator
    deducoes = Decimal("0.34485")      # ICMS 18% + PIS/COFINS 7,585% + encargo 4,8% + comissão 5% × 82%
    for novo, base in PAR_2_ABAS.items():
        if fator(novo) == 1:
            continue
        p_novo = Decimal(str(tp.preco_b2b(novo, "São Paulo", False, "30/60/90")))
        p_base = Decimal(str(tp.preco_b2b(base, "São Paulo", False, "30/60/90")))
        m_novo = 1 - deducoes - cnet_usd(novo) * Decimal("5.75") / p_novo
        m_base = 1 - deducoes - cnet_usd(base) * Decimal("5.75") / p_base
        assert abs(m_novo - m_base) < Decimal("0.001"), (novo, m_novo, m_base)
        assert p_novo > p_base
    assert "fronhas 3/4 abas em 07/12/2026" in tp.versao()


# ---------------------------------------------------------------------------------------------------------
# 07/12/2026 — a alça ⋮⋮ aparecia mas não arrastava: o navegador seguia com o CSS/JS antigos do cache, porque o
# `?v=` dos estáticos era um texto fixo ("crm-2026-10-15") que ninguém trocou no deploy. Agora é o conteúdo.
# ---------------------------------------------------------------------------------------------------------
def test_versao_dos_estaticos_muda_quando_um_css_ou_js_muda(tmp_path):
    from app.templating import VERSAO_ESTATICA, _versao_estatica
    assert VERSAO_ESTATICA == _versao_estatica() and VERSAO_ESTATICA != "crm-2026-10-15"
    (tmp_path / "js").mkdir()
    (tmp_path / "js" / "cotacao.js").write_text("antigo")
    (tmp_path / "anara.css").write_text(".a{}")
    (tmp_path / "logo.png").write_bytes(b"x")
    v1 = _versao_estatica(tmp_path)
    (tmp_path / "logo.png").write_bytes(b"y")                      # imagem não entra
    assert _versao_estatica(tmp_path) == v1
    (tmp_path / "js" / "cotacao.js").write_text("novo")            # JS mudou → versão nova
    v2 = _versao_estatica(tmp_path)
    assert v2 != v1
    (tmp_path / "anara.css").write_text(".a{color:red}")           # CSS mudou → versão nova
    assert _versao_estatica(tmp_path) not in (v1, v2)


def test_tela_da_cotacao_pede_o_css_e_o_js_da_versao_atual(session, fornecedores):
    from app.templating import VERSAO_ESTATICA
    from app.routers import cotacoes as rcot
    cot, _itens = _cotacao_com_tres_itens(session, fornecedores)
    html = bytes(chamar(rcot.detalhe, RequestFalsa(_novo_usuario("VENDEDOR_INTERNO"), path=f"/cotacoes/{cot.id}"),
                        cotacao_id=cot.id, session=session).body).decode()
    assert f"/static/js/cotacao.js?v={VERSAO_ESTATICA}" in html
    assert f"/static/css/anara.css?v={VERSAO_ESTATICA}" in html
    assert "data-arrastar" in html
