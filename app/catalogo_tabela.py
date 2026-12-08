"""Itens da Tabela de preços que ainda não existem no catálogo — cadastrar pelo Admin (12/11/2026).

A Tabela de preços ganhou, em 10/11, os itens da cotação KTC ANARA20102026 (20/10/2026): tapetes de banheiro
(N53–N57) e 600 fios 100% algodão (N58–N80). Para a vendedora cotá-los, cada um precisa existir como SKU, com a
`sku_key` que a lista da tabela usa (`app/tabela_comercial.SKUS_KTC_20_10`). A especificação de cada item
(família, medidas, construção, EXW cotado) está em `app/ktc_20_10_2026_itens.json` — a mesma fonte que formou o
preço fixo da tabela (`scripts/tabela_precos_2026_11_10/precos_ktc_20_10.py`).

O produto é montado como a calculadora monta (`calculadora.produto_simulado`) e a cotação é registrada pelo
caminho do Admin → Produtos e custos (`governanca_produtos.registrar_exw_ktc`: versão com fonte, documento e
auditoria). Peso: estimativa da família (a KTC não informou) — status ESTIMADO. O B2B é o da Tabela de preços
(`pricing_service.b2b_da_tabela_fixa`). Idempotente: SKU que já existe não é recriado.

600 fios: não existe tecido 600TC no cadastro de tecidos. O EXW é o COTADO (o motor industrial não entra); o
tecido 400TC 100% algodão só preenche composição/trama, e o SKU grava 600 fios e "600TC Sateen 100% Cotton".

07/12/2026: as capas de almofada de tricô da Decor (N81–N88, orçamento "ORÇAMENTO ANARA - 191026", dados em
`app/decor_almofadas_2026_12_07.json`) entram pela mesma tela. São fornecedor nacional: o produto é montado com a
família da capa (Cushion Cover) e o custo de compra BRUTO é registrado pelo caminho do Admin
(`governanca_produtos.registrar_custo_nacional`, base bruto → crédito de PIS/COFINS da Decor). Sem peso: fornecedor
nacional não tem frete internacional.

08/12/2026: os itens que a Silvana pediu (dados em `app/tabela_itens_2026_12_08.json`) entram pela mesma tela.
Daune (travesseiro 100% penas N89/N90, protetor com slip 1,40x2,00 N49, pillow top 1,43x2,03 N91/N92): preço de
fábrica BRUTO do Marcelo registrado por `registrar_custo_nacional` (créditos da Daune). KTC (colchas e mantas
térmicas N93–N100, cotação ANARA24112026): família Blanket, EXW cotado registrado por `registrar_exw_ktc`, peso
estimado pela régua (área × g/m²; a KTC não informou) — ESTIMADO como os da KTC 20/10.
"""
import json
import os
from dataclasses import dataclass
from datetime import date
from typing import List, Optional

from sqlmodel import Session, select

ARQUIVO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ktc_20_10_2026_itens.json")
ARQUIVO_DECOR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "decor_almofadas_2026_12_07.json")
ORIGEM = "catalogo-tabela-2026-11-12"
ORIGEM_DECOR = "catalogo-tabela-2026-12-07"
ARQUIVO_2026_12_08 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tabela_itens_2026_12_08.json")
ORIGEM_2026_12_08 = "catalogo-tabela-2026-12-08"
CENARIO = {"estado_destino": "São Paulo", "contribuinte": "nao", "condicao_pagamento": "30"}


def carregar() -> dict:
    with open(ARQUIVO, encoding="utf-8") as f:
        dados = json.load(f)
    dados["data_ref"] = date.fromisoformat(dados["data"])
    return dados


def carregar_decor() -> dict:
    with open(ARQUIVO_DECOR, encoding="utf-8") as f:
        dados = json.load(f)
    dados["data_ref"] = date.fromisoformat(dados["data"])
    return dados


def carregar_2026_12_08() -> dict:
    """Os dois grupos de 08/12: `daune` (cada item com a sua data e mensagem) e `ktc` (uma cotação)."""
    with open(ARQUIVO_2026_12_08, encoding="utf-8") as f:
        dados = json.load(f)
    dados["ktc"]["data_ref"] = date.fromisoformat(dados["ktc"]["data"])
    for it in dados["daune"]["itens"]:
        it["data_ref"] = date.fromisoformat(it["data"])
    return dados


