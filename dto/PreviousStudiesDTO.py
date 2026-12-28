# DTO ESTUDIOS PREVIOS


from typing import Optional
from pydantic import BaseModel, Field
from datetime import datetime, date
from decimal import Decimal
from uuid import UUID
from dto.AgreementsProductsDTO import ObjetivoDTO
from dto.DisbursementsDTO import DesembolsoDTO
from dto.AportesEiDTO import AporteEiBase, AporteEiCreate
from dto.FuentesDTO import AporteFpnBase, AporteFpnCreate
from dto.EjecucionAportesDTO import EjecucionAporte
from dto.RisksDTO import RiesgoTemporal
from dto.FuentesDTO import AporteFpnBase, AporteFpnCreate
from dto.agreement_coreDTO import AgreementCoreDTO


class PreviousStudiesBase(BaseModel):
    aportes_fpn: list[AporteFpnBase] | None = None
    ejecucion_aportes: list[EjecucionAporte] | None = None
    id: Optional[int] = None
    precedents: Optional[str] = None
    justification: Optional[str] = None
    scope: Optional[str] = None
    overall_objective: Optional[str] = None
    term: Optional[str] = None
    obligations: Optional[str] = None
    supervisor: Optional[str] = None
    contact_ei: Optional[str] = None
    participants_ei: Optional[str] = None
    user_session: Optional[int] = None
    create_date: Optional[datetime] = None
    total_value: Optional[int] = None
    contributions_ei: Optional[int] = None
    total_value_executes_fpn: Optional[int] = None
    total_value_executes_ei: Optional[int] = None
    # cap_assessments_state: Optional[str] = None
    prev_studies_state: Optional[str] = None
    previous_studies_states_id: Optional[int] = None
    app_request: Optional[str] = None
    implementer_id: Optional[int] = None
    implementers: Optional[str] = None
    persons: Optional[str] = None
    persons_id: Optional[int] = None
    capacity_assessment: Optional[str] = None
    capacity_assessment_id: Optional[int] = None
    capacity_assessment_guid: Optional[UUID] = None
    capacity_implementer_id: Optional[int] = None
    capacity_implementer_name: Optional[str] = None
    contributions_fpn: Optional[int] = None
    estimated_term: Optional[str] = None
    programs: Optional[str] = None
    program_id: Optional[int] = None
    codde: Optional[str] = None
    approval_request_id: Optional[int] = None
    guid: Optional[UUID] = None
    modality_id: Optional[int] = None
    agreement_type_id: Optional[int] = None
    agreement_type: Optional[str] = None
    modality: Optional[str] = None
    guid: Optional[UUID] = None
    agreetment_id: Optional[int] = None
    objetivos: list[dict] | None = None
    desembolsos: list[dict] | None = None
    framework_agreement_id: Optional[int] = None
    framework_agreement: Optional[str] = None
    aportes_ei: list[AporteEiBase] | None = Field(
        default=None,
        description="Aportes temporales EI del estudio, con los datos de la entidad.",
    )
    aportes_fpn: list[AporteFpnBase] | None = None

    department: Optional[str] = None
    municipality: Optional[str] = None
    village: Optional[str] = None
    have_aatis: Optional[bool] = None
    aatis: Optional[str] = None
    councils: Optional[str] = None
    resguardo: Optional[str] = None
    region_id: Optional[int] = None
    depto_id: Optional[int] = None
    cores: list[AgreementCoreDTO] | None = None
    hectares: Optional[float] = None
    beneficiaries: Optional[int] = None

    class Config:
        from_attributes = True


