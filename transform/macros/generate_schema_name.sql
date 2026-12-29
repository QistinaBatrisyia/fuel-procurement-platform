{# Use the schema name as written (silver), not dbt's default (dbt_silver) #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ custom_schema_name or target.schema }}
{%- endmacro %}