def fonte(item: dict, dados: dict) -> str:
    return f"{dados['documento']} · SN {item['sn']}"


def material_por_nome(session: Session, nome: str):
    """O tecido pelo NOME (o id muda de banco para banco). Exige exatamente um ativo, liso."""
    from app.models import MaterialPreco
    achados = [m for m in session.exec(select(MaterialPreco).where(MaterialPreco.material == nome)).all()
               if getattr(m, "ativo", True) and m.plain_or_stripe == "plain"]
    if len(achados) != 1:
        raise ValueError(f"tecido {nome!r}: {len(achados)} cadastros ativos lisos (esperado 1)")
    return achados[0]


def nome_do_tapete(nome_da_familia: str) -> str:
    """O tapete de banheiro (família Bath Mat, borda em relevo) não é "toalha de piso": o nome diz o que ele é.

    07/12/2026 (Matias: "no tapete de banheiro tem que colocar que ele é antiderrapante"). O resto do nome (medida,
    gramatura, composição) continua sendo o da família.
    """
    prefixo = "Toalha de piso "
    if not nome_da_familia.startswith(prefixo):
        raise ValueError(f"nome inesperado para o tapete: {nome_da_familia!r}")
    return "Tapete de banheiro felpudo antiderrapante " + nome_da_familia[len(prefixo):] + " · borda em relevo"


def produto_novo(session: Session, item: dict, dados: dict):
    """Produto em memória (fora da sessão) do item, com o EXW cotado e a `sku_key` da tabela."""
    from app import calculadora as calc
    from app.models import CostMethod
    if item["grupo"] == "tapete":
        p = calc.produto_simulado(session, familia=item["familia"], largura_cm=item["largura_cm"],
                                  comprimento_cm=item["comprimento_cm"], gsm=item["gsm"],
                                  composicao_toalha=item["composicao_toalha"])
        p.nome = nome_do_tapete(p.nome)
    else:
        mat = material_por_nome(session, item["material"])
        kw = dict(familia=item["familia"], largura_cm=item["largura_cm"], comprimento_cm=item["comprimento_cm"],
                  material_id=mat.id)
        if item["familia"] == "Pillow Case":
            kw["abas"] = item["abas"] or None
        p = calc.produto_simulado(session, **kw)
        p.thread_count = item["thread_count"]
        p.material_ref = item["material_ref"]
        p.nome = calc._nome_simulado(p)
    p.sku_key = item["sku_key"]
    p.cost_method = CostMethod.ktc_quoted.value
    p.exw_cotado_usd = item["exw_usd"]
    p.exw_cotado_data = dados["data_ref"]
    p.exw_cotado_fonte = fonte(item, dados)
    return p


def produto_novo_decor(session: Session, item: dict, dados: dict):
    """Capa de almofada Decor em memória (fora da sessão), com o CNET do custo bruto do orçamento.

    O CNET em memória só serve à prévia; no cadastro o custo é registrado como referência versionada.
    """
    from app import custo_service as cs
    from app.dinheiro import para_float
    from app.models import CostMethod, Fornecedor, Produto
    fornecedor = session.exec(select(Fornecedor).where(Fornecedor.codigo == dados["fornecedor"])).first()
    if fornecedor is None:
        raise ValueError(f"fornecedor {dados['fornecedor']} não cadastrado")
    conta = cs.cnet_nacional(item["custo_bruto"], icms_pct=cs.DECOR_ICMS_CREDITO,
                             pis_cofins_pct=cs.DECOR_PIS_COFINS_CREDITO)
    return Produto(sku_key=item["sku_key"], categoria="Capa de Almofada", familia="Cushion Cover",
                   nome=item["nome"], especificacao=item["especificacao"], fornecedor_id=fornecedor.id,
                   cotton_pct=0.5, largura_cm=float(item["largura_cm"]), comprimento_cm=float(item["comprimento_cm"]),
                   cost_method=CostMethod.decor_direct.value, custo_unitario=para_float(conta.cnet),
                   nome_original=f"Capa de almofada {item['medida']} Decor Tricot modelo {item['modelo_decor'].title()}",
                   ativo=True)


