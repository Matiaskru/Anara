"""Área administrativa — manter premissa econômica sem tocar em código nem em histórico.

Toda rota de escrita aqui segue o mesmo caminho, e ele não tem atalho:

    exigir_economia_gerenciavel(request)   quem pode alterar
    → preview(...)                         o que mudaria, para quem, com que impacto
    → aplicar(..., proposta)               só se o estado ainda for o que o preview viu

Duas coisas que este módulo deliberadamente **não** faz:

* **não aceita o corpo inteiro do formulário como comando.** Cada rota lê os campos que
  declara, um a um. Passar `request.form()` para o ORM seria mass assignment: bastaria
  acrescentar um campo escondido ao POST para escrever numa coluna que ninguém autorizou;
* **não confia no navegador para o conteúdo econômico.** O apply recebe do formulário apenas
  o token do preview e os mesmos campos que o preview recebeu — e recalcula tudo do zero. O
  token serve para provar que o estado não mudou, não para transportar valores.
"""
import json
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, JSONResponse
from sqlmodel import Session, select

from app import admin_service as adm
from app import config_service as cfg
from app import custo_service as cs
from app import governanca_produtos as gov
from app.db import get_session
from app.models import (
    CondicaoPagamento, Fornecedor, MargemRegra, Premissa, Produto,
)
from app.permissoes import exigir_admin, exigir_economia_gerenciavel, usuario_da_request
from app.templating import templates

router = APIRouter()

#: As premissas que a tela oferece. Lista fechada de propósito: um formulário genérico
#: sobre `Premissa.chave` deixaria alguém criar "icms = banana" e achar que configurou algo.
PREMISSAS_EDITAVEIS = [
    ("fx_usd_brl", "Câmbio do dólar", "R$/US$", "num"),
    ("frete_int_usd_kg", "Frete internacional", "US$/kg", "num"),
    ("outras_desp_usd_un", "Outras despesas de importação", "US$/un", "num"),
    ("pis_cofins_nominal_pct", "PIS/COFINS nominal da venda", "fração (0,0925 = 9,25%)", "num"),
]

#: `pis_cofins_pct` **saiu** desta lista em 09/09/2026. Ela continua no banco, vigente e
#: consultável, porque cotações antigas a pinaram — mas não forma preço novo, e deixá-la
#: editável convidaria a corrigir a taxa no lugar errado.

#: Como cada premissa é **lida** na tela, e o que o campo de edição espera.
#: `dica` é o que aparece sob o campo; sem ela, alguém digita "9,25" onde o sistema quer
#: "0,0925" e cadastra uma alíquota cem vezes maior sem perceber.
APRESENTACAO_PREMISSA = {
    "fx_usd_brl": {
        "prefixo": "R$ ", "sufixo": "", "casas": 4,
        "explicacao": "Multiplica todo o custo em dólar da KTC.",
        "dica": "Use ponto ou vírgula. Exemplo: 5,23",
    },
    "frete_int_usd_kg": {
        "prefixo": "US$ ", "sufixo": " / kg", "casas": 4,
        "explicacao": "Frete do Egito até a nacionalização, por quilo.",
        "dica": "Exemplo: 0,516",
    },
    "outras_desp_usd_un": {
        "prefixo": "US$ ", "sufixo": " / un", "casas": 4,
        "explicacao": "Despesas de importação rateadas por peça.",
        "dica": "Exemplo: 0,2488",
    },
    "pis_cofins_nominal_pct": {
        "prefixo": "", "sufixo": "", "casas": 4, "percentual": True,
        "explicacao": "Alíquota NOMINAL (PIS 1,65% + COFINS 7,60%). O que entra no "
                      "denominador do preço é o EFETIVO, calculado por item depois de "
                      "excluir o ICMS da operação da base: nominal x (1 - ICMS). "
                      "Com ICMS 18% dá 7,585%; com 4%, 8,88%.",
        "dica": "Informe como fração: 0,0925 é 9,25%. Não é o percentual que incide "
                "sobre o faturamento.",
    },
}


