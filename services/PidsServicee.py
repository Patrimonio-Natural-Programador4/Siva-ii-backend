import logging
from sqlalchemy.orm import Session

from dto.PidsDTO import PidsBase, PidsListDTO

from dto.ResponseRequest import ResponseRequest
from entity.Pidss import Pids
from repository import PidsRepositoryy

def listar(db: Session) -> list[PidsBase]:
    pids = PidsRepositoryy.listar(db)
    return [
        PidsBase(
            id=int(m.id),
            pad_id=int(m.pad_id),
            name=m.name,
            description = m.description,
            color= m.color,
            pad= m.pad.name if m.pad else None,
            eur_usd_rate = float(m.eur_usd_rate),
            usd_cop_rate = float(m.usd_cop_rate),
            eur_cop_rate = float(m.eur_cop_rate),
            sicof_code   = m.sicof_code
        )
        for m in pids
    ]

