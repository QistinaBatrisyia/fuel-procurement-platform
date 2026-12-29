-- Clean every price row, and write down what is wrong with the bad ones.

with cleaned as (

    select
        lower(trim(supplier_name)) as clean_name,
        trim(item_id) as item_id,
        trim(item_name) as item_name,

        -- 'RM 6,000.00' becomes 6000.00
        nullif(regexp_replace(agreed_unit_price, '[^0-9.-]', '', 'g'), '')
            ::numeric(12, 2) as agreed_unit_price,

        -- Dates typed as text are day first: '01/07/2026' is 1 July
        case
            when effective_from like '%/%'
                then to_date(effective_from, 'DD/MM/YYYY')
            else left(effective_from, 10)::date
        end as effective_from,

        supplier_name as original_supplier_name,
        agreed_unit_price as original_price,
        _source,
        _loaded_at
    from {{ source('bronze', 'excel_supplier_prices') }}

),

matched as (

    -- Correct known spelling mistakes, then find the supplier's ID
    select
        cleaned.*,
        suppliers.supplier_id,
        suppliers.supplier_name
    from cleaned
    left join {{ ref('supplier_name_fixes') }} as fixes
        on cleaned.clean_name = fixes.wrong_name
    left join {{ source('bronze', 'db_suppliers') }} as suppliers
        on coalesce(fixes.correct_name, cleaned.clean_name)
            = lower(trim(suppliers.supplier_name))

),

numbered as (

    -- The same supplier, item and date should appear only once
    select
        *,
        row_number() over (
            partition by supplier_id, item_id, effective_from
            order by agreed_unit_price nulls last, _loaded_at
        ) as copy_number
    from matched

)

select
    *,
    case
        when supplier_id is null then 'supplier not recognised'
        when item_id is null then 'item is missing'
        when effective_from is null then 'date is missing'
        when agreed_unit_price is null then 'price is missing'
        when agreed_unit_price <= 0 then 'price is not above zero'
        when copy_number > 1 then 'duplicate row'
    end as reject_reason
from numbered
