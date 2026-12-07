"""Fronha de 3 e 4 abas com a MESMA MARGEM da fronha de 2 abas da mesma linha e medida (Matias, 07/12/2026).

Por quê: na REV5 a fronha de 3 e de 4 abas do 250 fios 70/30 (E02, E05, E06) e do 300 fios 100% algodão (R199,
R200, R201, R202) tem exatamente o preço da de 2 abas, mas custa mais na KTC (costura das abas: US$ 1,00 na
fórmula da KTC de 01/12). Com o preço igual, a margem delas ficava de 5% a 12% contra 16% a 20% da de 2 abas
(dólar 5,75, SP, não contribuinte, 30/60/90). Recomendação aceita pelo Matias em 07/12: subir.

Regra: cada célula (UF, contribuinte, prazo) = dinheiro(célula da 2 abas × CNET da 3/4 abas ÷ CNET da 2 abas).
Como ICMS, PIS/COFINS, encargo e comissão são % do preço, multiplicar o preço pela razão dos custos deixa a margem
da 3/4 abas IGUAL à da 2 abas em toda célula. O câmbio se cancela na razão (CNET = US$ × câmbio).
Só sobe: razão ≤ 1 não mexe (R200 — fronha 300 50x90 3 abas — veio da KTC MAIS BARATA que a de 2 abas, 3,44 × 3,52,
provável erro já marcado para confirmar com a KTC; fica com o preço da 2 abas).

CNET em US$ = EXW + peso × frete internacional + outras despesas por peça — o motor de nacionalização
(`pricing_service.custo_net`), com as premissas de produção em 07/12/2026: frete_int_usd_kg 0,516 e
outras_desp_usd_un 0,2487532709 (consolidação KTC 24/06 ÷ 12.300 un.). EXW e peso: resposta da KTC à recotação
(planilha 1-12-2026), como lançados em produção em 07/12/2026 (fronhas com peso da PI).

Idempotente: parte sempre do preço da 2 abas, que este script não toca. Mesmo formato de gravação do gerador.

Uso: python3 scripts/tabela_precos_2026_12_07/subir_fronhas_3_4_abas.py [--aplicar]   (sem --aplicar só mostra)
"""
import json
import os
import re
import sys
from decimal import Decimal, ROUND_HALF_UP

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PRECOS = os.path.join(RAIZ, "app", "tabela_comercial_precos.json")
LAYOUT = os.path.join(RAIZ, "app", "tabela_comercial_layout.py")

VERSAO = "15/10/2026 — rev. 5 · 300 fios 70/30 e fronhas 3/4 abas em 07/12/2026"

FRETE_USD_KG = Decimal("0.516")
OUTRAS_USD_UN = Decimal("0.2487532709")

#: código → (EXW US$, peso kg) — resposta KTC 01/12/2026, como lançado em produção em 07/12/2026
KTC_01_12 = {
    "E01": ("2.77", "0.2"), "E02": ("3.26", "0.2"), "E04": ("3.16", "0.3"), "E05": ("3.68", "0.3"),
    "E06": ("3.89", "0.3"),
    "R197": ("2.81", "0.2"), "R199": ("3.29", "0.2"), "R201": ("3.46", "0.2"),
    "R198": ("3.52", "0.3"), "R200": ("3.44", "0.3"), "R202": ("3.95", "0.3"),
}

#: fronha de 3/4 abas → fronha de 2 abas da mesma linha e medida
PAR_2_ABAS = {
    "E02": "E01",                    # 250 fios 70/30 · 50x70 · 3 abas
    "E05": "E04", "E06": "E04",      # 250 fios 70/30 · 50x90 · 3 e 4 abas
    "R199": "R197", "R201": "R197",  # 300 fios 100% algodão · 50x70 · 3 e 4 abas
    "R200": "R198", "R202": "R198",  # 300 fios 100% algodão · 50x90 · 3 e 4 abas
}


def cnet_usd(codigo: str) -> Decimal:
    exw, peso = (Decimal(x) for x in KTC_01_12[codigo])
    return exw + peso * FRETE_USD_KG + OUTRAS_USD_UN


def fator(codigo: str) -> Decimal:
    """Razão de custo 3/4 abas ÷ 2 abas; 1 quando a 3/4 abas não custa mais (só sobe)."""
    r = cnet_usd(codigo) / cnet_usd(PAR_2_ABAS[codigo])
    return r if r > 1 else Decimal(1)


def dinheiro(x: Decimal) -> float:
    return float(x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def main(aplicar: bool) -> None:
    sys.path.insert(0, RAIZ)
    from app.tabela_comercial_layout import LINHAS
    desc = {ln["codigo"]: ln for ln in LINHAS if ln["tipo"] == "item"}
    for novo, base in PAR_2_ABAS.items():   # mesma linha e medida; a de cima tem 3 ou 4 abas, a base 2
        a, b = desc[novo], desc[base]
        assert (a["medida"], a["especificacao"]) == (b["medida"], b["especificacao"]), (novo, base)
        assert b["descricao"] == "FRONHA 2 ABAS" and a["descricao"] in ("FRONHA 3 ABAS", "FRONHA 4 ABAS"), (novo, base)

    dados = json.load(open(PRECOS, encoding="utf-8"))
    precos = dados["precos"]
    mudou = 0
    for novo, base in PAR_2_ABAS.items():
        assert set(precos[novo]) == set(precos[base]), (novo, base)
        f = fator(novo)
        nova = {cel: [dinheiro(f * Decimal(str(v))) for v in precos[base][cel]] for cel in precos[base]}
        sp = "São Paulo|NÃO"
        print(f"{novo} ({desc[novo]['descricao']} {desc[novo]['medida']} {desc[novo]['especificacao'][:9]}) "
              f"custo ÷ 2 abas {cnet_usd(novo) / cnet_usd(base):.4f} → fator {f:.4f} · SP 30/60/90: "
              f"{precos[novo][sp][3]:.2f} → {nova[sp][3]:.2f}   (2 abas {base}: {precos[base][sp][3]:.2f})")
        mudou += sum(1 for cel in nova for i, v in enumerate(nova[cel]) if v != precos[novo][cel][i])
        precos[novo] = {cel: nova[cel] for cel in precos[novo]}   # mantém a ordem das células
    print(f"células alteradas: {mudou}")
    if not aplicar:
        print("(prévia — nada gravado; use --aplicar)")
        return
    dados["versao"] = VERSAO
    with open(PRECOS, "w", encoding="utf-8") as fh:
        json.dump(dados, fh, ensure_ascii=False, separators=(",", ":"))
    texto = open(LAYOUT, encoding="utf-8").read()
    texto, n = re.subn(r"^VERSAO = .*$", f"VERSAO = {VERSAO!r}", texto, count=1, flags=re.M)
    assert n == 1
    open(LAYOUT, "w", encoding="utf-8").write(texto)
    print("gravado:", PRECOS, "e versão em", LAYOUT)


if __name__ == "__main__":
    main("--aplicar" in sys.argv)
