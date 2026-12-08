"""Grava na Tabela de preços o preço fixo dos itens de 08/12/2026 (pedido da Silvana).

Lê `precos_itens_2026_12_08.json` (gerado por `precos_itens_2026_12_08.py` numa cópia do banco: Daune pela margem
da Daune; colchas KTC a câmbio 5,75) e grava as 324 células de cada código (N49, N89–N100) em
`app/tabela_comercial_precos.json`, na ordem de células dos outros itens, mais a versão nova em `versao` e em
`app/tabela_comercial_layout.VERSAO`. As linhas do layout (descrição, medida, especificação, seção) são editadas à
mão (exceção registrada no docstring do layout).

Idempotente: célula igual não conta como alteração. Não toca em nenhum outro código.

Uso: python3 scripts/tabela_precos_2026_12_08/aplicar_itens_2026_12_08.py [--aplicar]   (sem --aplicar só mostra)
"""
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
PRECOS = os.path.join(RAIZ, "app", "tabela_comercial_precos.json")
LAYOUT = os.path.join(RAIZ, "app", "tabela_comercial_layout.py")
FONTE = os.path.join(AQUI, "precos_itens_2026_12_08.json")

VERSAO = "15/10/2026 — rev. 5 · 300 fios 70/30 e fronhas 3/4 abas em 07/12/2026 · itens da Silvana em 08/12/2026"
CODIGOS = ["N49"] + [f"N{n}" for n in range(89, 101)]


def main(aplicar: bool) -> None:
    fonte = json.load(open(FONTE, encoding="utf-8"))
    assert fonte["cambio_colchas"] == 5.75
    novos = {it["codigo"]: it["precos"] for it in fonte["itens"]}
    assert sorted(novos) == sorted(CODIGOS), sorted(novos)
    dados = json.load(open(PRECOS, encoding="utf-8"))
    assert dados["prazos"] == fonte["prazos"]
    precos = dados["precos"]
    ordem = list(precos["N40"])                      # mesma ordem de células dos outros itens
    mudou = 0
    for cod in CODIGOS:
        assert set(novos[cod]) == set(ordem), cod
        assert all(isinstance(v, (int, float)) and v > 0 for linha in novos[cod].values() for v in linha), cod
        nova = {cel: [float(v) for v in novos[cod][cel]] for cel in ordem}
        antes = precos.get(cod)
        mudou += sum(1 for cel in ordem for i in range(6) if not antes or antes[cel][i] != nova[cel][i])
        precos[cod] = nova
        print(f"{cod}: SP não contribuinte {nova['São Paulo|NÃO']}" + ("" if antes else "  (novo)"))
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