def _fornecedor(session: Session, codigo: str):
    from app.models import Fornecedor
    fornecedor = session.exec(select(Fornecedor).where(Fornecedor.codigo == codigo)).first()
    if fornecedor is None:
        raise ValueError(f"fornecedor {codigo} não cadastrado")
    return fornecedor


def produto_novo_daune(session: Session, item: dict, dados: dict):
    """Item Daune de 08/12 em memória (fora da sessão), com o CNET do preço de fábrica BRUTO do Marcelo.

    Mesmos campos dos SKUs Daune que já estão na tabela (família, categoria, medidas). O CNET em memória só serve à
    prévia; no cadastro o custo é registrado como referência versionada (`registrar_custo_nacional`, base bruto).
    """
    from app import custo_service as cs
    from app.dinheiro import para_float
    from app.models import CostMethod, Produto
    conta = cs.cnet_nacional(item["custo_bruto"])
    return Produto(sku_key=item["sku_key"], categoria=item["categoria"], subcategoria=item["categoria"],
                   familia=item["familia"], nome=item["nome"], especificacao=item["especificacao"],
                   fornecedor_id=_fornecedor(session, dados["fornecedor"]).id,
                   largura_cm=float(item["largura_cm"]), comprimento_cm=float(item["comprimento_cm"]),
                   cost_method=CostMethod.daune_direct.value, custo_unitario=para_float(conta.cnet),
                   nome_original=f"{item['especificacao']} (Daune, preço de {item['data_ref']:%d/%m/%Y})", ativo=True)


def produto_novo_colcha(session: Session, item: dict, dados: dict):
    """Colcha/manta térmica KTC (família Blanket) em memória, com o EXW cotado e o peso estimado pela régua.

    Não há fórmula industrial de cobertor: o EXW é o da cotação ANARA24112026. O peso não veio da KTC — a régua do
    sistema estima por área × g/m² e o produto fica ESTIMADO (cota, forma B2B, emite; fechar venda pede o peso real).
    """
    from app import pricing_service as ps
    from app.dinheiro import para_float
    from app.models import CostMethod, Produto
    p = Produto(sku_key=item["sku_key"], categoria="Colcha", familia="Blanket", nome=item["nome"],
                especificacao=item["especificacao"], fornecedor_id=_fornecedor(session, dados["fornecedor"]).id,
                largura_cm=float(item["largura_cm"]), comprimento_cm=float(item["comprimento_cm"]), gsm=item["gsm"],
                cotton_pct=1.0, poliester_pct=0.0, plain_or_stripe="plain", construcao=item["construcao"].lower(),
                cor="white", cost_method=CostMethod.ktc_quoted.value, exw_cotado_usd=item["exw_usd"],
                exw_cotado_data=dados["data_ref"], exw_cotado_fonte=fonte(item, dados),
                nome_original=f"{item['item_ktc']} · {item['especificacao_ktc']}", ativo=True)
    peso = ps.peso_do_produto(session, p)
    if peso.peso_kg:
        p.peso_kg, p.peso_tipo, p.peso_fonte = para_float(peso.peso_kg), peso.tipo, peso.fonte
    return p


def _itens(session: Session):
    """(item, dados, produto existente ou None, montar) de todos os itens — KTC 20/10, capas Decor e os de 08/12."""
    from app.models import Produto
    ktc, decor, d1208 = carregar(), carregar_decor(), carregar_2026_12_08()
    for dados, itens, montar in ((ktc, ktc["novos"], produto_novo), (decor, decor["itens"], produto_novo_decor),
                                 (d1208["daune"], d1208["daune"]["itens"], produto_novo_daune),
                                 (d1208["ktc"], d1208["ktc"]["itens"], produto_novo_colcha)):
        for it in itens:
            existente = session.exec(select(Produto).where(Produto.sku_key == it["sku_key"])).first()
            yield it, dados, existente, montar


@dataclass
class LinhaPrevia:
    codigo: str
    nome: str
    produto_id: Optional[int]          # None = ainda não existe
    ativo: bool
    b2b: Optional[float]               # B2B da cotação (SP · não contribuinte · 30 dias)
    b2b_tabela: Optional[float]
    status: str

    @property
    def ok(self) -> bool:
        return self.ativo and self.b2b is not None and self.b2b == self.b2b_tabela


