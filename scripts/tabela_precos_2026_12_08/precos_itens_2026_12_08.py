"""Preço FIXO dos itens que a Silvana pediu em 08/12/2026 (dados em `app/tabela_itens_2026_12_08.json`).

Daune (travesseiro 100% penas N89/N90, protetor com slip 1,40x2,00 N49, pillow top 1,43x2,03 N91/N92): preço de
fábrica BRUTO do Marcelo → CNET pelos créditos da Daune → B2B na margem-alvo da Daune. Não depende do câmbio.
KTC (colchas e mantas térmicas N93–N100, cotação ANARA24112026): EXW cotado + peso estimado pela régua → B2B na
margem-alvo da família Blanket, a câmbio **5,75** (escolha do Matias em 08/12: item novo, sem preço negociado, nasce
com a margem-alvo sobre o custo de hoje; o resto da tabela continua formado a 5,19).

Calculado UMA vez pelo sistema, numa cópia do banco, em todos os cenários da tabela (27 UFs × contribuinte × 6
prazos), e gravado como preço fixo por `aplicar_itens_2026_12_08.py`. O produto é montado pelas MESMAS funções que
gravam o SKU no catálogo (`app.catalogo_tabela.produto_novo_daune` / `produto_novo_colcha`). Para o motor formar o
preço pela margem (e não devolver o preço fixo da tabela, que é o que este script produz), a `sku_key` do produto
em memória ganha um sufixo — fora da tabela, `b2b_da_tabela_fixa` não se aplica.

Paridade antes de calcular: N40 (Daune) e N53 (KTC 20/10, a 5,19) têm de reproduzir as 324 células publicadas.

Uso: ANARA_DB_URL=sqlite:///<cópia> python3 scripts/tabela_precos_2026_12_08/precos_itens_2026_12_08.py <saida.json>
Grava o câmbio na CÓPIA (5,19 para a paridade, 5,75 para as colchas); recusa rodar no banco do repositório.
"""
import json
import os
import sys

SAIDA = os.path.abspath(sys.argv[1])
RAIZ = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.join(RAIZ, "scripts", "ktc_20_10_2026_11_10"))
from sqlmodel import Session, select  # noqa: E402

from app.db import engine, url_segura  # noqa: E402

if "data/anara.db" in url_segura() or not url_segura().startswith("sqlite"):
    raise SystemExit(f"recusa: {url_segura()} — rode numa CÓPIA SQLite (ANARA_DB_URL)")

import itens as fonte_itens  # noqa: E402
from app import catalogo_tabela as ct  # noqa: E402
from app import config_service as cfg  # noqa: E402
from app import pricing_service as ps  # noqa: E402
from app import tabela_precos as tp  # noqa: E402
from app.dinheiro import para_float  # noqa: E402
from app.models import CondicaoPagamento, EstadoFiscal, Produto  # noqa: E402
from app.routers.calculadora import _cenario_do_form  # noqa: E402

CAMBIO_COLCHAS = 5.75
SUFIXO = " · formação do preço fixo"


def com_cambio(fx):
    with Session(engine) as s:
        cfg.definir(s, "fx_usd_brl", valor_num=fx, fonte=f"cópia: preço fixo dos itens de 08/12/2026 a {fx}")
        s.commit()
    ps.invalidar_cache_de_leitura()


def cenarios(s):
    estados = sorted({e.estado for e in s.exec(select(EstadoFiscal)).all() if e.ativo and e.valid_to is None})
    conds = [c.codigo for c in s.exec(select(CondicaoPagamento).order_by(CondicaoPagamento.ordem)).all()
             if c.ativo and c.encargo_pct is not None]
    assert conds == tp.PRAZOS and estados == sorted(tp.ESTADOS), (conds, estados)
    return {(uf, co, cond): _cenario_do_form(s, {"estado_destino": uf, "contribuinte": co, "condicao_pagamento": cond})
            for uf in estados for co in ("sim", "nao") for cond in conds}


