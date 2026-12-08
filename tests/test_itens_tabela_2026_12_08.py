"""Itens da Tabela de preços pedidos pela Silvana em 08/12/2026 (preços do Marcelo/Daune e cotação KTC 24/11).

Daune (preço de fábrica BRUTO → CNET pelos créditos → margem-alvo da Daune; não depende do câmbio):
travesseiro 100% penas 50x70 (N89) e 50x90 (N90), protetor de colchão com slip 1,40x2,00 (N49, antes "sob
consulta") e pillow top 1,43x2,03 — 90% penas e 10% plumas (N91) e 100% fibras de poliéster (N92).
KTC (QUOTATION ANARA24112026, família Blanket, câmbio 5,75 — escolha do Matias em 08/12): colcha waffle 360 g/m²
(N93–N95), colcha basket weave 400 g/m² (N96–N98) e manta térmica 400 g/m² 1,85x2,30 (N99) e 1,60x2,30 (N100).

Margem da Daune em produção: **8%** com comissão fixa de 5% ("Daune — B2B 8% · comissão fixa 5% · 13/10/2026",
`scripts/publicar_rev4_2026_10_15/passo1_catalogo.py`), a mesma com que o resto da Daune na tabela foi formado.
O seed da suíte ainda traz a regra de 13% da política de 21/09; para conferir a paridade, o teste cria a regra de 8%
com escopo de SKU (só as chaves de formação, com sufixo), sem tocar na regra do fornecedor que os outros testes usam.

Preço fixo gravado por `scripts/tabela_precos_2026_12_08/` (calculado pelo sistema numa cópia do banco). Aqui:
o motor, montando o produto pelas MESMAS funções do cadastro, forma exatamente o preço publicado; o layout;
e o cadastro no catálogo (Admin → Itens da Tabela de preços no catálogo), idempotente.
"""
from datetime import date

import pytest
from sqlmodel import select

from app import admin_service as adm
from app import catalogo_tabela as ct
from app import config_service as cfg
from app import politica_comercial as pol
from app import pricing_service as ps
from app import tabela_comercial as tc
from app import tabela_precos as tp
from app.models import AuditLog, CustoReferencia, Produto
from app.routers.calculadora import _cenario_do_form
from app.tabela_comercial_layout import LINHAS, VERSAO
from conftest import _novo_usuario

DAUNE = ["N89", "N90", "N49", "N91", "N92"]
COLCHAS = [f"N{n}" for n in range(93, 101)]
CODIGOS = DAUNE + COLCHAS
ITENS = {x["codigo"]: x for x in LINHAS if x["tipo"] == "item"}
SUFIXO = " · formação do preço fixo"          # fora da tabela: o motor forma pela margem, não devolve o publicado
CENARIOS = [("São Paulo", "nao", "30"), ("Bahia", "sim", "30/60/90"), ("Rio de Janeiro", "nao", "À VISTA"),
            ("Amazonas", "sim", "30/60/90/120/150"), ("Alagoas", "nao", "30/60"), ("Rio Grande do Sul", "sim", "30")]


def _dados():
    return ct.carregar_2026_12_08()


def _todos(dados):
    return [(it, dados["daune"], ct.produto_novo_daune) for it in dados["daune"]["itens"]] + \
           [(it, dados["ktc"], ct.produto_novo_colcha) for it in dados["ktc"]["itens"]]


# --- dados, códigos e preço publicado ---------------------------------------------------------------------
def test_dados_codigos_e_preco_publicado_dos_13_itens():
    dados = _dados()
    assert [i["codigo"] for i in dados["daune"]["itens"]] == DAUNE
    assert [i["codigo"] for i in dados["ktc"]["itens"]] == COLCHAS
    assert dados["ktc"]["documento"] == "QUOTATION ANARA24112026" and dados["ktc"]["cambio_da_tabela"] == 5.75
    assert {i["sku_key"]: i["codigo"] for i, _, _ in _todos(dados)} == tc.SKUS_ITENS_2026_12_08
    assert all(tc.SKUS[k] == c for k, c in tc.SKUS_ITENS_2026_12_08.items())     # entram na busca da cotação
    for cod in CODIGOS:
        celulas = tp.PRECOS[cod]
        assert set(celulas) == set(tp.PRECOS["N40"]) and len(celulas) == 54
        assert all(len(v) == 6 and all(x > 0 for x in v) for v in celulas.values())
    assert "itens da Silvana em 08/12/2026" in VERSAO and tp.VERSAO == VERSAO
    # SP · não contribuinte · 30 dias — os números que foram para a Silvana
    sp = {c: tp.preco_b2b(c, "São Paulo", False, "30") for c in CODIGOS}
    assert sp == {"N89": 72.15, "N90": 97.40, "N49": 201.19, "N91": 872.85, "N92": 607.68,
                  "N93": 216.84, "N94": 271.51, "N95": 315.26, "N96": 237.23, "N97": 297.38, "N98": 345.55,
                  "N99": 192.20, "N100": 168.73}


