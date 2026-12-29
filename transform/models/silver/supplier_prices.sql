-- Good price rows only, with the dates each price was valid.

select
    supplier_id || '-' || item_id || '-' || effective_from as price_id,
    supplier_id,
    supplier_name,
    item_id,
    item_name,
    agreed_unit_price,
    effective_from as valid_from,

    -- A price ends the day before the next one starts
    lead(effective_from) over (
        partition by supplier_id, item_id
        order by effective_from
    ) - 1 as valid_to
from {{ ref('supplier_prices_checked') }}
where reject_reason is null