def celulas(s, p, cen):
    custo, mem0 = ps.custo_para_precificar(s, p)
    if mem0.get("premissas_faltantes"):
        raise SystemExit(f"{p.sku_key}: premissa faltando {mem0['premissas_faltantes']}")
    precos = {}
    for uf in sorted({k[0] for k in cen}):
        for co, rotulo in (("sim", "SIM"), ("nao", "NÃO")):
            linha = []
            for cond in tp.PRAZOS:
                b = ps.memoria_do_preco(s, p, cen[(uf, co, cond)]).get("b2b") or {}
                assert b.get("origem_b2b") != "TABELA_DE_PRECOS", p.sku_key
                linha.append(b.get("preco_b2b"))
            precos[f"{uf}|{rotulo}"] = linha
    return precos, para_float(custo), ps.status_do_produto(s, p, custo, mem0)


def paridade(nome, calc, codigo):
    pub = tp.PRECOS[codigo]
    dif = [(k, i) for k in pub for i in range(6) if round(float(calc[k][i]), 2) != round(float(pub[k][i]), 2)]
    print(f"paridade {nome}: {sum(len(v) for v in pub.values())} células, {len(dif)} diferentes")
    if dif:
        raise SystemExit(f"paridade {nome} falhou: {dif[:5]}")


def fora_da_tabela(p):
    p.sku_key = p.sku_key + SUFIXO
    return p


def main():
    print("banco:", url_segura())
    dados = ct.carregar_2026_12_08()
    out = {"cambio_colchas": CAMBIO_COLCHAS, "prazos": tp.PRAZOS, "itens": []}
    com_cambio(5.19)
    with Session(engine) as s, ps.cache_de_leitura(s):
        cen = cenarios(s)
        n40 = s.exec(select(Produto).where(
            Produto.sku_key == "DAUNE · Protetor Colchão · Matelassado com slip · 100x200")).one()
        s.expunge(n40)
        paridade("N40 Daune", celulas(s, fora_da_tabela(n40), cen)[0], "N40")
        d20 = fonte_itens.carregar()
        it53 = next(i for i in d20["novos"] if i["codigo"] == "N53")
        paridade("N53 KTC a 5,19", celulas(s, fora_da_tabela(fonte_itens.produto_novo(s, it53, d20)), cen)[0], "N53")
        for it in dados["daune"]["itens"]:
            p = ct.produto_novo_daune(s, it, dados["daune"])
            precos, cnet, status = celulas(s, fora_da_tabela(p), cen)
            out["itens"].append({"codigo": it["codigo"], "grupo": "daune", "nome": it["nome"], "bruto": it["custo_bruto"],
                                 "cnet": cnet, "status": status, "precos": precos})
            print(it["codigo"], it["nome"][:55], "CNET", round(cnet, 4), status, "SP/NÃO:", precos["São Paulo|NÃO"])
        s.rollback()
    com_cambio(CAMBIO_COLCHAS)
    with Session(engine) as s, ps.cache_de_leitura(s):
        cen = cenarios(s)
        for it in dados["ktc"]["itens"]:
            p = ct.produto_novo_colcha(s, it, dados["ktc"])
            precos, cnet, status = celulas(s, fora_da_tabela(p), cen)
            out["itens"].append({"codigo": it["codigo"], "grupo": "ktc", "nome": it["nome"], "exw_usd": it["exw_usd"],
                                 "peso_kg": p.peso_kg, "peso_tipo": p.peso_tipo, "cnet": cnet, "status": status,
                                 "margem_alvo": para_float(ps.margem_padrao(s, p).margem_pct), "precos": precos})
            print(it["codigo"], it["nome"][:55], "peso", p.peso_kg, "CNET", round(cnet, 2), status,
                  "SP/NÃO:", precos["São Paulo|NÃO"])
        s.rollback()
    json.dump(out, open(SAIDA, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print("gravado:", SAIDA)


if __name__ == "__main__":
    main()
