import logging
from typing import Optional, List
from sqlalchemy.orm import Session
from entity.contracts import Contracts
from entity.contract_types import ContractTypes
from entity.programs import Programs
from entity.pillars import Pillars
from entity.expense_categories import ExpenseCategories
from entity.purchase_types import PurchaseTypes
from exceptions import PruebaCreationError, PruebaNotFoundError
from sqlalchemy import BigInteger, Integer, String, cast, column, func
from sqlalchemy.dialects.postgresql import ARRAY
from dto.ContractsDTO import ContractListSP

DEFAULT_CONTRACT_CODE_PREFIX = "VA"
_LIST_CONTRACTS_COLUMNS = tuple(
    field for field in ContractListSP.model_fields if field != "total_registros"
)


def _apply_code_prefix_filter(query, code_prefix: Optional[str] = DEFAULT_CONTRACT_CODE_PREFIX):
    if code_prefix and code_prefix.strip():
        prefix = code_prefix.strip()
        pattern = prefix if "%" in prefix else f"{prefix}%"
        return query.filter(Contracts.code.like(pattern))
    return query


def listar(db: Session) -> list[Contracts]:
    try:
        return db.query(Contracts).order_by(Contracts.id.desc()).all()
    except Exception as e:
        logging.error(f"Failed to list Contracts: {str(e)}")
        raise PruebaNotFoundError(str(e))


def crear(contrato: Contracts, db: Session) -> Contracts:
    try:
        db.add(contrato)
        db.commit()
        db.refresh(contrato)
        return contrato
    except Exception as e:
        db.rollback()
        logging.error(f"Failed to create Contracts: {str(e)}")
        raise PruebaCreationError(str(e))


def obtener_por_id(id: int, db: Session) -> Contracts | None:
    try:
        return db.query(Contracts).filter(Contracts.id == id).first()
    except Exception as e:
        logging.error(f"Failed to get Contracts by id: {str(e)}")
        raise PruebaNotFoundError(str(e))


def obtener_por_codigo(codigo: str, db: Session) -> Contracts | bool:
    try:
        return db.query(Contracts).filter(Contracts.code.ilike(codigo.strip())).first()
    except Exception as e:
        logging.error(f"Failed to get Contracts by code: {str(e)}")
        return False


def actualizar(contrato: Contracts, db: Session) -> Contracts:
    try:
        db.commit()
        db.refresh(contrato)
        return contrato
    except Exception as e:
        db.rollback()
        logging.error(f"Failed to update Contracts: {str(e)}")
        raise PruebaCreationError(str(e))


def eliminar(contrato: Contracts, db: Session) -> bool:
    try:
        db.delete(contrato)
        db.commit()
        return True
    except Exception as e:
        db.rollback()
        logging.error(f"Failed to delete Contracts: {str(e)}")
        raise PruebaCreationError(str(e))


def listar_contracts_sp(
    db: Session,
    p_contract_id: Optional[int] = None,
    p_years: Optional[List[int]] = None,
    p_contract_type_ids: Optional[List[int]] = None,
    p_pillar_ids: Optional[List[int]] = None,
    p_program_ids: Optional[List[int]] = None,
    p_expense_category_ids: Optional[List[int]] = None,
    p_purchase_type_ids: Optional[List[int]] = None,
    p_search: Optional[str] = None,
    p_page: int = 1,
    p_page_size: int = 20,
) -> List[ContractListSP]:
    try:
        sp = func.public.list_contracts(
            cast(p_contract_id, BigInteger),
            cast(p_years, ARRAY(Integer)),
            cast(p_contract_type_ids, ARRAY(Integer)),
            cast(p_pillar_ids, ARRAY(Integer)),
            cast(p_program_ids, ARRAY(Integer)),
            cast(p_expense_category_ids, ARRAY(Integer)),
            cast(p_purchase_type_ids, ARRAY(Integer)),
            cast(p_search, String),
            cast(p_page, Integer),
            cast(p_page_size, Integer),
        ).table_valued(*[column(name) for name in _LIST_CONTRACTS_COLUMNS])

        result = db.query(sp).all()

        return [
            ContractListSP(
                **row._mapping,
                total_registros=row.total_records,
            )
            for row in result
        ]
    except Exception as e:
        logging.error(f"Failed to fetch contracts: {str(e)}")
        raise PruebaNotFoundError(str(e))


