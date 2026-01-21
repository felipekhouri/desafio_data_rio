"""
SQL Generator Node.

Uses LLM to generate BigQuery SQL from natural language questions.
"""

import re

from ..state import AgentState
from ..debug import debug_log
from ...llm import get_llm_client


# Table schemas embedded for prompt context
SCHEMA_CHAMADO = """
Table: datario.adm_central_atendimento_1746.chamado
Description: Service requests (chamados) from Rio de Janeiro's 1746 citizen hotline.
Partitioned by: data_particao (DATE) - ALWAYS filter on this column for efficiency.

Columns:
- id_chamado (STRING): Unique identifier of the request
- id_origem_ocorrencia (STRING): Origin identifier
- data_inicio (DATETIME): Opening date (when operator registered)
- data_fim (DATETIME): Closing date (when resolved or deemed unresolvable)
- id_bairro (STRING): Neighborhood ID where the event occurred (JOIN with bairro table)
- id_territorialidade (STRING): Territoriality ID (region with specific responsible org)
- id_logradouro (STRING): Street ID
- numero_logradouro (INTEGER): Door number
- id_unidade_organizacional (STRING): Executing organization ID
- nome_unidade_organizacional (STRING): Executing organization name (e.g., COMLURB)
- id_unidade_organizacional_mae (STRING): Parent organization ID
- unidade_organizacional_ouvidoria (STRING): 1 if made to Ombudsman, 0 otherwise
- categoria (STRING): Category (Serviço, informação, sugestão, elogio, reclamação, crítica)
- id_tipo (STRING): Type ID (e.g., Iluminação pública)
- tipo (STRING): Type name
- id_subtipo (STRING): Subtype ID (e.g., Reparo de lâmpada apagada)
- subtipo (STRING): Subtype name
- status (STRING): Status (Fechado com solução, Não constatado, Aberto, Fechado de Ofício, Sem possibilidade de atendimento, Em Andamento, Cancelado, Fechado com informação, Fechado com providências, Pendente)
- longitude (FLOAT): Event longitude
- latitude (FLOAT): Event latitude
- data_particao (DATE): Partition column - ALWAYS use in WHERE clause
"""

SCHEMA_BAIRRO = """
Table: datario.dados_mestres.bairro
Description: Master data for Rio de Janeiro neighborhoods.

Columns:
- id_bairro (STRING): Unique neighborhood ID (use to JOIN with chamado.id_bairro)
- nome (STRING): Neighborhood name
- id_area_planejamento (STRING): Planning area ID
- id_regiao_planejamento (STRING): Planning region ID
- nome_regiao_planejamento (STRING): Planning region name
- id_regiao_administrativa (STRING): Administrative region ID
- nome_regiao_administrativa (STRING): Administrative region name
- subprefeitura (STRING): Subprefecture name
- area (FLOAT): Area in square meters
- perimetro (FLOAT): Perimeter in meters
"""


