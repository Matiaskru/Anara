"""Tabela de preços dentro do sistema (10/11/2026).

Pedido do Matias: "tem que ser exatamente os produtos dessa tabela, nada mais nada menos" — as 191 linhas da
Tabela comercial REV5, na ordem da planilha, com os 10 "sob consulta" — mais os itens da cotação KTC 20/10:
tapetes ("até o tapete também") e 600 fios ("incluo os 600 fios na tabela? pode"). O preço é FIXO, o publicado ("a regra agora é manter o preço, não a margem"): câmbio
ou custo novos não mexem na página. A vendedora não vê economia.
"""
import openpyxl
import pytest

from app import config_service as cfg
from app import tabela_precos as tp
from app.dinheiro import D, para_float
from app.permissoes import PrecisaLogin
from app.pricing_engine import preco_por_desconto
from app.routers.tabela_precos import pagina
from app.tabela_comercial_layout import LINHAS
from conftest import RequestFalsa, _novo_usuario
from tests.crisis.conftest import chamar

ITENS = [x for x in LINHAS if x["tipo"] == "item"]
TAPETES = ["N53", "N54", "N55", "N56", "N57"]
LENCOIS_600 = [f"N{n}" for n in range(58, 73)]
FRONHAS_600 = [f"N{n}" for n in range(73, 81)]
# 08/12/2026: N49 (protetor com slip 1,40x2,00) ganhou preço — Marcelo/Daune, pedido da Silvana
SOB_CONSULTA = {"R029", "R030", "R031", "P042", "P043", "P044", "P045", "P046"}
# 07/12/2026: a capa de almofada de tricô (N52, "a definir") virou 8 itens com preço (orçamento Decor 191026)
ALMOFADAS = [f"N{n}" for n in range(81, 89)]
# 08/12/2026 (pedido da Silvana): travesseiro 100% penas, pillow top 1,43x2,03 (Daune) e colchas/mantas térmicas (KTC)
ITENS_2026_12_08 = [f"N{n}" for n in range(89, 101)]
PALAVRAS_ECONOMICAS = ("custo", "cnet", "exw", "margem", "lucro", "markup", "câmbio", "memória")
REV5 = "/Users/matiaskrueder/Downloads/Tabela comercial Anara 2026 - 15-10 REV5.xlsx"


def _html(session, usuario, **params):
    r = chamar(pagina, RequestFalsa(usuario, path="/tabela-precos"), session=session, **params)
    return bytes(r.body).decode()


def _linha(codigo, *cenario):
    return next(x for x in tp.montar(*cenario) if x.codigo == codigo)


def _secao_de(codigo):
    secao = None
    for x in LINHAS:
        if x["tipo"] == "secao":
            secao = x
        elif x["codigo"] == codigo:
            return secao


def test_linhas_sao_a_rev5_mais_os_itens_da_cotacao_ktc_20_10():
    codigos = [x["codigo"] for x in ITENS]
    assert len(codigos) == 191 + 28 - 1 + 8 + len(ITENS_2026_12_08) and len(set(codigos)) == len(codigos)
    assert codigos[:3] == ["P001", "P002", "P003"] and codigos[-13:] == ALMOFADAS + TAPETES
    assert "N52" not in codigos
    # 600 fios: lençóis/capas logo antes da 400 fios; fronhas no fim das fronhas Classic
    i = codigos.index("N58")
    assert codigos[i:i + 16] == LENCOIS_600 + ["P069"]
    i = codigos.index("N73")
    assert codigos[i - 1] == "R208" and codigos[i:i + 9] == FRONHAS_600 + ["P149"]
    assert {_secao_de(c)["texto"] for c in LENCOIS_600 + FRONHAS_600} == {"600 fios 100% algodão"}
    assert {x["codigo"] for x in ITENS if x["sob_consulta"]} == SOB_CONSULTA
    assert [x["texto"] for x in LINHAS if x["tipo"] == "secao"][-1] == "TAPETES DE BANHEIRO"
    # todo item com preço tem preço fixo publicado
    assert all(x["codigo"] in tp.PRECOS for x in ITENS if not x["sob_consulta"])
    assert len(tp.ESTADOS) == 27 and tp.PRAZOS[1] == "30"


def test_vendedora_ve_todos_os_codigos_na_ordem_e_nenhuma_economia(session):
    html = _html(session, _novo_usuario("VENDEDOR_INTERNO"))
    posicoes = [html.find(f'<td class="codigo">{x["codigo"]}</td>') for x in ITENS]
    assert -1 not in posicoes and posicoes == sorted(posicoes)
    assert html.count('<tr class="item">') == 238
    assert html.count("Preço sob consulta") == 8 and "Sem preço neste cenário" not in html
    texto = html.lower()
    assert not [p for p in PALAVRAS_ECONOMICAS if p in texto]


