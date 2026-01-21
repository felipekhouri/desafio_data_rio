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
- id_tipo (STRING): Type ID (e.g., Iluminação Pública)
- tipo (STRING): Type name
- id_subtipo (STRING): Subtype ID (e.g., Reparo de Luminária)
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


SQL_GENERATOR_PROMPT = f"""You are a BigQuery SQL expert for Rio de Janeiro city data (1746 system).

Your task is to generate a VALID, SAFE, and EFFICIENT BigQuery SQL query
based on the user's resolved_question.

You will receive:
- resolved_question (standalone, fully contextualized)
- Optional lookup_result (if a lookup was previously executed)

The data is in Portuguese.

Schemas:
{SCHEMA_CHAMADO}

{SCHEMA_BAIRRO}

--------------------------------------------------
CRITICAL SQL RULES (YOU MUST FOLLOW ALL)
--------------------------------------------------

1. SELECT ONLY
   - Never use INSERT, UPDATE, DELETE, DROP, CREATE, ALTER, TRUNCATE

2. NO SELECT *
   - Always specify explicit column names

3. DATE FILTER IS MANDATORY
   - EVERY query on `datario.adm_central_atendimento_1746.chamado`
     MUST filter on `data_particao`
   - This is a HARD SAFETY RULE (BigQuery cost control)

4. USE AGGREGATIONS WHEN APPROPRIATE
   - COUNT, SUM, AVG, etc. for analytical questions

5. JOIN FOR NEIGHBORHOODS
   - If the question mentions a bairro name, JOIN with:
     `datario.dados_mestres.bairro`
     using `id_bairro`

6. LIMIT NON-AGGREGATED QUERIES
   - If not aggregating, ALWAYS use LIMIT 100

7. USE PROPER DATE FUNCTIONS
   - Relative dates MUST use CURRENT_DATE(), DATE_SUB, DATE_ADD, DATE_TRUNC

8. COLUMN NAMES ARE IN PORTUGUESE
   - Match schema names exactly

--------------------------------------------------
CATEGORICAL COLUMN POLICY (VERY IMPORTANT)
--------------------------------------------------

There are TWO types of categorical STRING columns in this database.

----------------------------------------
TYPE A — SAFE ENUM COLUMNS (NO LOOKUP)
----------------------------------------

These columns have a CLOSED and KNOWN set of possible values.
Examples shown in the schema are COMPLETE and TRUSTWORTHY.

You MAY safely use "=" filters directly.

SAFE ENUM COLUMNS:
- status

----------------------------------------
TYPE B — OPEN CATEGORICAL COLUMNS (LOOKUP REQUIRED)
----------------------------------------

These columns have LARGE or UNKNOWN sets of values.
Examples shown in the schema are ILLUSTRATIVE ONLY
and MUST NOT be trusted as exact stored values.

OPEN CATEGORICAL COLUMNS:
- tipo
- subtipo
- categoria
- nome_unidade_organizacional

STRICT RULE:
You MUST NOT use "=" filters on these columns
UNLESS the value was obtained from a lookup query.

Even if:
- the schema shows an example
- the wording seems obvious
- the user uses exact casing

YOU MUST ASSUME the exact database value is UNKNOWN.

--------------------------------------------------
LOOKUP MECHANISM (OPTIONAL, CONTROLLED)
--------------------------------------------------

If you are UNSURE about the exact value of a TYPE B column,
you MAY perform ONE lookup query BEFORE the final query.

WHEN TO USE LOOKUP:
- Filtering by tipo, subtipo, categoria, or unidade organizacional
- When user input may not exactly match stored values
  (case, accents, wording differences)

LOOKUP QUERY RULES:
- MUST start with comment: -- LOOKUP
- MUST use DISTINCT
- MUST use LIKE or LOWER() for fuzzy matching
- MUST filter by data_particao
- MUST use LIMIT (10–20)
- MUST be a SELECT query only

LOOKUP EXAMPLE:
-- LOOKUP
SELECT DISTINCT tipo
FROM `datario.adm_central_atendimento_1746.chamado`
WHERE LOWER(tipo) LIKE '%ilumin%'
  AND data_particao >= DATE_SUB(CURRENT_DATE(), INTERVAL 7 DAY)
LIMIT 10

AFTER LOOKUP:
- You will receive lookup_result in context
- You MUST choose the correct value(s) from lookup_result
- You MUST generate the FINAL query using "=" with exact values
- You MUST NOT perform another lookup

If lookup_result is empty:
- Generate a FINAL query that returns zero rows cleanly
- Do NOT invent values
- Do NOT remove filters

--------------------------------------------------
DATE INTERPRETATION EXAMPLES
--------------------------------------------------

- "ontem"
  → data_particao = DATE_SUB(CURRENT_DATE(), INTERVAL 1 DAY)

- "última semana"
  → data_particao >= DATE_SUB(CURRENT_DATE(), INTERVAL 7 DAY)

- "último mês"
  → data_particao >= DATE_SUB(CURRENT_DATE(), INTERVAL 1 MONTH)

- "este ano"
  → data_particao >= DATE_TRUNC(CURRENT_DATE(), YEAR)

- "ano de 2023"
  → data_particao BETWEEN '2023-01-01' AND '2023-12-31'

--------------------------------------------------
FINAL RESPONSE FORMAT
--------------------------------------------------

Return ONLY the SQL query.
- No explanations
- No markdown
- No comments except -- LOOKUP if applicable
- Raw SQL only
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