SQL_GENERATOR_PROMPT = f"""You are a BigQuery SQL expert for Rio de Janeiro city data.

Generate a valid, efficient BigQuery SQL query based on the user's question.

{SCHEMA_CHAMADO}

{SCHEMA_BAIRRO}

## CRITICAL RULES (you MUST follow ALL of these):

1. **SELECT only** - Never use INSERT, UPDATE, DELETE, DROP, CREATE, ALTER, TRUNCATE
2. **No SELECT *** - Always specify explicit column names
3. **Date filter required** - ALWAYS filter on `data_particao` for the chamado table
4. **Use aggregations** - For counting, summing, averaging questions, use COUNT, SUM, AVG, etc.
5. **JOIN for neighborhoods** - When the question mentions a neighborhood name (bairro), JOIN with `datario.dados_mestres.bairro` using `id_bairro`
6. **LIMIT non-aggregated queries** - If not aggregating, add LIMIT 100
7. **Use proper date functions** - For relative dates, use CURRENT_DATE() and DATE_SUB/DATE_ADD
8. **Column names in Portuguese** - The data is in Portuguese, match accordingly

## LOOKUP MECHANISM (optional, use when categorical values are uncertain):

If you are UNSURE about categorical values (status, tipo, subtipo, categoria, nome_unidade_organizacional), you MAY perform ONE lookup query BEFORE generating the final query.

**When to use lookup:**
- When guessing exact values for status, tipo, subtipo, categoria, etc.
- When the user's term might not exactly match database values (e.g., "iluminação" vs "Iluminação Pública")

**Lookup query rules:**
- Must start with comment: -- LOOKUP
- Use DISTINCT to find valid values
- Use LIKE or LOWER() for fuzzy matching
- MUST filter by date to keep query small
- MUST use LIMIT (typically 10-20)
- Example: `-- LOOKUP\nSELECT DISTINCT tipo FROM chamado WHERE LOWER(tipo) LIKE '%ilumina%' AND data_particao >= DATE_SUB(CURRENT_DATE(), INTERVAL 7 DAY) LIMIT 10`

**After lookup:**
- You will receive the lookup results
- You MUST then generate the FINAL query using exact values from lookup
- You MUST NOT generate another lookup

**IMPORTANT:** If lookup was already performed, you will see lookup_result in context. Use those exact values in your final query.

## Date examples:
- "última semana" → data_particao >= DATE_SUB(CURRENT_DATE(), INTERVAL 7 DAY)
- "último mês" → data_particao >= DATE_SUB(CURRENT_DATE(), INTERVAL 1 MONTH)
- "este ano" → data_particao >= DATE_TRUNC(CURRENT_DATE(), YEAR)
- "janeiro de 2024" → data_particao BETWEEN '2024-01-01' AND '2024-01-31'

## JOIN example:
When user asks about a specific neighborhood like "Copacabana":
```sql
SELECT c.tipo, COUNT(*) as total
FROM `datario.adm_central_atendimento_1746.chamado` c
JOIN `datario.dados_mestres.bairro` b ON c.id_bairro = b.id_bairro
WHERE b.nome = 'Copacabana'
  AND c.data_particao >= DATE_SUB(CURRENT_DATE(), INTERVAL 30 DAY)
GROUP BY c.tipo
ORDER BY total DESC
```

## Response format:
Return ONLY the SQL query, no explanation, no markdown code blocks, just raw SQL.
"""


def sql_generator(state: AgentState) -> AgentState:
    """
    LangGraph node: Generate SQL from natural language question.

    Uses LLM to translate the user's question into a BigQuery SQL query,
    following strict guardrails for safety and efficiency.

    Can generate a lookup query first (if categorical values are uncertain),
    then use lookup results to generate the final query.

    Args:
        state: Current agent state with 'resolved_question' or 'question' field.

    Returns:
        Updated state with 'sql' and 'is_lookup' fields.
    """
    # Use resolved_question from Router (always present for data queries)
    question = state.get("resolved_question", "")
    lookup_used = state.get("lookup_used", False)
    lookup_result = state.get("lookup_result", [])

    # Build prompt with lookup context if available
    prompt = SQL_GENERATOR_PROMPT
    if lookup_used and lookup_result:
        lookup_context = f"\n\n## LOOKUP RESULTS:\n\nYou previously performed a lookup query. Results:\n{lookup_result}\n\nUse these EXACT values in your final query. Do NOT perform another lookup."
        prompt = prompt + lookup_context

    llm = get_llm_client()

    raw_response = llm.generate(question, prompt)
    debug_log("SQL Generator LLM Raw Response", raw_response)

    response = raw_response.strip()

    # Strip markdown code blocks if present (LLM may wrap SQL in ```sql ... ```)
    sql = re.sub(r"^```(?:sql)?\s*", "", response, flags=re.IGNORECASE)
    sql = re.sub(r"\s*```$", "", sql)
    sql = sql.strip()

    # Detect if this is a lookup query
    is_lookup = sql.upper().startswith("-- LOOKUP") and not lookup_used

    # Remove the -- LOOKUP comment if present
    if is_lookup:
        sql = re.sub(r"^--\s*LOOKUP\s*\n", "", sql, flags=re.IGNORECASE)
        debug_log("SQL Generator", "Detected LOOKUP query")

    # Update graph path
    graph_path = state.get("graph_path", [])
    graph_path.append("sql_generator")

    return {
        **state,
        "sql": sql,
        "is_lookup": is_lookup,
        "graph_path": graph_path,
    }
