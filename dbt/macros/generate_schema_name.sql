-- A "macro" is a reusable function. dbt calls this one to name each model's schema.

{# Use +schema as-is (dim, fact, serving) instead of dbt's default <target>_<custom>. #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ custom_schema_name | trim if custom_schema_name else target.schema }}
{%- endmacro %}