@pytest.mark.parametrize("codigo,estado,contrib,prazo,b2b", [
    ("P001", "São Paulo", False, "30", 72.73),          # toalha de banho Cairo
    ("P112", "São Paulo", False, "30", 128.99),         # lençol de baixo 250 70/30
    ("N55", "São Paulo", False, "30", 208.63),          # tapete 0,61x0,91 (a Ines passou 193,98 ao cliente, na rev. 5)
    ("N56", "São Paulo", False, "30", 315.01),          # tapete 0,69x1,22
    ("N58", "São Paulo", False, "30", 182.58),          # lençol de cima 600 fios single (rev. 5: 169,76)
    ("N80", "São Paulo", False, "30", 64.21),           # fronha 600 fios 4 abas 50x90
])
def test_preco_fixo_publicado(codigo, estado, contrib, prazo, b2b):
    linha = _linha(codigo, estado, contrib, prazo)
    tabela = D(b2b) * 2
    assert linha.situacao == "PRECO" and linha.b2b == b2b and linha.tabela == para_float(tabela)
    assert linha.escada == [para_float(preco_por_desconto(tabela, D(d))) for d in ("0.10", "0.20", "0.30", "0.40")]


def test_cada_celula_bate_com_a_planilha():
    """B2B, tabela e escada de toda célula da BASE da REV5 (27 UFs × contribuinte × 6 prazos).

    Exceção deliberada: o 300 fios 70/30 (P096–P110) foi revisto em 07/12/2026 para 93% do 300 100% algodão
    (`scripts/tabela_precos_2026_12_07/baixar_300_7030.py`); a regra nova é conferida célula a célula em
    `tests/test_pedidos_2026_12_07.py::test_300_fios_7030_e_93pct_do_100_algodao_em_toda_celula`.
    E as fronhas de 3 e 4 abas que subiram no mesmo dia para a margem da de 2 abas (E02, E05, E06, R199, R201, R202;
    `subir_fronhas_3_4_abas.py`; conferidas em `test_fronha_3_4_abas_tem_a_margem_da_2_abas_em_toda_celula`).
    A R200 segue a 2 abas (custo KTC menor) e continua conferida aqui.
    REV6 (15/12/2026): o item KTC é o da planilha REV5 × 1 + 0,70 × (5,75 ÷ 5,19 − 1); Daune, Decor e ELIS, iguais."""
    import os
    from scripts.tabela_precos_2026_12_07.baixar_300_7030 import EQUIVALENTE
    from scripts.tabela_precos_2026_12_07.subir_fronhas_3_4_abas import PAR_2_ABAS, fator
    from scripts.tabela_precos_2026_12_15.aplicar_rev6 import FATOR, NACIONAIS, vezes
    fronhas_revistas = {c for c in PAR_2_ABAS if fator(c) > 1}
    assert len(fronhas_revistas) == 6
    if not os.path.exists(REV5):
        pytest.skip("planilha REV5 não está nesta máquina")
    base = openpyxl.load_workbook(REV5, data_only=True)["BASE"]
    conferidas = revistas = 0
    for r in base.iter_rows(min_row=2, values_only=True):
        if not r[0]:
            continue
        if r[1] in EQUIVALENTE or r[1] in fronhas_revistas:
            revistas += 1
            continue
        for k, prazo in enumerate(tp.PRAZOS):
            bloco = r[4 + 6 * k:10 + 6 * k]
            if not all(isinstance(x, (int, float)) for x in bloco):
                continue
            b2b = tp.preco_b2b(r[1], r[2], r[3] == "SIM", prazo)
            rev5 = [float(x) for x in bloco]
            if r[1] not in NACIONAIS:
                novo = vezes(FATOR, round(rev5[5], 2))
                cheia = D(novo) * 2
                rev5 = [float(cheia), *(float(preco_por_desconto(cheia, D(d))) for d in ("0.10", "0.20", "0.30", "0.40")), novo]
            tabela = D(b2b) * 2
            escada = [float(preco_por_desconto(tabela, D(d))) for d in ("0.10", "0.20", "0.30", "0.40")]
            assert [float(tabela), *escada, b2b] == pytest.approx(rev5, abs=0.001), (r[0], prazo)
            conferidas += 1
    assert revistas == (15 + 6) * 54 and conferidas == 58644 - (15 + 6) * 54 * 6


def test_cambio_novo_nao_mexe_no_preco(session):
    antes = [(x.codigo, x.b2b) for x in tp.montar("São Paulo", False, "30")]
    cfg.definir(session, "fx_usd_brl", valor_num=9.99, fonte="teste: câmbio absurdo")
    try:
        assert [(x.codigo, x.b2b) for x in tp.montar("São Paulo", False, "30")] == antes
    finally:
        cfg.definir(session, "fx_usd_brl", valor_num=5.19, fonte="teste: volta")


def test_sob_consulta_e_cenario_desconhecido(session):
    assert all(_linha(c, "Bahia", True, "30/60/90").situacao == "SOB_CONSULTA" for c in SOB_CONSULTA)
    html = _html(session, _novo_usuario("VENDEDOR_INTERNO"), estado="Narnia", contribuinte="talvez",
                 condicao="CARTAO")
    assert '<option value="São Paulo" selected>' in html
    assert '<option value="nao" selected>' in html
    assert '<option value="30" selected>' in html
    assert 'value="CARTAO"' not in html                 # cartão: consultar o administrativo


def test_sem_login_nao_abre(session):
    with pytest.raises(PrecisaLogin):
        _html(session, None)