def test_preco_novo_fica_entre_os_vizinhos_em_toda_celula():
    pares = [("N40", "N49"), ("N49", "P065"),          # protetor com slip: 1,00x2,00 < 1,40x2,00 < 1,58x1,98
             ("N41", "N91"), ("N91", "N42"),          # pillow top 90/10: 1,38x1,88 < 1,43x2,03 < 1,58x1,98
             ("N45", "N92"), ("N92", "N46"),          # pillow top fibra
             ("N89", "N90"), ("N93", "N94"), ("N94", "N95"), ("N96", "N97"), ("N97", "N98"),
             ("N93", "N96"), ("N94", "N97"), ("N95", "N98"),     # basket weave 400 > waffle 360 na mesma medida
             ("N100", "N99")]
    for menor, maior in pares:
        for cel, v in tp.PRECOS[menor].items():
            assert all(a < b for a, b in zip(v, tp.PRECOS[maior][cel])), (menor, maior, cel)


# --- layout ------------------------------------------------------------------------------------------------
def _secoes_de(codigo):
    n1 = n2 = None
    for x in LINHAS:
        if x["tipo"] == "secao":
            if x["nivel"] == 1:
                n1, n2 = x["texto"], None
            else:
                n2 = x["texto"]
        elif x["codigo"] == codigo:
            return n1, n2


def test_layout_das_linhas_novas():
    codigos = [x["codigo"] for x in LINHAS if x["tipo"] == "item"]
    assert len(codigos) == len(set(codigos)) == 238
    assert not ITENS["N49"]["sob_consulta"] and ITENS["N49"]["medida"] == "1,40x2,00"
    i = codigos.index("P022")
    assert codigos[i + 1:i + 3] == ["N89", "N90"]
    assert [ITENS[c]["medida"] for c in ("N89", "N90")] == ["50x70", "50x90"]
    assert codigos[codigos.index("N41") + 1:codigos.index("N41") + 3] == ["N91", "N42"]
    assert codigos[codigos.index("N45") + 1:codigos.index("N45") + 3] == ["N92", "N46"]
    assert ITENS["N91"]["medida"] == ITENS["N92"]["medida"] == "1,43x2,03"
    assert "90% penas e 10% plumas" in ITENS["N91"]["especificacao"]
    assert "100% fibras de poliéster" in ITENS["N92"]["especificacao"]
    # COLCHAS: seção própria, logo antes de MANTAS
    nivel1 = [x["texto"] for x in LINHAS if x["tipo"] == "secao" and x["nivel"] == 1]
    assert nivel1[nivel1.index("COLCHAS") + 1] == "MANTAS"
    i = codigos.index("N93")
    assert codigos[i:i + 8] == ["N93", "N94", "N95", "N96", "N97", "N98", "N100", "N99"]
    assert {_secoes_de(c) for c in ("N93", "N94", "N95")} == {("COLCHAS", "Waffle 360 g/m² · 100% algodão")}
    assert {_secoes_de(c) for c in ("N96", "N97", "N98")} == {("COLCHAS", "Basket weave 400 g/m² · 100% algodão")}
    assert {_secoes_de(c) for c in ("N99", "N100")} == {("COLCHAS", "Manta térmica 400 g/m² · 100% algodão")}
    assert [ITENS[c]["medida"] for c in COLCHAS] == ["1,80x2,45", "2,30x2,45", "2,70x2,45"] * 2 + \
                                                     ["1,85x2,30", "1,60x2,30"]
    # 08/12 (Matias): nome de tamanho na descrição — 1,40/1,43 = Double; colcha 2,30 = Double/Queen (como a KTC);
    # travesseiro e manta térmica sem nome de tamanho, como os outros da tabela. A medida fica na coluna do lado.
    assert {c: ITENS[c]["descricao"] for c in CODIGOS} == {
        "N89": "Travesseiro", "N90": "Travesseiro", "N49": "Protetor de colchão Double",
        "N91": "Pillow Top Double", "N92": "Pillow Top Double",
        "N93": "Colcha waffle Single", "N94": "Colcha waffle Double/Queen", "N95": "Colcha waffle King",
        "N96": "Colcha basket weave Single", "N97": "Colcha basket weave Double/Queen", "N98": "Colcha basket weave King",
        "N99": "Manta térmica", "N100": "Manta térmica"}
    assert all(ITENS[c]["medida"] for c in CODIGOS)