def _data(valor: Optional[str]) -> Optional[date]:
    """Data do formulário. Vazio é 'a partir de hoje', não erro."""
    if not (valor or "").strip():
        return None
    try:
        return date.fromisoformat(valor.strip())
    except ValueError:
        raise adm.DadoInvalido(f"Data inválida: '{valor}'. Use o formato AAAA-MM-DD.")


def _erro(mensagem: str, status: int = 400):
    """Erro administrativo legível. Nunca stack trace, nunca segredo."""
    return JSONResponse({"erro": mensagem}, status_code=status)


# ---------------------------------------------------------------------------
# Hub da administração
# ---------------------------------------------------------------------------
#: As áreas do Admin, na ordem em que aparecem. Existe uma lista só porque existia o
#: problema: `/admin` e `/configuracoes` eram dois destinos concorrentes para as mesmas
#: quatro premissas, com rigor diferente — o mais fácil de achar era o menos auditado — e o
#: menu lateral oferecia os dois lado a lado, sem dizer qual servia para quê.
AREAS_ADMIN = [
    ("Relatórios comerciais", "/relatorios",
     "Pipeline, conversão, documentos, aprovações e o relatório econômico (Fase 3C: saiu do menu)."),
    ("Premissas e preços", "/admin/premissas",
     "Câmbio, frete internacional, despesas de importação e PIS/COFINS nominal."),
    ("Produtos e custos", "/admin/produtos",
     "Governança do catálogo: o que está pronto para cotar, o que falta em cada SKU e a ação "
     "para resolver — cotação da KTC, custo nacional, peso, confirmar ou rebaixar."),
    ("Catálogo comercial", "/produtos",
     "Os SKUs como a equipe comercial os vê, com busca e filtros."),
    ("Motor industrial KTC", "/configuracoes?aba=ktc",
     "Preço do tecido por m², CMT e parâmetros de produção."),
    ("Margens", "/configuracoes?aba=margens",
     "Margem-alvo por fornecedor, família ou item."),
    ("Condições de pagamento", "/configuracoes?aba=pagamento",
     "Prazos e o encargo financeiro de cada um."),
    ("Fiscal", "/configuracoes?aba=fiscal",
     "Alíquota interna e carga final por estado, NCM e imposto de importação."),
    ("Estimativa de peso", "/configuracoes?aba=peso",
     "Como o peso é resolvido quando o SKU não tem medida."),
    ("Importar planilha", "/importar",
     "Subir tabela de fornecedor, com conferência antes de gravar."),
    ("Calculadora", "/calculadora",
     "Simular um preço sem criar cotação."),
    ("Amostras", "/admin/amostras",
     "Produtos com amostra, entrada de novas peças e ajuste de contagem com motivo."),
    ("Usuários", "/admin/usuarios",
     "Quem entra, com qual papel e com quais permissões."),
    ("Auditoria", "/admin/trilha",
     "Quem mudou o quê, quando e por quê."),
    ("Saúde do sistema", "/saude",
     "O que está travado no catálogo, e por quê."),
    ("Qualidade da base", "/relatorios/qualidade",
     "Cadastro incompleto e inconsistências do catálogo."),
]


@router.get("/admin", response_class=HTMLResponse)
def hub(request: Request, session: Session = Depends(get_session)):
    """Porta única da administração.

    O usuário não deveria precisar decidir se algo "fica no Admin ou em Configurações".
    Daqui saem todos os caminhos; `/configuracoes` continua existindo e servindo suas abas,
    mas deixou de ser um segundo endereço a memorizar.
    """
    exigir_admin(request)
    from app.models import Produto, Usuario

    return templates.TemplateResponse(request, "admin_hub.html", {
        "active": "admin", "areas": AREAS_ADMIN,
        "resumo": {
            "skus": len(session.exec(select(Produto).where(Produto.ativo == True)).all()),  # noqa: E712
            "usuarios": len(session.exec(
                select(Usuario).where(Usuario.ativo == True)).all()),  # noqa: E712
            "eventos": len(adm.trilha(session, limite=500)),
        },
    })


