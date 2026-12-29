-- Bad price rows, kept with the reason so a person can fix the source file.

select
    original_supplier_name,
    item_id,
    item_name,
    original_price,
    effective_from,
    reject_reason,
    _source,
    _loaded_at
from {{ ref('supplier_prices_checked') }}
where reject_reason is not null
