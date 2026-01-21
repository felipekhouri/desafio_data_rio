# Project Specification — GenAI Data Analyst Agent (Data.Rio / BigQuery)

## 1. Project Overview

This project implements an autonomous **GenAI-powered Data Analyst Agent** capable of answering natural language questions about public service requests (1746) from the City of Rio de Janeiro.

The agent translates user questions into **safe, optimized BigQuery SQL queries**, executes them against the `datario` public datasets, and synthesizes results into clear natural language answers.

The solution is designed to demonstrate:
- Strong agent architecture design
- Explicit orchestration using **LangGraph**
- Safe and efficient SQL generation
- Robust error handling and retries
- Clear separation between reasoning, execution, and response synthesis

---

## 2. High-Level Architecture

The system is implemented as a **stateful LangGraph workflow**, where each node represents a well-defined responsibility.

**Key design principles:**
- Nodes are **functions**, not necessarily LLM calls
- LLMs are used only where reasoning or language understanding is required
- Deterministic logic is preferred for validation and safety
- Clear separation of concerns between nodes

---

## 3. Core Agent Workflow (LangGraph)

The agent graph must contain **at least the following nodes**:

### 3.1 Intent Router

**Responsibility:**
Determine whether the user input:
- Requires data access (analytical question)
- Is purely conversational (greeting, small talk, unrelated question)

**Behavior:**
- If conversational → route to `ChatResponder`
- If data-related → route to `SQLGenerator`

**Important:**
- The router does **not** answer the user directly
- It only decides the next step in the graph

---

### 3.2 Chat Responder

**Responsibility:**
Handle conversational or non-analytical inputs.

**Characteristics:**
- Uses an LLM
- No database access
- Returns a direct natural language response in **Portuguese**
- Keeps responses polite, concise, and user-friendly

---

### 3.3 SQL Generator

**Responsibility:**
Generate a valid, efficient **BigQuery SQL query** from a natural language question.

**Constraints & Guardrails:**
- Only `SELECT` queries are allowed
- `SELECT *` is forbidden
- Aggregations must be used when appropriate
- Must always filter by date when querying large tables
- Must use `data_particao` when applicable
- Must use explicit column names
- Must generate `JOIN`s with `datario.dados_mestres.bairro` when the question mentions neighborhoods

**Inputs:**
- User question
- Table schemas (provided explicitly, not inferred)
- Query guidelines and cost constraints

**Outputs:**
- Raw SQL string (not executed here)

---

### 3.4 SQL Validator (Deterministic)

**Responsibility:**
Validate the generated SQL **before execution**.

**Validation Rules (non-exhaustive):**
- Query starts with `SELECT`
- No `INSERT`, `UPDATE`, `DELETE`, `DROP`, `CREATE`
- No `SELECT *`
- Presence of date filter for large tables
- Tables referenced are explicitly allowed
- Query size and complexity are reasonable

**Design Choice:**
- This node is **deterministic**
- No LLM call is used here
- If validation fails, control is returned to `SQLGenerator` with error context

---

### 3.5 SQL Executor

**Responsibility:**
Execute validated SQL against BigQuery.

**Behavior:**
- Uses `google-cloud-bigquery`
- Executes only after validation success
- Captures and handles execution errors
- Returns results as a structured object (e.g., Pandas DataFrame or list of dicts)

**Failure Handling:**
- If execution fails due to syntax or schema mismatch:
  - Return error to `SQLGenerator` for retry
- Retry attempts must be **bounded** (e.g., max 2–3 attempts)

---

### 3.6 Response Synthesizer

**Responsibility:**
Convert raw query results into a clear, human-readable answer.

**Characteristics:**
- Uses an LLM
- Receives:
  - Original user question
  - Structured query results
- Produces:
  - A concise explanation in **Portuguese**
  - Explicit numbers, rankings, or summaries
  - Graceful handling of empty results

---

## 4. Data Sources

### 4.1 Service Requests (1746)

- Table: `datario.adm_central_atendimento_1746.chamado`
- Key characteristics:
  - Millions of rows
  - Partitioned by `data_particao`
  - Requires careful filtering to avoid excessive costs

### 4.2 Neighborhoods

- Table: `datario.dados_mestres.bairro`
- Used for:
  - Enriching service request data
  - Joining neighborhood names

---

## 5. Language & Localization

- **Code:** English
- **Docstrings:** English
- **README / Specs:** English
- **Agent final responses:** Portuguese (Brazil)

This separation reflects production engineering standards while respecting the local user context.

---

## 6. Error Handling & Robustness

The agent must:
- Handle ambiguous questions by asking for clarification
- Retry SQL generation when validation or execution fails
- Stop after a bounded number of retries
- Return clear failure messages when resolution is not possible

---

## 7. Differentiation & Advanced Design Choices

This project intentionally goes beyond a naive “LLM → SQL → Answer” flow.

**Differentials include:**
- Explicit LangGraph orchestration
- Deterministic SQL validation
- Bounded retry logic
- Cost-aware query generation
- Clear separation between reasoning, validation, execution, and synthesis
- Architectural clarity documented in README

---

## 8. Implementation Phases (Recommended)

1. **Phase 1:** Minimal graph with Router + SQLExecutor ping
2. **Phase 2:** SQLGenerator + Validator (no LLM retries yet)
3. **Phase 3:** Retry loop and error handling
4. **Phase 4:** Response synthesis and conversational handling
5. **Phase 5:** Documentation and architectural explanation

---

## 9. Non-Goals

- Fine-tuning models
- Complex UI or frontend
- Full conversational memory across sessions

---

## 10. Success Criteria

The agent must correctly answer all provided test questions while:
- Generating safe, efficient SQL
- Avoiding unnecessary data processing
- Demonstrating architectural maturity and clarity

---

## 11. Final Notes

This specification is the **single source of truth** for implementation.

Any code written must align with the architectural intent described here, prioritizing:
- clarity over cleverness
- robustness over shortcuts
- explicit design over implicit behavior