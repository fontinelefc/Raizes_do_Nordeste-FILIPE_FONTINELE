import json

from sqlalchemy.orm import Session

from app.models.enums import OrigemAcao
from app.models.registro_auditoria import RegistroAuditoria
from app.nucleo.seguranca import Credencial

# Tipo do token → quem aparece como ator. O token_pedido (D46) é de um cliente anônimo: sem id.
ATOR_DO_TOKEN = {"FUNCIONARIO": OrigemAcao.FUNCIONARIO, "CLIENTE": OrigemAcao.CLIENTE, "PEDIDO": OrigemAcao.CLIENTE}


def _json(detalhes: dict | None) -> dict | None:
    """Decimal, time, datetime e enumerações viram texto, como na API."""
    if detalhes is None:
        return None
    return json.loads(json.dumps(detalhes, default=lambda valor: getattr(valor, "value", str(valor))))


class AuditoriaService:
    def __init__(self, sessao: Session) -> None:
        self.sessao = sessao

    def registrar(
        self,
        acao: str,
        entidade: str,
        entidade_id: int | None,
        *,
        ator: Credencial | None = None,
        origem: OrigemAcao | None = None,
        unidade_id: int | None = None,
        detalhes: dict | None = None,
        ip: str | None = None,
    ) -> None:
        """Grava um registro. Quem agiu vem do token (``ator``) ou, sem token, de ``origem`` (SISTEMA, GATEWAY)."""
        if ator is not None:
            ator_tipo = ATOR_DO_TOKEN[ator.tipo]
            ator_id = None if ator.tipo == "PEDIDO" else ator.id
        else:
            ator_tipo, ator_id = origem or OrigemAcao.SISTEMA, None
        self.sessao.add(
            RegistroAuditoria(
                ator_tipo=ator_tipo,
                ator_id=ator_id,
                acao=acao,
                entidade=entidade,
                entidade_id=entidade_id,
                unidade_id=unidade_id,
                detalhes=_json(detalhes),
                ip_origem=ip,
            )
        )
        self.sessao.flush()