# ---------------------------------------------------------------------------
# Premissas e versões
# ---------------------------------------------------------------------------
@router.get("/admin/premissas", response_class=HTMLResponse)
def painel(request: Request, session: Session = Depends(get_session)):
    exigir_admin(request)
    premissas = []
    for chave, rotulo, unidade, _tipo in PREMISSAS_EDITAVEIS:
        atual = cfg.premissa(session, chave)
        premissas.append({
            "chave": chave, "rotulo": rotulo, "unidade": unidade,
            "valor": atual.valor_num if atual else None,
            "desde": atual.valid_from if atual else None,
            "fonte": atual.fonte if atual else None,
            "escopo": adm.escopo_da_premissa(session, chave),
            **APRESENTACAO_PREMISSA.get(chave, {}),
        })
    margens = sorted(session.exec(select(MargemRegra)).all(),
                     key=lambda r: (r.prioridade, r.id or 0))
    condicoes = sorted(session.exec(select(CondicaoPagamento)).all(),
                       key=lambda c: (c.ordem, c.versao or 1))
    return templates.TemplateResponse(request, "admin_painel.html", {
        "active": "admin", "premissas": premissas, "margens": margens,
        "condicoes": condicoes, "trilha": adm.trilha(session, limite=25),
        "niveis": {r.id: adm.nivel_da_regra(r) for r in margens},
        "fornecedores": {f.id: f.nome for f in session.exec(select(Fornecedor)).all()},
    })


# ---------------------------------------------------------------------------
# Custo por SKU — o caso central
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# Produtos e custos — governança do catálogo (22/09/2026)
# ---------------------------------------------------------------------------
FILTROS_SITUACAO = [
    ("CONFIRMADO", "Confirmado"), ("REVALIDAR", "A revalidar"),
    ("REVIEW_REQUIRED", "Revisão necessária"), ("A_COTAR", "Sem custo (a cotar)"),
    ("SEM_CUSTO", "Sem custo formado"), ("PRECO_DISPONIVEL", "Preço disponível"),
]


@router.get("/admin/produtos", response_class=HTMLResponse)
def produtos_governanca(request: Request, q: str = "", fornecedor: str = "", familia: str = "",
                        status: str = "", session: Session = Depends(get_session)):
    """O catálogo com o diagnóstico do MOTOR por SKU — e a ação para resolver cada pendência."""
    exigir_admin(request)
    # uma varredura só: os contadores olham o catálogo inteiro, a tabela mostra o filtrado
    # o catálogo INTEIRO: com o limite padrão de 400, o que passasse disso sumia da tela e dos
    # contadores (achado em 15/10/2026, quando o catálogo passou de 400 SKUs ativos)
    todas = gov.listar(session, limite=None)
    contagem = {}
    for l in todas:
        contagem[l.status] = contagem.get(l.status, 0) + 1
    linhas = gov.filtrar(todas, q=q, fornecedor=fornecedor, familia=familia, status=status)
    todos = session.exec(select(Produto).where(Produto.ativo == True)).all()   # noqa: E712
    return templates.TemplateResponse(request, "admin_produtos.html", {
        "active": "admin", "linhas": linhas, "q": q, "fornecedor_filtro": fornecedor,
        "familia_filtro": familia, "status_filtro": status, "contagem": contagem,
        "fornecedores": sorted(session.exec(select(Fornecedor)).all(), key=lambda f: f.nome),
        "familias": sorted({p.familia for p in todos if p.familia}),
        "situacoes": FILTROS_SITUACAO, "hoje": date.today(),
        "pode_editar": bool(getattr(usuario_da_request(request), "gerencia_economia", False)),
    })


@router.get("/admin/produtos/{produto_id}.json")
def produto_governanca(request: Request, produto_id: int, session: Session = Depends(get_session)):
    """O diagnóstico de um SKU, para a tela abrir a ação já sabendo o que falta."""
    exigir_admin(request)
    produto = session.get(Produto, produto_id)
    if produto is None:
        return _erro("SKU não encontrado.", 404)
    return JSONResponse(gov.diagnosticar(session, produto).como_dict())


