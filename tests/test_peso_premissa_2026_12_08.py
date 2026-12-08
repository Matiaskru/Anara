"""Peso de PREMISSA APROVADA pelo proprietário (08/12/2026) — libera compromisso firme sem o peso da KTC.

Decisão do Matias (sessão de 08/12): "pode subir sem o peso ainda, faz uma premissa ai comparando e bomba"; no
cartão escolheu "Destravar já nas 8" (colchas e mantas térmicas N93–N100, cotação KTC ANARA24112026, sem peso).
A premissa é área × g/m² (a régua do sistema); nas mantas fleece R024–R026 a KTC informou de 2% a 17% acima disso,
o que mexe menos de R$ 1,40 no CNET por peça. O preço da Tabela de preços não muda.

O que vale: só o tipo novo destrava (`PREMISSA APROVADA`, só OWNER, com fonte e motivo, auditado); o aviso fica no
Admin e na memória; peso ESTIMADO comum, peso por analogia e EXW de fórmula continuam como antes.
"""
from datetime import date

import pytest
from sqlmodel import select

from app import catalogo_tabela as ct
from app import governanca_produtos as gov
from app import pricing_service as ps
from app import tabela_precos as tp
from app import workflow_service as ws
from app.models import AuditLog, Produto
from app.peso import AVISO_PREMISSA, PREMISSA_APROVADA
from conftest import _novo_usuario
from tests.crisis.conftest import add_item, nova_cotacao

FONTE = ("Premissa aprovada pelo Matias em 08/12/2026: área × g/m² (KTC não informou o peso; nas mantas fleece "
         "R024–R026 a KTC informou 2% a 17% acima da fórmula)")
MOTIVO = "Liberar venda sem o peso da KTC — decisão do Matias 08/12/2026; trocar pelo peso real quando vier"


def _colcha(session, dono, sufixo, codigo="N93"):
    """Colcha KTC montada e registrada pelo caminho do cadastro (cotação registrada, peso estimado pela régua).

    Chave própria por teste (sufixo), para não mexer no SKU da tabela que outros testes cadastram. A data da cotação
    é a de hoje, para o frescor não envelhecer o teste."""
    dados = ct.carregar_2026_12_08()
    it = next(i for i in dados["ktc"]["itens"] if i["codigo"] == codigo)
    chave = it["sku_key"] + sufixo
    p = session.exec(select(Produto).where(Produto.sku_key == chave)).first()
    if p is not None:
        return p, it
    p = ct.produto_novo_colcha(session, it, dados["ktc"])
    p.sku_key = chave
    session.add(p)
    session.flush()
    gov.registrar_exw_ktc(session, p, exw_usd=it["exw_usd"], data_ref=date.today(),
                          documento=dados["ktc"]["documento"], fonte=ct.fonte(it, dados["ktc"]),
                          motivo="teste: cotação da colcha", ator=dono)
    session.commit()
    return p, it


def _status_motor(session, p):
    custo, mem = ps.custo_para_precificar(session, p)
    return ps.status_canonico_do_custo(custo, mem), custo, mem


def test_premissa_aprovada_confirma_e_avisa_sem_mudar_preco(session):
    dono = _novo_usuario("OWNER")
    p, it = _colcha(session, dono, " · teste premissa 1")
    regua = it["largura_cm"] * it["comprimento_cm"] / 10000 * it["gsm"] / 1000
    assert p.peso_tipo == "ESTIMADO" and p.peso_kg == pytest.approx(regua)
    assert ps.status_do_produto(session, p) == "ESTIMADO"
    with pytest.raises(gov.AcaoInvalida):                      # peso estimado: não confirma
        gov.confirmar_referencia(session, p, fonte="conferido", motivo="teste", ator=dono)
    session.rollback()
    cen = ps.cenario_padrao_catalogo(session)
    b2b_antes = ps.memoria_do_preco(session, p, cen)["b2b"]["preco_b2b"]
    _, cnet_antes, _ = _status_motor(session, p)

    r = gov.registrar_peso(session, p, peso_kg=p.peso_kg, tipo=PREMISSA_APROVADA, fonte=FONTE,
                           documento="QUOTATION ANARA24112026", data_ref=date(2026, 12, 8), motivo=MOTIVO, ator=dono)
    session.commit()
    assert r["tipo"] == PREMISSA_APROVADA
    status, cnet, mem = _status_motor(session, p)
    assert status == "CONFIRMADO" and cnet == cnet_antes        # mesmo peso: mesmo custo
    assert mem["peso"]["tipo"] == PREMISSA_APROVADA and mem.get("peso_premissa_aprovada")
    assert not mem.get("peso_estimado_proprio") and any(AVISO_PREMISSA in a for a in mem["avisos"])
    peso = ps.peso_do_produto(session, p)
    assert peso.tipo == PREMISSA_APROVADA and float(peso.peso_kg) == pytest.approx(regua)   # nunca "REAL KTC"
    # a referência vigente (ESTIMADO) ainda manda até confirmar — confirmar agora é aceito
    assert ps.status_do_produto(session, p) == "ESTIMADO"
    gov.confirmar_referencia(session, p, fonte=FONTE, motivo=MOTIVO, ator=dono)
    session.commit()
    assert ps.status_do_produto(session, p) == "CONFIRMADO"
    linha = gov.diagnosticar(session, p)
    assert linha.peso_situacao == "PREMISSA" and linha.como_dict()["peso_tipo"] == PREMISSA_APROVADA
    assert any(AVISO_PREMISSA in x for x in linha.pendencias)   # aviso visível no Admin
    assert ps.memoria_do_preco(session, p, cen)["b2b"]["preco_b2b"] == b2b_antes
    acoes = [a.acao for a in session.exec(select(AuditLog).where(AuditLog.entidade_id == p.id,
                                                                 AuditLog.entidade == "Produto")).all()]
    assert "REGISTRAR_PESO" in acoes and "CONFIRMAR_REFERENCIA" in acoes


