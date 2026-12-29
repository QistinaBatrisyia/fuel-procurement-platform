select
    supplier_id,
    trim(supplier_name) as supplier_name,
    trim(category) as category,
    payment_terms_days::integer as payment_terms_days
from {{ source('bronze', 'db_suppliers') }}