def obtener_tipos_contrato(
    db: Session,
    code_prefix: Optional[str] = DEFAULT_CONTRACT_CODE_PREFIX,
):
    try:
        query = db.query(ContractTypes.id, ContractTypes.name, ContractTypes.color).join(
            Contracts, Contracts.contract_type_id == ContractTypes.id
        )
        return (
            _apply_code_prefix_filter(query, code_prefix)
            .distinct()
            .order_by(ContractTypes.name.asc())
            .all()
        )
    except Exception as e:
        logging.error(f"Failed to fetch contract types: {str(e)}")
        raise PruebaNotFoundError(str(e))


def obtener_programas(
    db: Session,
    code_prefix: Optional[str] = DEFAULT_CONTRACT_CODE_PREFIX,
):
    try:
        query = db.query(Programs.id, Programs.name).join(
            Contracts, Contracts.program_id == Programs.id
        )
        return (
            _apply_code_prefix_filter(query, code_prefix)
            .distinct()
            .order_by(Programs.name.asc())
            .all()
        )
    except Exception as e:
        logging.error(f"Failed to fetch contract programs: {str(e)}")
        raise PruebaNotFoundError(str(e))


def obtener_pilares(
    db: Session,
    code_prefix: Optional[str] = DEFAULT_CONTRACT_CODE_PREFIX,
):
    try:
        query = db.query(Pillars.id, Pillars.name, Pillars.color).join(
            Contracts, Contracts.pillar_id == Pillars.id
        )
        return (
            _apply_code_prefix_filter(query, code_prefix)
            .distinct()
            .order_by(Pillars.id.asc())
            .all()
        )
    except Exception as e:
        logging.error(f"Failed to fetch contract pillars: {str(e)}")
        raise PruebaNotFoundError(str(e))


def obtener_categorias_gasto(
    db: Session,
    code_prefix: Optional[str] = DEFAULT_CONTRACT_CODE_PREFIX,
):
    try:
        query = db.query(ExpenseCategories.id, ExpenseCategories.name).join(
            Contracts, Contracts.expense_category_id == ExpenseCategories.id
        )
        return (
            _apply_code_prefix_filter(query, code_prefix)
            .distinct()
            .order_by(ExpenseCategories.name.asc())
            .all()
        )
    except Exception as e:
        logging.error(f"Failed to fetch contract expense categories: {str(e)}")
        raise PruebaNotFoundError(str(e))


def obtener_tipos_compra(
    db: Session,
    code_prefix: Optional[str] = DEFAULT_CONTRACT_CODE_PREFIX,
):
    try:
        query = db.query(PurchaseTypes.id, PurchaseTypes.name, PurchaseTypes.color).join(
            Contracts, Contracts.purchase_type_id == PurchaseTypes.id
        )
        return (
            _apply_code_prefix_filter(query, code_prefix)
            .distinct()
            .order_by(PurchaseTypes.name.asc())
            .all()
        )
    except Exception as e:
        logging.error(f"Failed to fetch contract purchase types: {str(e)}")
        raise PruebaNotFoundError(str(e))


def obtener_anios_contratos(
    db: Session,
    code_prefix: Optional[str] = DEFAULT_CONTRACT_CODE_PREFIX,
) -> List[int]:
    try:
        query = db.query(Contracts.year).filter(Contracts.year.isnot(None))
        result = (
            _apply_code_prefix_filter(query, code_prefix)
            .distinct()
            .order_by(Contracts.year.desc())
            .all()
        )
        return [row[0] for row in result if row[0] is not None]
    except Exception as e:
        logging.error(f"Failed to fetch contract years: {str(e)}")
        raise PruebaNotFoundError(str(e))