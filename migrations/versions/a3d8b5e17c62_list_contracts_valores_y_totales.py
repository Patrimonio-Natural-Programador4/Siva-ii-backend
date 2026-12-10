"""list_contracts_valores_y_totales

Revision ID: a3d8b5e17c62
Revises: 9b42d1f83c21
Create Date: 2026-11-27 16:50:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = 'a3d8b5e17c62'
down_revision: Union[str, Sequence[str], None] = '9b42d1f83c21'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute("""
    DROP FUNCTION IF EXISTS public.list_contracts(
        integer, character varying, integer, integer, bigint
    );
    DROP FUNCTION IF EXISTS public.list_contracts(
        bigint, integer[], integer[], integer[], integer[], integer[], integer[], character varying, integer, integer
    );

    CREATE OR REPLACE FUNCTION public.list_contracts(
        p_contract_id BIGINT DEFAULT NULL,
        p_years INTEGER[] DEFAULT NULL,
        p_contract_type_ids INTEGER[] DEFAULT NULL,
        p_pillar_ids INTEGER[] DEFAULT NULL,
        p_program_ids INTEGER[] DEFAULT NULL,
        p_expense_category_ids INTEGER[] DEFAULT NULL,
        p_purchase_type_ids INTEGER[] DEFAULT NULL,
        p_search VARCHAR DEFAULT NULL,
        p_page INTEGER DEFAULT 1,
        p_page_size INTEGER DEFAULT 20
    )
    RETURNS TABLE (
        id BIGINT,
        code VARCHAR,
        description TEXT,
        year INTEGER,
        start_contract_date DATE,
        end_contract_date DATE,
        subscription_date DATE,
        policy_date DATE,
        final_date DATE,
        early_settlement_date DATE,
        identification_type VARCHAR,
        identification_number VARCHAR,
        bank_code VARCHAR,
        bank_account VARCHAR,
        address_line_1 VARCHAR,
        address_line_2 VARCHAR,
        mobile_phone VARCHAR,
        program_id BIGINT,
        program_name VARCHAR,
        contract_type_id BIGINT,
        contract_type_name VARCHAR,
        contract_type_code VARCHAR,
        contract_type_color VARCHAR,
        pillar_id BIGINT,
        pillar_name VARCHAR,
        pillar_color VARCHAR,
        expense_category_id BIGINT,
        expense_category_name VARCHAR,
        purchase_type_id BIGINT,
        purchase_type_name VARCHAR,
        purchase_type_color VARCHAR,
        contract_id BIGINT,
        terms_reference_id BIGINT,
        is_currency_usd BOOLEAN,
        policy_approval BOOLEAN,
        observations TEXT,
        causes_early_termination TEXT,
        sharepoint_code_new VARCHAR,
        functions_and_activities TEXT,
        dibursement TEXT,
        monthly_time DOUBLE PRECISION,
        final_duration DOUBLE PRECISION,
        value NUMERIC,
        initial_value NUMERIC,
        final_value NUMERIC,
        total_adition NUMERIC,
        released_resource NUMERIC,
        last_dibursement INTEGER,
        dibursement_value NUMERIC,
        total_value NUMERIC,
        accumulated_value NUMERIC,
        remaining_value NUMERIC,
        settle_value NUMERIC,
        apropiado_contrato NUMERIC,
        grand_total_value NUMERIC,
        grand_accumulated_value NUMERIC,
        grand_remaining_value NUMERIC,
        created_at TIMESTAMP,
        updated_at TIMESTAMP,
        total_records INTEGER
    )
    LANGUAGE sql
    STABLE
    AS $$
        WITH filtered_contracts AS (
            SELECT
                c.*,
                COUNT(*) OVER()::INTEGER AS total_records,
                SUM(COALESCE(c.value, 0)) OVER()::NUMERIC AS grand_total_value,
                SUM(COALESCE(c.accumulated_value, 0)) OVER()::NUMERIC AS grand_accumulated_value,
                SUM(COALESCE(c.remaining_value, 0)) OVER()::NUMERIC AS grand_remaining_value
            FROM public.contracts c
            WHERE
                c.code LIKE 'VA%'
                AND (p_contract_id IS NULL OR c.id = p_contract_id)
                AND (COALESCE(cardinality(p_years), 0) = 0 OR c.year = ANY(p_years))
                AND (
                    COALESCE(cardinality(p_contract_type_ids), 0) = 0
                    OR c.contract_type_id = ANY(p_contract_type_ids)
                    OR (0 = ANY(p_contract_type_ids) AND c.contract_type_id IS NULL)
                )
                AND (
                    COALESCE(cardinality(p_pillar_ids), 0) = 0
                    OR c.pillar_id = ANY(p_pillar_ids)
                    OR (0 = ANY(p_pillar_ids) AND c.pillar_id IS NULL)
                )
                AND (
                    COALESCE(cardinality(p_program_ids), 0) = 0
                    OR c.program_id = ANY(p_program_ids)
                    OR (0 = ANY(p_program_ids) AND c.program_id IS NULL)
                )
                AND (
                    COALESCE(cardinality(p_expense_category_ids), 0) = 0
                    OR c.expense_category_id = ANY(p_expense_category_ids)
                    OR (0 = ANY(p_expense_category_ids) AND c.expense_category_id IS NULL)
                )
                AND (
                    COALESCE(cardinality(p_purchase_type_ids), 0) = 0
                    OR c.purchase_type_id = ANY(p_purchase_type_ids)
                    OR (0 = ANY(p_purchase_type_ids) AND c.purchase_type_id IS NULL)
                )
                AND (
                    p_search IS NULL
                    OR BTRIM(p_search) = ''
                    OR c.code ILIKE '%' || BTRIM(p_search) || '%'
                    OR c.description::TEXT ILIKE '%' || BTRIM(p_search) || '%'
                )
            ORDER BY c.id ASC
            LIMIT CASE WHEN p_page IS NULL OR p_page < 1 THEN NULL ELSE p_page_size END
            OFFSET CASE WHEN p_page IS NULL OR p_page < 1 THEN 0 ELSE (p_page - 1) * p_page_size END
        ),
        distinct_contract_rubros AS (
            SELECT DISTINCT
                a.contractt_id AS contract_id,
                COALESCE(ru.rubros, a.rubro_id::TEXT) AS rubro_code
            FROM public.acquisitions a
            JOIN filtered_contracts fc ON fc.id = a.contractt_id
            LEFT JOIN public.rubros ru ON ru.id = a.rubro_id
            WHERE COALESCE(ru.rubros, a.rubro_id::TEXT) IS NOT NULL
        ),
        max_year AS (
            SELECT
                r.rubros AS rubro_code,
                MAX(kv.key)::INTEGER AS max_yr
            FROM public.rubros r
            CROSS JOIN LATERAL jsonb_each_text(
                CASE
                    WHEN r.json_rubros IS NOT NULL
                         AND jsonb_typeof((r.json_rubros::jsonb -> 0) -> 'rubros') = 'object'
                    THEN (r.json_rubros::jsonb -> 0) -> 'rubros'
                    ELSE '{}'::jsonb
                END
            ) AS kv
            WHERE kv.value <> ''
              AND kv.key ~ '^[0-9]+$'
              AND EXISTS (
                  SELECT 1
                  FROM distinct_contract_rubros dcr
                  WHERE dcr.rubro_code = r.rubros
              )
            GROUP BY r.rubros
        ),
        rubro_apropiado AS (
            SELECT
                m.rubro_code,
                COALESCE(SUM(h.apropiation), 0)::NUMERIC AS apropiado_total
            FROM max_year m
            JOIN public.hws h ON h.rubro = m.rubro_code AND h.year = m.max_yr
            GROUP BY m.rubro_code
        ),
        apropiado_por_contrato AS (
            SELECT
                dcr.contract_id,
                COALESCE(SUM(ra.apropiado_total), 0)::NUMERIC AS apropiado_contrato
            FROM distinct_contract_rubros dcr
            LEFT JOIN rubro_apropiado ra ON ra.rubro_code = dcr.rubro_code
            GROUP BY dcr.contract_id
        )
        SELECT
            c.id::BIGINT,
            c.code::VARCHAR,
            c.description::TEXT,
            c.year::INTEGER,
            c.start_contract_date::DATE,
            c.end_contract_date::DATE,
            c.subscription_date::DATE,
            c.policy_date::DATE,
            c.final_date::DATE,
            c.early_settlement_date::DATE,
            c.identification_type::TEXT::VARCHAR,
            c.identification_number::TEXT::VARCHAR,
            c.bank_code::VARCHAR,
            c.bank_account::VARCHAR,
            c.address_line_1::VARCHAR,
            c.address_line_2::VARCHAR,
            c.mobile_phone::VARCHAR,
            c.program_id::BIGINT,
            pr.name::VARCHAR AS program_name,
            c.contract_type_id::BIGINT,
            ct.name::VARCHAR AS contract_type_name,
            ct.code::VARCHAR AS contract_type_code,
            ct.color::VARCHAR AS contract_type_color,
            c.pillar_id::BIGINT,
            pi.name::VARCHAR AS pillar_name,
            pi.color::VARCHAR AS pillar_color,
            c.expense_category_id::BIGINT,
            ec.name::VARCHAR AS expense_category_name,
            c.purchase_type_id::BIGINT,
            pt.name::VARCHAR AS purchase_type_name,
            pt.color::VARCHAR AS purchase_type_color,
            c.contract_id::BIGINT,
            c.terms_reference_id::BIGINT,
            COALESCE(c.is_currency_usd, FALSE)::BOOLEAN AS is_currency_usd,
            COALESCE(c.policy_approval, FALSE)::BOOLEAN AS policy_approval,
            c.observations::TEXT,
            c.causes_early_termination::TEXT,
            c.sharepoint_code_new::VARCHAR,
            c.functions_and_activities::TEXT,
            c.dibursement::TEXT,
            c.monthly_time::DOUBLE PRECISION,
            c.final_duration::DOUBLE PRECISION,
            c.value::NUMERIC AS value,
            c.initial_value::NUMERIC AS initial_value,
            c.final_value::NUMERIC AS final_value,
            c.total_adition::NUMERIC AS total_adition,
            c.released_resource::NUMERIC AS released_resource,
            c.last_dibursement::INTEGER,
            c.dibursement_value::NUMERIC AS dibursement_value,
            c.value::NUMERIC AS total_value,
            c.accumulated_value::NUMERIC AS accumulated_value,
            c.remaining_value::NUMERIC AS remaining_value,
            COALESCE(cl_agg.settle_value, 0)::NUMERIC AS settle_value,
            COALESCE(apc.apropiado_contrato, 0)::NUMERIC AS apropiado_contrato,
            c.grand_total_value,
            c.grand_accumulated_value,
            c.grand_remaining_value,
            c.created_at::TIMESTAMP,
            c.updated_at::TIMESTAMP,
            c.total_records
        FROM filtered_contracts c
        LEFT JOIN public.programs pr ON pr.id = c.program_id
        LEFT JOIN public.contract_types ct ON ct.id = c.contract_type_id
        LEFT JOIN public.pillars pi ON pi.id = c.pillar_id
        LEFT JOIN public.expense_categories ec ON ec.id = c.expense_category_id
        LEFT JOIN public.purchase_types pt ON pt.id = c.purchase_type_id
        LEFT JOIN LATERAL (
            SELECT SUM(cl.settle_value)::NUMERIC AS settle_value
            FROM public.contract_line cl
            WHERE cl.contract_id = c.id
        ) cl_agg ON TRUE
        LEFT JOIN apropiado_por_contrato apc ON apc.contract_id = c.id
        ORDER BY c.id ASC;
    $$;
    """)


def downgrade() -> None:
    """Downgrade schema."""
    op.execute("""
    DROP FUNCTION IF EXISTS public.list_contracts(
        bigint, integer[], integer[], integer[], integer[], integer[], integer[], character varying, integer, integer
    );
    """)