def _b2b(session, produto, cen):
    from app import pricing_service as ps
    from app.workflow import CUSTO_BLOQUEIA
    custo, mem0 = ps.custo_para_precificar(session, produto)
    status = ps.status_do_produto(session, produto, custo, mem0)
    mem = ps.memoria_do_preco(session, produto, cen)
    valor = (mem.get("b2b") or {}).get("preco_b2b")
    ok = bool(valor) and status not in CUSTO_BLOQUEIA and not mem.get("bloqueado") \
        and not mem0.get("premissas_faltantes")
    return (round(float(valor), 2) if ok else None), status


def previa(session: Session) -> List[LinhaPrevia]:
    """Cada item novo: existe? com que B2B sairia? — sem gravar nada (produto em memória, fora da sessão)."""
    from app import pricing_service as ps
    from app import tabela_precos as tp
    from app.routers.calculadora import _cenario_do_form
    cen = _cenario_do_form(session, CENARIO)
    linhas = []
    with ps.cache_de_leitura(session):
        for it, dados, existente, montar in list(_itens(session)):
            prod = existente if existente is not None else montar(session, it, dados)
            b2b, status = _b2b(session, prod, cen)
            linhas.append(LinhaPrevia(codigo=it["codigo"], nome=prod.nome,
                                      produto_id=existente.id if existente is not None else None,
                                      ativo=(existente.ativo if existente is not None else True),
                                      b2b=b2b, b2b_tabela=tp.preco_b2b(it["codigo"], "São Paulo", False, "30"),
                                      status=status if existente is not None else f"novo · {status}"))
    return linhas


def cadastrar(session: Session, ator) -> dict:
    """Cria os itens que faltam (sem commit — quem chama decide) e recalcula o B2B de referência do catálogo."""
    from app import admin_service as adm
    from app import governanca_produtos as gov
    from app import pricing_service as ps
    from app.dados_2026_09_21 import recalcular_preco_base_catalogo
    criados, existentes = [], []
    for it, dados, existente, montar in list(_itens(session)):
        if existente is not None:
            existentes.append(it["codigo"])
            continue
        if montar is produto_novo_decor:
            _cadastrar_decor(session, it, dados, ator)
            criados.append(it["codigo"])
            continue
        if montar is produto_novo_daune:
            _cadastrar_daune(session, it, dados, ator)
            criados.append(it["codigo"])
            continue
        if montar is produto_novo_colcha:
            _cadastrar_colcha(session, it, dados, ator)
            criados.append(it["codigo"])
            continue
        prod = produto_novo(session, it, dados)
        prod.precisa_revisao = False
        prod.custo_ref_nota = f"Item {it['codigo']} da Tabela de preços (cotação KTC 20/10, SN {it['sn']})"
        peso = ps.peso_do_produto(session, prod)
        if peso.peso_kg:
            prod.peso_kg, prod.peso_tipo, prod.peso_fonte = peso.peso_kg, peso.tipo, peso.fonte
        prod.margem_padrao_pct = ps.margem_padrao(session, prod).margem_pct
        session.add(prod)
        session.flush()
        motivo = (f"Item {it['codigo']} da Tabela de preços (cotação KTC ANARA20102026 de 20/10/2026), "
                  "cadastrado no catálogo para a vendedora cotar")
        adm.registrar(session, ator=ator, acao="CRIAR_PRODUTO", entidade="Produto", entidade_id=prod.id,
                      escopo=f"SKU {prod.sku_key}", antes="—", depois=prod.nome, motivo=motivo, origem=ORIGEM)
        gov.registrar_exw_ktc(session, prod, exw_usd=it["exw_usd"], data_ref=dados["data_ref"],
                              documento=dados["documento"], fonte=fonte(it, dados), motivo=motivo, ator=ator)
        criados.append(it["codigo"])
    preco_base = recalcular_preco_base_catalogo(session)
    ps.invalidar_cache_de_leitura()
    return {"criados": criados, "ja_existiam": existentes, "preco_base": preco_base}