def test_so_o_proprietario_aprova_e_exige_fonte_e_motivo(session):
    dono = _novo_usuario("OWNER")
    p, _ = _colcha(session, dono, " · teste premissa 2")
    for papel in ("ADMIN", "VENDEDOR_INTERNO"):
        with pytest.raises(gov.AcaoInvalida, match="proprietário"):
            gov.registrar_peso(session, p, peso_kg=1.5876, tipo=PREMISSA_APROVADA, fonte=FONTE, documento=None,
                               data_ref=None, motivo=MOTIVO, ator=_novo_usuario(papel))
        session.rollback()
    for fonte, motivo in (("", MOTIVO), (FONTE, " ")):
        with pytest.raises(gov.AcaoInvalida):
            gov.registrar_peso(session, p, peso_kg=1.5876, tipo=PREMISSA_APROVADA, fonte=fonte, documento=None,
                               data_ref=None, motivo=motivo, ator=dono)
        session.rollback()
    with pytest.raises(gov.AcaoInvalida, match="inválido"):
        gov.registrar_peso(session, p, peso_kg=1.5876, tipo="PREMISSA", fonte=FONTE, documento=None,
                           data_ref=None, motivo=MOTIVO, ator=dono)
    session.rollback()
    session.refresh(p)
    assert p.peso_tipo == "ESTIMADO"


def test_estimado_comum_analogia_e_formula_continuam_bloqueando(session):
    dono = _novo_usuario("OWNER")
    p, _ = _colcha(session, dono, " · teste premissa 3")
    # registrar de novo um peso ESTIMADO comum não destrava
    gov.registrar_peso(session, p, peso_kg=1.6, tipo="ESTIMADO", fonte="estimativa", documento=None,
                       data_ref=None, motivo="teste", ator=dono)
    session.commit()
    assert _status_motor(session, p)[0] == "ESTIMADO"
    with pytest.raises(gov.AcaoInvalida):
        gov.confirmar_referencia(session, p, fonte="conferido", motivo="teste", ator=dono)
    session.rollback()
    # a marca de premissa não neutraliza as outras marcas de proxy
    base = {"net_fonte": ps.CUSTO_DERIVADO_AGORA, "peso_premissa_aprovada": True}
    assert ps.status_canonico_do_custo(100, base) == "CONFIRMADO"
    assert ps.status_canonico_do_custo(100, {**base, "peso_por_analogia": True}) == "ESTIMADO"
    assert ps.status_canonico_do_custo(100, {**base, "exw_calculado_pelo_motor": True}) == "ESTIMADO"
    assert ps.status_canonico_do_custo(100, {**base, "peso_estimado_proprio": True}) == "ESTIMADO"


def test_compromisso_firme_libera_depois_da_premissa_confirmada(session):
    dono = _novo_usuario("OWNER")
    p, _ = _colcha(session, dono, " · teste premissa 4")
    cot = nova_cotacao(session)
    antigo = add_item(session, cot, p)                         # formado com custo ESTIMADO
    assert antigo.status_custo_item == "ESTIMADO"
    assert any("ESTIMADO" in m for m in ws.validar_compromisso_firme(session, cot).impedimentos)
    gov.registrar_peso(session, p, peso_kg=p.peso_kg, tipo=PREMISSA_APROVADA, fonte=FONTE, documento=None,
                       data_ref=date(2026, 12, 8), motivo=MOTIVO, ator=dono)
    gov.confirmar_referencia(session, p, fonte=FONTE, motivo=MOTIVO, ator=dono)
    session.commit()
    # o item antigo continua dizendo como o preço se formou, mas a reconfirmação o libera
    assert not any("ESTIMADO" in m for m in ws.validar_compromisso_firme(session, cot).impedimentos)
    novo_cot = nova_cotacao(session)
    novo = add_item(session, novo_cot, p)
    assert novo.status_custo_item == "CONFIRMADO" and not getattr(novo, "confirmation_pending", False)
    assert not any("ESTIMADO" in m for m in ws.validar_compromisso_firme(session, novo_cot).impedimentos)


def test_previa_do_catalogo_e_tabela_nao_mudam(session):
    """A prévia de /admin/catalogo-tabela segue ok e a Tabela de preços é a mesma (preço fixo, nada a recalcular)."""
    assert all(l.ok for l in ct.previa(session))
    assert tp.preco_b2b("N93", "São Paulo", False, "30") == 216.84
    assert tp.preco_b2b("N98", "São Paulo", False, "30") == 345.55
