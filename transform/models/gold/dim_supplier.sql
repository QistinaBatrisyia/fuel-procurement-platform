select supplier_id, supplier_name, category, payment_terms_days
from {{ ref('suppliers') }}
