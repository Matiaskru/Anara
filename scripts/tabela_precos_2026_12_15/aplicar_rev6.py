"""REV6 da Tabela de preços (Matias, 15/12/2026): base do dólar 5,19 → 5,75 com a regra 70/30.

Regra do Matias (26/11/2026, confirmada por ele): quando o dólar sobe, 70% do aumento vai para o PREÇO e 30% a
MARGEM absorve. Em 26/11 o dólar era 5,80; em 15/12 ele mandou usar 5,75, o câmbio de custo do sistema.

    preço novo KTC = preço publicado (base 5,19) × [1 + 0,70 × (5,75 ÷ 5,19 − 1)]   (= +7,55%)

Quem muda: todo item KTC formado a 5,19. Quem NÃO muda: Daune, Decor e ELIS (custo em real) e as colchas e mantas
KTC N93–N100, que já nasceram a 5,75 em 08/12/2026.

As duas regras de 07/12/2026 continuam valendo célula a célula: 300 fios 70/30 = 93% do 300 fios 100% algodão, e
fronha de 3/4 abas com a margem da de 2 abas. Por isso essas linhas são derivadas de novo, depois do reajuste.

Não é cumulativo: o script recusa rodar se os preços de partida não forem exatamente os da versão de 08/12 (hash).
Uso: python3 scripts/tabela_precos_2026_12_15/aplicar_rev6.py [--aplicar]   (sem --aplicar só mostra)
"""
import hashlib
import json
import os
import re
import sys
from decimal import Decimal

RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RAIZ)
from scripts.tabela_precos_2026_12_07.baixar_300_7030 import EQUIVALENTE, FATOR as FATOR_7030, dinheiro  # noqa: E402
from scripts.tabela_precos_2026_12_07.subir_fronhas_3_4_abas import PAR_2_ABAS, fator as fator_abas  # noqa: E402

PRECOS = os.path.join(RAIZ, "app", "tabela_comercial_precos.json")
LAYOUT = os.path.join(RAIZ, "app", "tabela_comercial_layout.py")
#: aparece na página das vendedoras: não citar câmbio, custo nem repasse
VERSAO = "15/12/2026 — rev. 6"

DOLAR_ANTES, DOLAR_NOVO, REPASSE = Decimal("5.19"), Decimal("5.75"), Decimal("0.70")
FATOR = 1 + REPASSE * (DOLAR_NOVO / DOLAR_ANTES - 1)
SHA_ANTES = "1e90833a19a7ee34793250ca05442a288133fe7602766e28099730aa9cff836c"


def faixa(prefixo, ini, fim, casas):
    return [f"{prefixo}{n:0{casas}d}" for n in range(ini, fim + 1)]


#: custo em real (Daune, Decor, ELIS)
NACIONAIS = set(
    faixa("P", 17, 26, 3) + faixa("N", 36, 49, 2) + ["N14", "N15", "P031"] + faixa("P", 36, 41, 3)
    + faixa("P", 47, 58, 3) + ["P062", "P065", "P066", "P067", "P068"] + faixa("P", 149, 164, 3)
    + faixa("N", 81, 92, 2) + ["N10"])
#: KTC que já nasceu a 5,75 (08/12/2026)
JA_A_575 = set(faixa("N", 93, 100, 2))


def sha(precos):
    return hashlib.sha256(json.dumps(precos, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def vezes(f, v):
    """Célula sem preço publicado continua sem preço."""
    return None if v is None else dinheiro(f * Decimal(str(v)))


def reajustar(antes):
    """Preços novos a partir dos publicados até 08/12/2026 (base 5,19). Função pura."""
    fora = NACIONAIS | JA_A_575
    novo = {}
    for cod, cels in antes.items():
        f = Decimal(1) if cod in fora else FATOR
        novo[cod] = {c: [vezes(f, v) for v in vs] if f != 1 else list(vs) for c, vs in cels.items()}
    derivados = [(c, b, FATOR_7030) for c, b in EQUIVALENTE.items()] + \
                [(c, b, fator_abas(c)) for c, b in PAR_2_ABAS.items()]
    for cod, base, f in derivados:
        novo[cod] = {c: [vezes(f, v) for v in novo[base][c]] for c in antes[cod]}
    return novo


def main(aplicar):
    dados = json.load(open(PRECOS, encoding="utf-8"))
    antes = dados["precos"]
    if sha(antes) != SHA_ANTES:
        raise SystemExit(f"RECUSADO: os preços não são os de 08/12/2026 (versão {dados['versao']!r}). Não reajustar duas vezes.")
    novo = reajustar(antes)
    mudou = [c for c in antes if novo[c] != antes[c]]
    razoes = [n / a for c in mudou for k in antes[c] for a, n in zip(antes[c][k], novo[c][k]) if a]
    print(f"fator {FATOR:.6f} · códigos que mudam {len(mudou)} · iguais {len(antes) - len(mudou)}")
    print(f"variação por célula: {min(razoes) - 1:.4%} a {max(razoes) - 1:.4%}")
    if not aplicar:
        print("(prévia — nada gravado; use --aplicar)")
        return
    dados["precos"], dados["versao"] = novo, VERSAO
    with open(PRECOS, "w", encoding="utf-8") as fh:
        json.dump(dados, fh, ensure_ascii=False, separators=(",", ":"))
    texto, n = re.subn(r"^VERSAO = .*$", f"VERSAO = {VERSAO!r}", open(LAYOUT, encoding="utf-8").read(), count=1, flags=re.M)
    assert n == 1
    open(LAYOUT, "w", encoding="utf-8").write(texto)
    print("gravado:", PRECOS, "e versão em", LAYOUT)


if __name__ == "__main__":
    main("--aplicar" in sys.argv)