# --- o motor forma o preço publicado ----------------------------------------------------------------------
@pytest.fixture
def cambio(session):
    """Câmbio da formação das colchas (5,75), devolvido ao valor da suíte no fim."""
    antes = cfg.premissa(session, "fx_usd_brl").valor_num

    def definir(fx):
        cfg.definir(session, "fx_usd_brl", valor_num=fx, fonte=f"teste: formação do preço fixo a {fx}")
    yield definir
    definir(antes)


@pytest.fixture
def daune_a_8(session):
    """A regra Daune de produção (8%, comissão fixa 5%) com escopo das chaves de formação dos itens Daune."""
    from app.models import MargemRegra
    dono = _novo_usuario("OWNER")
    dono.can_manage_economics = True
    for it in _dados()["daune"]["itens"]:
        chave = it["sku_key"] + SUFIXO
        vig = session.exec(select(MargemRegra).where(MargemRegra.sku_key == chave, MargemRegra.ativo == True,  # noqa: E712
                                                     MargemRegra.valid_to == None)).all()  # noqa: E711
        if any(abs(r.margem_pct - 0.08) < 1e-9 and r.comissao_fixa for r in vig):
            continue
        kw = dict(margem_pct=0.08, nome="teste 08/12 — Daune B2B 8% · comissão fixa 5% (= produção 13/10/2026)",
                  sku_key=chave, prioridade=1, fonte="teste", vigente_a_partir_de=date.today(),
                  comissao_formacao_pct=0.05, comissao_fixa=True)
        regra = adm.aplicar_margem(session, adm.preview_margem(session, **kw), ator=dono, **kw)
        regra.politica = pol.ROTULO_2026_09_21
        session.add(regra)
        session.commit()


@pytest.mark.parametrize("estado,contrib,prazo", CENARIOS)
def test_motor_pela_margem_da_exatamente_o_preco_publicado(session, cambio, daune_a_8, estado, contrib, prazo):
    """Mesmas funções do cadastro + sufixo na chave (fora da tabela) → B2B pela margem-alvo = célula publicada."""
    cambio(5.75)
    dados = _dados()
    cen = _cenario_do_form(session, {"estado_destino": estado, "contribuinte": contrib, "condicao_pagamento": prazo})
    for it, grupo, montar in _todos(dados):
        p = montar(session, it, grupo)
        p.sku_key += SUFIXO
        assert tc.codigo_do_produto(p) is None
        b = ps.memoria_do_preco(session, p, cen)["b2b"]
        assert b["origem_b2b"] != "TABELA_DE_PRECOS"
        assert b["preco_b2b"] == tp.preco_b2b(it["codigo"], estado, contrib == "sim", prazo), (it["codigo"], b)


def test_daune_nao_depende_do_cambio_e_colcha_depende(session, cambio, daune_a_8):
    dados = _dados()
    cen = _cenario_do_form(session, {"estado_destino": "São Paulo", "contribuinte": "nao", "condicao_pagamento": "30"})

    def b2b(it, grupo, montar):
        p = montar(session, it, grupo)
        p.sku_key += SUFIXO
        return ps.memoria_do_preco(session, p, cen)["b2b"]["preco_b2b"]
    cambio(5.75)
    a575 = {it["codigo"]: b2b(it, g, m) for it, g, m in _todos(dados)}
    cambio(5.19)
    a519 = {it["codigo"]: b2b(it, g, m) for it, g, m in _todos(dados)}
    assert all(a575[c] == a519[c] for c in DAUNE)
    assert all(a575[c] > a519[c] for c in COLCHAS)
    assert all(a575[c] == tp.preco_b2b(c, "São Paulo", False, "30") for c in CODIGOS)