def _cadastrar_decor(session: Session, it: dict, dados: dict, ator) -> None:
    """Capa de almofada Decor: cria o SKU e registra o custo BRUTO do orçamento (versão, fonte, auditoria)."""
    from app import admin_service as adm
    from app import governanca_produtos as gov
    from app import pricing_service as ps
    prod = produto_novo_decor(session, it, dados)
    prod.custo_unitario = None                       # o custo nasce da referência registrada abaixo
    prod.precisa_revisao = False
    prod.custo_ref_nota = f"Item {it['codigo']} da Tabela de preços (orçamento Decor {dados['documento']})"
    prod.margem_padrao_pct = ps.margem_padrao(session, prod).margem_pct
    session.add(prod)
    session.flush()
    motivo = (f"Item {it['codigo']} da Tabela de preços (Decor Tricot, {dados['documento']}), "
              "cadastrado no catálogo para a vendedora cotar")
    adm.registrar(session, ator=ator, acao="CRIAR_PRODUTO", entidade="Produto", entidade_id=prod.id,
                  escopo=f"SKU {prod.sku_key}", antes="—", depois=prod.nome, motivo=motivo, origem=ORIGEM_DECOR)
    gov.registrar_custo_nacional(session, prod, valor=it["custo_bruto"], base="bruto", data_ref=dados["data_ref"],
                                 documento=dados["documento"], fonte=dados["fonte"], motivo=motivo, ator=ator)


def _cadastrar_daune(session: Session, it: dict, dados: dict, ator) -> None:
    """Item Daune de 08/12: cria o SKU e registra o preço de fábrica BRUTO (versão, fonte, auditoria)."""
    from app import admin_service as adm
    from app import governanca_produtos as gov
    from app import pricing_service as ps
    prod = produto_novo_daune(session, it, dados)
    prod.custo_unitario = None                       # o custo nasce da referência registrada abaixo
    prod.precisa_revisao = False
    prod.custo_ref_nota = f"Item {it['codigo']} da Tabela de preços (preço Daune passado pelo Marcelo)"
    prod.margem_padrao_pct = ps.margem_padrao(session, prod).margem_pct
    session.add(prod)
    session.flush()
    motivo = (f"Item {it['codigo']} da Tabela de preços (Daune, pedido da Silvana em 08/12/2026), "
              "cadastrado no catálogo para a vendedora cotar")
    adm.registrar(session, ator=ator, acao="CRIAR_PRODUTO", entidade="Produto", entidade_id=prod.id,
                  escopo=f"SKU {prod.sku_key}", antes="—", depois=prod.nome, motivo=motivo, origem=ORIGEM_2026_12_08)
    gov.registrar_custo_nacional(session, prod, valor=it["custo_bruto"], base="bruto", data_ref=it["data_ref"],
                                 documento=it["documento"], fonte=dados["fonte"], motivo=motivo, ator=ator)


def _cadastrar_colcha(session: Session, it: dict, dados: dict, ator) -> None:
    """Colcha/manta térmica KTC de 08/12: cria o SKU (peso estimado) e registra a cotação ANARA24112026."""
    from app import admin_service as adm
    from app import governanca_produtos as gov
    from app import pricing_service as ps
    prod = produto_novo_colcha(session, it, dados)
    prod.precisa_revisao = False
    prod.custo_ref_nota = f"Item {it['codigo']} da Tabela de preços (cotação KTC ANARA24112026, SN {it['sn']})"
    prod.margem_padrao_pct = ps.margem_padrao(session, prod).margem_pct
    session.add(prod)
    session.flush()
    motivo = (f"Item {it['codigo']} da Tabela de preços (cotação KTC ANARA24112026 de 24/11/2026, pedido da Silvana "
              "em 08/12/2026), cadastrado no catálogo para a vendedora cotar")
    adm.registrar(session, ator=ator, acao="CRIAR_PRODUTO", entidade="Produto", entidade_id=prod.id,
                  escopo=f"SKU {prod.sku_key}", antes="—", depois=prod.nome, motivo=motivo, origem=ORIGEM_2026_12_08)
    gov.registrar_exw_ktc(session, prod, exw_usd=it["exw_usd"], data_ref=dados["data_ref"],
                          documento=dados["documento"], fonte=fonte(it, dados), motivo=motivo, ator=ator)