def _acao_governanca(request, produto_id, session, fazer):
    """Barreira + tratamento comum das ações: só quem gerencia economia, e erro vira 400/409."""
    ator = exigir_economia_gerenciavel(request)
    produto = session.get(Produto, produto_id)
    if produto is None:
        return _erro("SKU não encontrado.", 404)
    try:
        resultado = fazer(produto, ator)
        session.commit()
    except gov.AcaoInvalida as e:
        session.rollback()
        return _erro(str(e))
    except ValueError as e:
        session.rollback()
        return _erro(str(e))
    session.refresh(produto)
    return JSONResponse({**resultado, "diagnostico": gov.diagnosticar(session, produto).como_dict()})


@router.post("/admin/produtos/{produto_id}/peso")
def gov_peso(request: Request, produto_id: int, peso_kg: str = Form(...), tipo: str = Form("REAL KTC"),
             fonte: str = Form(...), documento: str = Form(""), data_ref: str = Form(""),
             motivo: str = Form(...), session: Session = Depends(get_session)):
    return _acao_governanca(request, produto_id, session, lambda p, ator: gov.registrar_peso(
        session, p, peso_kg=peso_kg, tipo=tipo, fonte=fonte, documento=documento or None,
        data_ref=_data(data_ref), motivo=motivo, ator=ator))


@router.post("/admin/produtos/{produto_id}/cotacao-ktc")
def gov_cotacao_ktc(request: Request, produto_id: int, exw_usd: str = Form(...),
                    data_ref: str = Form(...), documento: str = Form(...), fonte: str = Form(...),
                    motivo: str = Form(...), peso_kg: str = Form(""),
                    peso_tipo: str = Form("REAL KTC"), status: str = Form("CONFIRMADO"),
                    observacao: str = Form(""), session: Session = Depends(get_session)):
    return _acao_governanca(request, produto_id, session, lambda p, ator: gov.registrar_exw_ktc(
        session, p, exw_usd=exw_usd, data_ref=_data(data_ref), documento=documento, fonte=fonte,
        motivo=motivo, ator=ator, peso_kg=peso_kg or None, peso_tipo=peso_tipo, status=status,
        observacao=observacao or None))


@router.post("/admin/produtos/{produto_id}/custo-nacional")
def gov_custo_nacional(request: Request, produto_id: int, valor: str = Form(...),
                       base: str = Form("bruto"), data_ref: str = Form(...),
                       documento: str = Form(""), fonte: str = Form(...), motivo: str = Form(...),
                       status: str = Form("CONFIRMADO"), observacao: str = Form(""),
                       session: Session = Depends(get_session)):
    return _acao_governanca(request, produto_id, session, lambda p, ator: gov.registrar_custo_nacional(
        session, p, valor=valor, base=base, data_ref=_data(data_ref), documento=documento or None,
        fonte=fonte, motivo=motivo, ator=ator, status=status, observacao=observacao or None))


@router.post("/admin/produtos/{produto_id}/confirmar")
def gov_confirmar(request: Request, produto_id: int, fonte: str = Form(...),
                  motivo: str = Form(...), documento: str = Form(""),
                  session: Session = Depends(get_session)):
    return _acao_governanca(request, produto_id, session, lambda p, ator: gov.confirmar_referencia(
        session, p, fonte=fonte, motivo=motivo, documento=documento or None, ator=ator))


@router.post("/admin/produtos/{produto_id}/nome")
def gov_nome(request: Request, produto_id: int, nome: str = Form(...), motivo: str = Form(...),
             session: Session = Depends(get_session)):
    return _acao_governanca(request, produto_id, session, lambda p, ator: gov.renomear(
        session, p, nome=nome, motivo=motivo, ator=ator))


@router.post("/admin/produtos/{produto_id}/status")
def gov_status(request: Request, produto_id: int, status: str = Form(...), motivo: str = Form(...),
               fonte: str = Form(""), session: Session = Depends(get_session)):
    return _acao_governanca(request, produto_id, session, lambda p, ator: gov.marcar_status(
        session, p, status=status, motivo=motivo, fonte=fonte, ator=ator))