def test_colcha_tem_peso_estimado_e_margem_da_familia_blanket(session, daune_a_8):
    dados = _dados()
    for it in dados["ktc"]["itens"]:
        p = ct.produto_novo_colcha(session, it, dados["ktc"])
        assert p.familia == "Blanket" and p.cost_method == "KTC_QUOTED" and p.exw_cotado_usd == it["exw_usd"]
        assert p.peso_kg and p.peso_kg > 0                                   # régua: área × g/m²
        assert float(ps.margem_padrao(session, p).margem_pct) == pytest.approx(0.19)
        custo, mem = ps.custo_para_precificar(session, p)
        assert not mem.get("premissas_faltantes")
        assert ps.status_do_produto(session, p, custo, mem) == "ESTIMADO"    # KTC não informou o peso
    for it in dados["daune"]["itens"]:
        p = ct.produto_novo_daune(session, it, dados["daune"])
        assert abs(p.custo_unitario - it["custo_bruto"] * 0.88 * 0.9075) < 1e-6    # bruto → CNET (ICMS 12% + 9,25%)
        p.sku_key += SUFIXO
        m = ps.margem_padrao(session, p)
        assert float(m.margem_pct) == pytest.approx(0.08) and m.comissao_fixa


# --- cadastro no catálogo ---------------------------------------------------------------------------------
def test_cadastro_cria_os_13_com_o_custo_registrado_e_o_preco_da_tabela(session):
    dono = _novo_usuario("OWNER")
    dados = _dados()
    chaves = list(tc.SKUS_ITENS_2026_12_08)
    antes = session.exec(select(Produto).where(Produto.sku_key.in_(chaves))).all()
    previa = {l.codigo: l for l in ct.previa(session)}
    assert all(previa[c].ok for c in CODIGOS), [previa[c] for c in CODIGOS if not previa[c].ok]
    assert session.exec(select(Produto).where(Produto.sku_key.in_(chaves))).all() == antes   # prévia não grava

    criados = ct.cadastrar(session, dono)["criados"]
    if not antes:
        assert set(CODIGOS) <= set(criados)
    produtos = {p.sku_key: p for p in session.exec(select(Produto).where(Produto.sku_key.in_(chaves))).all()}
    assert len(produtos) == 13
    cen = _cenario_do_form(session, {"estado_destino": "Bahia", "contribuinte": "sim", "condicao_pagamento": "30/60"})
    for it, grupo, _ in _todos(dados):
        p = produtos[it["sku_key"]]
        assert p.ativo and tc.codigo_do_produto(p) == it["codigo"] and p.nome == it["nome"]
        # proposta: nome com o tamanho (Double, Single…) e a medida; a especificação do lado começa pela medida
        medida = f"{it['largura_cm']}x{it['comprimento_cm']}"
        assert f" {medida} · " in p.nome and p.especificacao.startswith(medida + " · ")
        tamanho = ITENS[it["codigo"]]["descricao"].split()[-1]
        if tamanho in ("Single", "Double", "Double/Queen", "King"):
            assert f" {tamanho} {medida} · " in p.nome, p.nome
        ref = session.exec(select(CustoReferencia).where(CustoReferencia.produto_id == p.id)).all()
        assert len(ref) == 1
        if grupo is dados["daune"]:
            assert p.cost_method == "DAUNE_DIRECT"
            assert ref[0].valor_bruto == it["custo_bruto"] and ref[0].documento == it["documento"]
            assert abs(p.custo_unitario - it["custo_bruto"] * 0.88 * 0.9075) < 1e-6
        else:
            assert p.cost_method == "KTC_QUOTED" and p.exw_cotado_usd == it["exw_usd"]
            assert ref[0].documento == "QUOTATION ANARA24112026"
        b = ps.memoria_do_preco(session, p, cen)["b2b"]
        assert b["origem_b2b"] == "TABELA_DE_PRECOS"
        assert b["preco_b2b"] == tp.preco_b2b(it["codigo"], "Bahia", True, "30/60")
    assert len(session.exec(select(AuditLog).where(AuditLog.origem == ct.ORIGEM_2026_12_08,
                                                   AuditLog.acao == "CRIAR_PRODUTO")).all()) >= 13
    assert ct.cadastrar(session, dono)["criados"] == []                  # idempotente