class PreviousStudiesCreate(BaseModel):
    riesgos: list[RiesgoTemporal] | None = None
    aportes_fpn: list[AporteFpnCreate] | None = None
    ejecucion_aportes: list[EjecucionAporte] | None = Field(
        default=None,
        description="Distribucion por adquisicion y entidad. La suma de cada fila debe igualar su aporte FPN.",
    )
    id: Optional[int] = None
    precedents: Optional[str] = None
    justification: Optional[str] = None
    scope: Optional[str] = None
    overall_objective: Optional[str] = None
    term: Optional[str] = None
    obligations: Optional[str] = None
    supervisor: Optional[str] = None
    contact_ei: Optional[str] = None
    participants_ei: Optional[str] = None
    user_session: Optional[int] = None
    create_date: Optional[datetime] = None
    total_value: Optional[int] = None
    contributions_ei: Optional[int] = None
    total_value_executes_fpn: Optional[int] = None
    total_value_executes_ei: Optional[int] = None
    # capacity_assessments_states_id: Optional[int] = None
    previous_studies_states_id: Optional[int] = None
    implementer_id: Optional[int] = None
    persons: Optional[str] = None
    persons_id: Optional[int] = None
    capacity_assessment_id: Optional[int] = None
    capacity_assessment: Optional[str] = None
    aproval_request: Optional[str] = None
    approval_request_id: Optional[int] = None
    contributions_fpn: Optional[int] = None
    estimated_term: Optional[str] = None
    program_id: Optional[int] = None
    guid: Optional[UUID] = None
    # code:Optional[str]=None
    enviar_aprobacion: Optional[bool] = False
    modality_id: Optional[int] = None
    agreement_type_id: Optional[int] = None
    objetivos: list[ObjetivoDTO] | None = None
    desembolsos: list[DesembolsoDTO] | None = None
    framework_agreement_id: Optional[int] = None
    is_specifi_minute: Optional[bool] = None
    aportes_ei: list[AporteEiCreate] | None = Field(
        default=None,
        description="Reemplaza los aportes EI: null u omitido conserva los existentes; [] los elimina. No modifica aportes FPN.",
    )
    aportes_fpn: list[AporteFpnCreate] | None = None
    department: Optional[str] = None
    municipality: Optional[str] = None
    village: Optional[str] = None
    have_aatis: Optional[bool] = None
    aatis: Optional[str] = None
    councils: Optional[str] = None
    resguardo: Optional[str] = None
    region_id: Optional[int] = None
    cores: list[AgreementCoreDTO] | None = None

    hectares: Optional[float] = Field(default=None, ge=0)
    beneficiaries: Optional[int] = Field(default=None, ge=0)


class PreviousStudiesListDTO(BaseModel):
    id: Optional[int] = None
    precedents: Optional[str] = None
    justification: Optional[str] = None
    scope: Optional[str] = None
    overall_objective: Optional[str] = None
    term: Optional[str] = None
    obligations: Optional[str] = None
    supervisor: Optional[str] = None
    user_session: Optional[int] = None
    create_date: Optional[datetime] = None
    total_value: Optional[int] = None
    contributions_ei: Optional[int] = None
    total_value_executes_fpn: Optional[int] = None
    total_value_executes_ei: Optional[int] = None
    prev_studies_state: Optional[str] = None
    previous_studies_states_id: Optional[int] = None
    implementer_id: Optional[int] = None
    implementer: Optional[str] = None
    persons: Optional[str] = None
    persons_email: Optional[str] = None
    persons_id: Optional[int] = None
    capacity_assessment_id: Optional[int] = None
    capacity_assessment: Optional[str] = None
    aproval_request: Optional[str] = None
    approval_request_id: Optional[int] = None
    contributions_fpn: Optional[int] = None
    estimated_term: Optional[str] = None
    program_id: Optional[int] = None
    program_name: Optional[str] = None
    codde: Optional[str] = None
    guid: Optional[UUID] = None
    pending_my_approval: Optional[bool] = None
    user_id: Optional[int] = None
    guid_msft: Optional[UUID] = None
    step_order_actual_request: Optional[int] = None
    guid_msft_adjustment: Optional[UUID] = None
    total_records: Optional[int] = None
    modality_id: Optional[int] = None
    agreement_type_id: Optional[int] = None
    agreement_type: Optional[str] = None
    modality: Optional[str] = None

    # CAMPOS AGREGADOS
    previous_study_id: Optional[int] = None
    code_agreements: Optional[str] = None
    rol: Optional[str] = None
    implementadora: Optional[str] = None
    fecha_crea: Optional[datetime] = None
    fecha_aprobacion: Optional[datetime] = None
    pilar: Optional[str] = None
    lider_pilar: Optional[str] = None
    usuario: Optional[str] = None
    estado_aprobacion: Optional[str] = None
    id_capacity_state_id: Optional[int] = None
    capacity_state: Optional[str] = None

    class Config:
        from_attributes = True
