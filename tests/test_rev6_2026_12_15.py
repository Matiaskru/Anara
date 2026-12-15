"""REV6 (15/12/2026): base do dólar 5,19 → 5,75 com a regra do Matias — 70% no preço, 30% na margem."""
from decimal import Decimal

import pytest

from app import tabela_precos as tp
from app.tabela_comercial_layout import LINHAS
from scripts.tabela_precos_2026_12_15 import aplicar_rev6 as rev6


def _sp30(cod):
    return tp.preco_b2b(cod, "São Paulo", False, "30")


def test_fator_e_70_por_cento_do_aumento_do_dolar():
    aumento = Decimal("5.75") / Decimal("5.19") - 1
    assert rev6.FATOR == 1 + Decimal("0.70") * aumento
    assert round(rev6.FATOR, 4) == Decimal("1.0755")


@pytest.mark.parametrize("codigo,rev5,novo", [
    ("P004", 88.50, 95.18), ("P014", 260.78, 280.48), ("P084", 147.71, 158.87), ("P099", 137.37, 147.75),
    ("P115", 146.63, 157.70), ("R197", 37.00, 39.79),
    # não mudam: Daune, Decor, ELIS e a colcha KTC que já nasceu a 5,75
    ("P019", 201.71, 201.71), ("P149", 195.18, 195.18), ("N10", 124.97, 124.97), ("N93", 216.84, 216.84),
])
def test_preco_antes_e_depois(codigo, rev5, novo):
    assert _sp30(codigo) == novo
    assert (novo == rev5) == (codigo in rev6.NACIONAIS | rev6.JA_A_575)


def test_quem_fica_de_fora_e_exatamente_quem_nao_e_ktc_a_519():
    """Pela seção da tabela: comissão fixa = Daune/Decor; mais o cobertor ELIS e as colchas de 08/12."""
    secoes, fixa = [], set()
    for ln in LINHAS:
        if ln["tipo"] == "secao":
            secoes = secoes[:ln["nivel"] - 1] + [ln["texto"]]
        elif any("COMISS" in s.upper() and "FIXA" in s.upper() for s in secoes):
            fixa.add(ln["codigo"])
    com_preco = {c for c, cels in tp.PRECOS.items() if any(v for vs in cels.values() for v in vs)}
    assert fixa & com_preco <= rev6.NACIONAIS
    mudam = com_preco - rev6.NACIONAIS - rev6.JA_A_575
    assert not mudam & fixa and len(mudam) == 143


def test_nao_reajusta_duas_vezes():
    with pytest.raises(SystemExit, match="RECUSADO"):
        rev6.main(aplicar=False)


def test_versao_nao_mostra_cambio_nem_custo():
    assert tp.versao() == "15/12/2026 — rev. 6"