@router.get("/admin/sku/{produto_id}", response_class=HTMLResponse)
def sku(request: Request, produto_id: int, session: Session = Depends(get_session)):
    """Histórico de versões de um SKU. V1 continua consultável para sempre."""
    exigir_admin(request)
    produto = session.get(Produto, produto_id)
    if produto is None:
        return _erro("SKU não encontrado.", 404)
    versoes = cs.versoes(session, produto_id)
    vigente = cs.referencia_vigente(session, produto_id)
    return templates.TemplateResponse(request, "admin_sku.html", {
        "active": "admin", "produto": produto, "versoes": list(reversed(versoes)),
        "vigente": vigente, "hoje": date.today(),
        "trilha": [t for t in adm.trilha(session, entidade="CustoReferencia", limite=50)
                   if (t.escopo or "").endswith(produto.sku_key or "\0")],
    })


@router.post("/admin/sku/{produto_id}/custo/preview")
def preview_custo(request: Request, produto_id: int, cnet: str = Form(...),
                  status: str = Form(...), fonte: str = Form(...),
                  documento: str = Form(""), valor_bruto: str = Form(""),
                  vigencia: str = Form(""), motivo: str = Form(""),
                  session: Session = Depends(get_session)):
    """O que mudaria. **Não grava.**"""
    exigir_economia_gerenciavel(request)
    try:
        prop = adm.preview_custo_sku(
            session, produto_id, cnet_brl=cnet, status=status, fonte=fonte,
            documento=documento or None, valor_bruto=valor_bruto or None,
            vigente_a_partir_de=_data(vigencia), motivo=motivo or None)
    except adm.DadoInvalido as e:
        return _erro(str(e))
    payload = prop.como_dict()
    if prop.mudancas:
        payload["impacto"] = adm.simular_impacto_custo(session, produto_id, cnet)
    return JSONResponse(payload)


@router.post("/admin/sku/{produto_id}/custo/aplicar")
def aplicar_custo(request: Request, produto_id: int, cnet: str = Form(...),
                  status: str = Form(...), fonte: str = Form(...), token: str = Form(...),
                  documento: str = Form(""), valor_bruto: str = Form(""),
                  vigencia: str = Form(""), motivo: str = Form(""),
                  session: Session = Depends(get_session)):
    """Cria a versão nova. O SKU vizinho não é tocado."""
    ator = exigir_economia_gerenciavel(request)
    try:
        prop = adm.preview_custo_sku(
            session, produto_id, cnet_brl=cnet, status=status, fonte=fonte,
            documento=documento or None, valor_bruto=valor_bruto or None,
            vigente_a_partir_de=_data(vigencia), motivo=motivo or None)
        # O token que o navegador devolve tem de bater com o estado observado AGORA.
        # Recalcular a proposta aqui é o que impede o formulário de carregar um escopo
        # diferente do revisado.
        prop.token = token
        nova = adm.aplicar_custo_sku(
            session, produto_id, prop, ator=ator, cnet_brl=cnet, status=status, fonte=fonte,
            documento=documento or None, valor_bruto=valor_bruto or None,
            vigente_a_partir_de=_data(vigencia), motivo=motivo or None)
        session.commit()
    except adm.ConflitoDeVersao as e:
        session.commit()          # a trilha do conflito fica gravada
        return _erro(str(e), 409)
    except adm.DadoInvalido as e:
        return _erro(str(e))
    if nova is None:
        return JSONResponse({"situacao": adm.NO_OP,
                             "mensagem": "Nada a versionar: o valor já era esse."})
    return JSONResponse({"situacao": "APLICADO", "versao": nova.versao,
                         "vigente_desde": str(nova.valid_from),
                         "mensagem": f"Versão V{nova.versao} criada para {nova.sku_key}."})


# ---------------------------------------------------------------------------
# Premissa global
# ---------------------------------------------------------------------------
@router.post("/admin/premissa/preview")
def preview_premissa(request: Request, chave: str = Form(...), valor: str = Form(...),
                     fonte: str = Form(...), vigencia: str = Form(""),
                     motivo: str = Form(""), session: Session = Depends(get_session)):
    exigir_economia_gerenciavel(request)
    if chave not in {c for c, _r, _u, _t in PREMISSAS_EDITAVEIS}:
        return _erro(f"A premissa '{chave}' não é editável por esta tela.", 403)
    try:
        prop = adm.preview_premissa(session, chave, valor_num=valor, fonte=fonte,
                                    vigente_a_partir_de=_data(vigencia),
                                    motivo=motivo or None)
    except adm.DadoInvalido as e:
        return _erro(str(e))
    return JSONResponse(prop.como_dict())


