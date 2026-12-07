"""O que a cotação NOVA já traz preenchido: sinal de 30% e o frete pela cidade do cliente (07/12/2026).

Pedidos do Matias (07/12/2026):

- "O pagamento a gente vai pedir 30% de sinal sempre, e o restante fica em outras vezes." → a cotação nasce com
  "Possui sinal / entrada" marcado em 30%; a condição escolhida vale para o saldo (`payment_terms.encargo_com_sinal`).
  Decisão dele na mesma conversa: o preço continua o da Tabela de preços da condição do saldo
  (`pricing_service.b2b_da_tabela_fixa` deixou de excluir o sinal). A vendedora pode desmarcar ou mudar.
- "Só São Paulo capital a gente não ia cobrar frete; do resto do Brasil vamos cobrar do cliente separado." →
  cliente em São Paulo capital: "Anara entrega" com frete incluso (CIF, valor 0, confirmado — o mesmo estado que a
  caixa "Frete incluso" grava). Resto do Brasil: "Frete cobrado à parte" (`TipoFrete.a_parte`): a proposta diz que
  o frete é cobrado à parte, sem valor, fora do total, e não trava a emissão. A vendedora pode mudar.

Só na CRIAÇÃO: cotação existente, revisão (copia a anterior) e quem informa sinal/frete explicitamente não mudam.
A cidade vem do cadastro do cliente ("Cidade/UF"). Na dúvida (sem cidade, "São Paulo" sem a UF, outra grafia), não é
capital: a cotação nasce com o frete à parte — entregar de graça por engano custa dinheiro; o contrário a vendedora
corrige na tela.
"""
import re
import unicodedata
from datetime import datetime
from typing import Optional

from app.models import TipoFrete

#: fração do total paga à vista como sinal, sem encargo
SINAL_PADRAO = 0.30
OBS_FRETE_INCLUSO_SP = "Frete incluso — entrega em São Paulo capital"


def _sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)).lower()


def e_sao_paulo_capital(cidade_uf: Optional[str]) -> bool:
    """"São Paulo/SP", "São Paulo - SP", "Sao Paulo, SP", "São Paulo/São Paulo" → True. "São Paulo" sozinho → False
    (pode ser o estado); "Campinas/SP", "Guarulhos - SP" → False."""
    partes = [p.strip() for p in re.split(r"[/,\-–—|]", _sem_acento(cidade_uf or "")) if p.strip()]
    if len(partes) != 2:
        return False
    cidade, uf = (" ".join(p.split()) for p in partes)
    return cidade == "sao paulo" and uf in ("sp", "sao paulo")


def aplicar_na_cotacao_nova(cotacao, cliente, *, ator_email: Optional[str] = None,
                            sinal_informado: bool = False, frete_informado: bool = False) -> None:
    """Preenche sinal e frete da cotação recém-montada (antes do primeiro `flush`). Não grava nada sozinho."""
    if not sinal_informado:
        cotacao.percentual_sinal = SINAL_PADRAO
    if frete_informado:
        return
    if e_sao_paulo_capital(getattr(cliente, "cidade_uf", None)):
        cotacao.freight_type = TipoFrete.cif.value
        cotacao.freight_valor = 0.0
        cotacao.freight_manual_confirmado = True
        cotacao.freight_manual_por = ator_email or "sistema"
        cotacao.freight_manual_em = datetime.utcnow()
        cotacao.freight_manual_obs = OBS_FRETE_INCLUSO_SP
    else:
        cotacao.freight_type = TipoFrete.a_parte.value
        cotacao.freight_valor = None
        cotacao.freight_manual_confirmado = False
