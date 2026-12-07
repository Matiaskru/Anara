"""300 fios 70/30 a 7% abaixo do 300 fios 100% algodão equivalente (Matias, 07/12/2026).

Por quê: a tabela do 300 70/30 (P096–P110) foi formada em outubro por fórmula com fator provisório, sem cotação
da KTC, e saiu ACIMA do 300 100% algodão (lençol de baixo solteiro 168,15 × 153,99 em SP, 30/60/90), embora a
KTC cobre ~7% menos pelo 70/30 (resposta de 01/12: 11,53 × 12,36 US$). Regra pedida: cada célula do 70/30 =
dinheiro(0,93 × a mesma célula — UF, contribuinte, prazo — do 100% algodão de mesma peça e medida).

Idempotente: parte sempre do preço do 100% algodão, que este script não toca. Grava `app/tabela_comercial_precos.json`
no mesmo formato do gerador (`separators=(",", ":")`) e a versão da tabela em `app/tabela_comercial_layout.py`.

Uso: python3 scripts/tabela_precos_2026_12_07/baixar_300_7030.py [--aplicar]   (sem --aplicar só mostra)
"""
import json
import os
import re
import sys
from decimal import Decimal, ROUND_HALF_UP

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PRECOS = os.path.join(RAIZ, "app", "tabela_comercial_precos.json")
LAYOUT = os.path.join(RAIZ, "app", "tabela_comercial_layout.py")

FATOR = Decimal("0.93")
#: versão final do dia (o mesmo texto em `subir_fronhas_3_4_abas.py`): rodar qualquer um dos dois de novo não a regride
VERSAO = "15/10/2026 — rev. 5 · 300 fios 70/30 e fronhas 3/4 abas em 07/12/2026"

#: 300 70/30 → 300 100% algodão da mesma peça e medida (ordem da Tabela de preços)
EQUIVALENTE = {
    "P096": "P081", "P097": "P082", "P098": "P083",   # single: lençol de cima, de baixo, capa de duvet
    "P099": "P084", "P100": "P085", "P101": "P086",   # queen
    "P102": "P087", "P103": "P088", "P104": "E08",    # king (E08 tem 10 cm a mais; ver MEDIDA_DIFERENTE)
    "P105": "P090", "P106": "P091", "P107": "P092",   # super king 2,75/2,85
    "P108": "P093", "P109": "P094", "P110": "P095",   # super king 3,00/2,90
}

#: único par sem a mesma medida: capa de duvet king 70/30 é 2,70x2,65 e a 100% algodão é 2,70x2,75. Mantido porque
#: o custo KTC (resposta de 01/12) guarda a mesma relação dos pares de medida igual: 27,83/29,86 = 0,932
#: (single 19,89/21,29 = 0,934; queen 25,48/27,32 = 0,933).
MEDIDA_DIFERENTE = {("P104", "E08")}


def dinheiro(x: Decimal) -> float:
    return float(x.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def main(aplicar: bool) -> None:
    sys.path.insert(0, RAIZ)
    from app.tabela_comercial_layout import LINHAS
    desc = {ln["codigo"]: ln for ln in LINHAS if ln["tipo"] == "item"}
    for novo, base in EQUIVALENTE.items():   # confere que a equivalência é a mesma peça e medida
        a, b = desc[novo], desc[base]
        campos = ("descricao", "especificacao") if (novo, base) in MEDIDA_DIFERENTE else ("descricao", "medida", "especificacao")
        assert all(a[c] == b[c] for c in campos), (novo, base)

    dados = json.load(open(PRECOS, encoding="utf-8"))
    precos = dados["precos"]
    mudou = 0
    for novo, base in EQUIVALENTE.items():
        assert set(precos[novo]) == set(precos[base]), (novo, base)
        nova = {cel: [dinheiro(FATOR * Decimal(str(v))) for v in precos[base][cel]] for cel in precos[base]}
        sp = "São Paulo|NÃO"
        print(f"{novo} ({desc[novo]['medida']:>9} {desc[novo]['especificacao']:20}) SP 30/60/90: "
              f"{precos[novo][sp][3]:8.2f} → {nova[sp][3]:8.2f}   (100% algodão {base}: {precos[base][sp][3]:.2f})")
        mudou += sum(1 for cel in nova for i, v in enumerate(nova[cel]) if v != precos[novo][cel][i])
        precos[novo] = {cel: nova[cel] for cel in precos[novo]}   # mantém a ordem das células
    print(f"células alteradas: {mudou}")
    if not aplicar:
        print("(prévia — nada gravado; use --aplicar)")
        return
    dados["versao"] = VERSAO
    with open(PRECOS, "w", encoding="utf-8") as f:
        json.dump(dados, f, ensure_ascii=False, separators=(",", ":"))
    texto = open(LAYOUT, encoding="utf-8").read()
    texto, n = re.subn(r"^VERSAO = .*$", f"VERSAO = {VERSAO!r}", texto, count=1, flags=re.M)
    assert n == 1
    open(LAYOUT, "w", encoding="utf-8").write(texto)
    print("gravado:", PRECOS, "e versão em", LAYOUT)


if __name__ == "__main__":
    main("--aplicar" in sys.argv)