@router.post("/admin/premissa/aplicar")
def aplicar_premissa(request: Request, chave: str = Form(...), valor: str = Form(...),
                     fonte: str = Form(...), token: str = Form(...),
                     vigencia: str = Form(""), motivo: str = Form(""),
                     session: Session = Depends(get_session)):
    ator = exigir_economia_gerenciavel(request)
    if chave not in {c for c, _r, _u, _t in PREMISSAS_EDITAVEIS}:
        return _erro(f"A premissa '{chave}' não é editável por esta tela.", 403)
    try:
        prop = adm.preview_premissa(session, chave, valor_num=valor, fonte=fonte,
                                    vigente_a_partir_de=_data(vigencia),
                                    motivo=motivo or None)
        prop.token = token
        nova = adm.aplicar_premissa(session, chave, prop, ator=ator, valor_num=valor,
                                    fonte=fonte, vigente_a_partir_de=_data(vigencia),
                                    motivo=motivo or None)
        session.commit()
    except adm.ConflitoDeVersao as e:
        session.commit()
        return _erro(str(e), 409)
    except adm.DadoInvalido as e:
        return _erro(str(e))
    if nova is None:
        return JSONResponse({"situacao": adm.NO_OP, "mensagem": "Valor idêntico ao vigente."})
    return JSONResponse({"situacao": "APLICADO", "vigente_desde": str(nova.valid_from),
                         "mensagem": f"'{chave}' versionada. Alcance: {prop.skus_afetados} SKU(s)."})


# ---------------------------------------------------------------------------
# Margem
# ---------------------------------------------------------------------------
def _escopo_da_form(fornecedor_id: str, familia: str, sku_key: str):
    """Traduz os campos do formulário para o nível da regra — e nada mais."""
    return (int(fornecedor_id) if (fornecedor_id or "").strip() else None,
            (familia or "").strip() or None,
            (sku_key or "").strip() or None)


@router.post("/admin/margem/preview")
def preview_margem(request: Request, margem: str = Form(...), nome: str = Form(...),
                   fonte: str = Form(...), fornecedor_id: str = Form(""),
                   familia: str = Form(""), sku_key: str = Form(""),
                   prioridade: int = Form(50), vigencia: str = Form(""),
                   motivo: str = Form(""), session: Session = Depends(get_session)):
    exigir_economia_gerenciavel(request)
    fid, fam, sku = _escopo_da_form(fornecedor_id, familia, sku_key)
    try:
        prop = adm.preview_margem(session, margem_pct=margem, nome=nome, fornecedor_id=fid,
                                  familia=fam, sku_key=sku, prioridade=prioridade,
                                  fonte=fonte, vigente_a_partir_de=_data(vigencia),
                                  motivo=motivo or None)
    except adm.DadoInvalido as e:
        return _erro(str(e))
    return JSONResponse(prop.como_dict())


@router.post("/admin/margem/aplicar")
def aplicar_margem(request: Request, margem: str = Form(...), nome: str = Form(...),
                   fonte: str = Form(...), token: str = Form(...),
                   fornecedor_id: str = Form(""), familia: str = Form(""),
                   sku_key: str = Form(""), prioridade: int = Form(50),
                   vigencia: str = Form(""), motivo: str = Form(""),
                   session: Session = Depends(get_session)):
    ator = exigir_economia_gerenciavel(request)
    fid, fam, sku = _escopo_da_form(fornecedor_id, familia, sku_key)
    try:
        prop = adm.preview_margem(session, margem_pct=margem, nome=nome, fornecedor_id=fid,
                                  familia=fam, sku_key=sku, prioridade=prioridade,
                                  fonte=fonte, vigente_a_partir_de=_data(vigencia),
                                  motivo=motivo or None)
        prop.token = token
        nova = adm.aplicar_margem(session, prop, ator=ator, margem_pct=margem, nome=nome,
                                  fornecedor_id=fid, familia=fam, sku_key=sku,
                                  prioridade=prioridade, fonte=fonte,
                                  vigente_a_partir_de=_data(vigencia), motivo=motivo or None)
        session.commit()
    except adm.ConflitoDeVersao as e:
        session.commit()
        return _erro(str(e), 409)
    except adm.DadoInvalido as e:
        return _erro(str(e))
    if nova is None:
        return JSONResponse({"situacao": adm.NO_OP, "mensagem": "Margem idêntica à vigente."})
    return JSONResponse({"situacao": "APLICADO", "regra_id": nova.id,
                         "mensagem": f"Regra criada no nível {prop.escopo} "
                                     f"— alcança {prop.skus_afetados} SKU(s)."})


# ---------------------------------------------------------------------------
# Trilha
# ---------------------------------------------------------------------------
@router.get("/admin/trilha", response_class=HTMLResponse)
def ver_trilha(request: Request, entidade: str = "",
               session: Session = Depends(get_session)):
    exigir_admin(request)
    return templates.TemplateResponse(request, "admin_trilha.html", {
        "active": "admin", "entidade": entidade,
        "linhas": adm.trilha(session, entidade=entidade or None, limite=200),
    })


# ---------------------------------------------------------------------------
# Itens da Tabela de preços fora do catálogo (12/11/2026)
# ---------------------------------------------------------------------------
@router.get("/admin/catalogo-tabela", response_class=HTMLResponse)
def catalogo_tabela(request: Request, cadastrados: str = "", session: Session = Depends(get_session)):
    """Prévia dos itens da Tabela de preços (KTC 20/10 e capas Decor) que ainda não são SKU — sem gravar nada."""
    from app import catalogo_tabela as ct
    exigir_economia_gerenciavel(request)
    linhas = ct.previa(session)
    session.rollback()
    return templates.TemplateResponse(request, "admin_catalogo_tabela.html", {
        "active": "admin", "linhas": linhas, "faltam": sum(1 for x in linhas if x.produto_id is None),
        "problemas": [x for x in linhas if not x.ok], "cadastrados": cadastrados,
    })


@router.post("/admin/catalogo-tabela/cadastrar")
def catalogo_tabela_cadastrar(request: Request, session: Session = Depends(get_session)):
    """Cria os SKUs que faltam (caminho da calculadora + cotação KTC registrada), numa transação só."""
    from fastapi.responses import RedirectResponse
    from app import catalogo_tabela as ct
    ator = exigir_economia_gerenciavel(request)
    problemas = [f"{x.codigo}: B2B {x.b2b} ≠ tabela {x.b2b_tabela}" for x in ct.previa(session) if not x.ok]
    session.rollback()
    if problemas:
        return _erro("Prévia com diferença — nada foi cadastrado: " + "; ".join(problemas), 409)
    try:
        resultado = ct.cadastrar(session, ator)
        session.commit()
    except (gov.AcaoInvalida, ValueError) as e:
        session.rollback()
        return _erro(str(e))
    return RedirectResponse(url=f"/admin/catalogo-tabela?cadastrados={len(resultado['criados'])}",
                            status_code=303)


# ---------------------------------------------------------------------------
# Rascunho com premissa desatualizada
# ---------------------------------------------------------------------------
@router.get("/admin/cotacao/{cotacao_id}/premissas")
def premissas_do_rascunho(request: Request, cotacao_id: int,
                          session: Session = Depends(get_session)):
    """Detecta — e **só** detecta. Nada é recalculado por abrir esta rota."""
    exigir_admin(request)
    from app.models import Cotacao, CotacaoItem
    cot = session.get(Cotacao, cotacao_id)
    if cot is None:
        return _erro("Cotação não encontrada.", 404)
    itens = session.exec(select(CotacaoItem)
                         .where(CotacaoItem.cotacao_id == cotacao_id)).all()
    return JSONResponse(adm.premissas_desatualizadas(session, cot, itens))
