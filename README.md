# Data Rio 1746 Agent 🏙️

Conversational AI agent for querying Rio de Janeiro’s **1746 citizen service request data** using natural language.

This project was built for the **Data Rio Challenge** and focuses on correctness, simplicity, cost safety, and real conversational behavior — without brittle heuristics.

***

## 📌 Overview

The agent allows users to ask questions in Portuguese about municipal service requests (*chamados*) and receive accurate, data-backed answers.

Examples:
- “Quantos chamados de iluminação foram abertos ontem na Barra?”
- “E em Copacabana?”
- “Quais os tipos mais frequentes?”

The system understands follow-ups, preserves context, enforces BigQuery safety constraints, and avoids unnecessary complexity.

***

## 🧠 Core Idea: Router-as-Brain

Instead of splitting logic across multiple heuristic components (follow-up detector, intent classifier, clarification manager), **all reasoning is centralized in a single Router LLM call**.

The Router:
- Receives the **user message + recent chat history**
- Decides **what to do next**
- Returns one of three outcomes:
  - `chat` → conversational response
  - `ambiguous` → clarification question
  - `data` → fully resolved, SQL-ready question

There is **no deterministic follow-up detection** (no regex, no keyword rules).
Context is handled the same way humans do: by reading the conversation.

***

## 🏗️ Architecture Overview

The agent is implemented as a **LangGraph state machine** with conditional routing and typed state management. The graph below shows the complete execution flow:

```mermaid
graph TD;
	__start__ --> router_intent;
	router_intent -.-> sql_generator;
	router_intent -.-> __end__;
	sql_generator --> sql_validator;
	sql_validator --> sql_executor;
	sql_executor -.-> sql_generator;
	sql_executor -.-> response_synthesizer;
	response_synthesizer --> __end__;
```

**Flow explanation:**
- Entry point is always the **Router**
- Conditional edges route based on intent (`chat`/`ambiguous` → END, `data` → SQL pipeline)
- SQL Executor can route back to Generator for lookup queries
- All other flows are linear (generator → validator → executor → synthesizer)

### LangGraph Nodes Explained

#### **1. Router (`router_intent`)**

**Purpose:** Central reasoning engine that classifies user intent and decides how to proceed.

**Input:**
- User question
- Chat history (last 6 messages)

**Output:**
- `intent`: One of `"chat"`, `"ambiguous"`, or `"data"`
- `response`: Direct answer (for chat/ambiguous intents)
- `resolved_question`: SQL-ready reformulated question (for data intent)

**Why this exists:**
The Router eliminates the need for separate follow-up detection, clarification logic, and intent classification. By receiving conversation history on every turn, it naturally understands context ("E em Copacabana?" → "Quantos chamados em Copacabana ontem?"). This single-brain architecture avoids coordination bugs between multiple heuristic components.

**What it does NOT do:**
Does not generate SQL. Does not validate safety. Does not execute queries. It only reasons about intent.

---

#### **2. SQL Generator (`sql_generator`)**

**Purpose:** Translate natural language questions into BigQuery SQL.

**Input:**
- `resolved_question`: Reformulated question from Router
- `lookup_result`: Results from optional lookup query (if executed)

**Output:**
- `sql`: Generated BigQuery SQL query
- `is_lookup`: Boolean flag indicating if this is a lookup query

**Why this exists:**
LLMs are good at translating natural language to SQL when given schema context. The generator embeds table schemas in its prompt and uses the Router's reformulated question (which already has context resolved). It can optionally emit a lookup query (marked with `-- LOOKUP` comment) to validate categorical values before building the final query.

**What it does NOT do:**
Does not validate SQL safety (that's the Validator's job). Does not execute queries. Does not decide if a lookup is needed based on results—the LLM decides upfront if a lookup would help.

---

#### **3. SQL Validator (`sql_validator`)**

**Purpose:** Enforce safety rules deterministically before execution.

**Input:**
- `sql`: Generated SQL query

**Output:**
- `sql_valid`: Boolean indicating if validation passed
- `validation_error`: Error message if validation failed
- `sql`: Cleaned/normalized SQL (if valid)

**Why this exists:**
LLMs can make mistakes or be manipulated. Safety-critical checks (e.g., "does this query have a time filter?", "is this SELECT-only?") must be deterministic. This node uses regex and parsing rules to enforce:
- SELECT-only queries (no INSERT/UPDATE/DELETE)
- Mandatory `data_particao` filter
- No `SELECT *`
- No forbidden keywords

**What it does NOT do:**
Does not generate SQL. Does not reason about intent. Does not touch BigQuery. Pure validation logic.

---

#### **4. SQL Executor (`sql_executor`)**

**Purpose:** Execute validated SQL against BigQuery with cost controls.

**Input:**
- `sql`: Validated SQL query
- `is_lookup`: Flag indicating if this is a lookup or final query

**Output:**
- `query_results`: Query results (if final query)
- `lookup_result`: Lookup results (if lookup query)
- `lookup_used`: Flag to prevent multiple lookups
- `execution_error`: Error message if execution failed

**Why this exists:**
This node isolates all BigQuery interaction. It performs a **dry-run** before actual execution to estimate bytes processed, rejecting queries that exceed configured limits. For lookup queries, it routes results back to the SQL Generator instead of proceeding to synthesis.

**What it does NOT do:**
Does not generate or validate SQL. Does not synthesize responses. Does not decide routing (that's handled by graph edges). Pure infrastructure interaction.

---

#### **5. Response Synthesizer (`response_synthesizer`)**

**Purpose:** Convert raw query results into natural language Portuguese answers.

**Input:**
- `query_results`: BigQuery result rows
- `question`: Original user question
- `resolved_question`: Reformulated question (for context)

**Output:**
- `response`: Natural language answer

**Why this exists:**
Raw SQL results (lists of dicts) are not user-friendly. This node uses an LLM to generate natural, contextual answers in Portuguese. It has access to the original question to ensure the response is relevant and well-phrased.

**What it does NOT do:**
Does not generate SQL. Does not validate data. Does not decide intent. Pure formatting logic.

---

### Why This Architecture?

**Centralized Reasoning:**
Early versions split logic across "follow-up detector", "intent classifier", and "clarification manager". This created edge cases (what if the detector says "follow-up" but classifier says "chat"?). By centralizing all reasoning in the Router, there is a **single source of truth** for intent and context.

**Deterministic Safety:**
SQL validation must be deterministic. LLMs can be fooled or make mistakes, so critical safety checks (time filters, read-only queries) use regex and parsing rules. This guarantees predictable, auditable behavior.

**Simplicity Over Premature Optimization:**
This architecture could have used vector databases for schema embeddings, multi-agent orchestration, or chain-of-thought refinement loops. Instead, it uses the simplest approach that solves the problem: schemas in prompts, single Router LLM call, optional controlled lookup. Complexity is added only where it provides clear value.

**No Heuristic Follow-Up Detection:**
Regex patterns like `if re.match(r"^[Ee] (em|na)", question)` are brittle. "Agora em Ipanema?" breaks patterns designed for "E em Ipanema?". By passing chat history to the Router LLM on every turn, the system handles follow-ups, clarifications, and context switches naturally—the same way a human would.

***

## 🧾 SQL Safety & Cost Control

BigQuery scans can be expensive. To prevent unsafe queries:

- **Every data query must include a time filter** (`data_particao`)
- Questions without a period are classified as `ambiguous`
- SQL Validator enforces safety rules deterministically
- Executor performs a **dry-run** before execution
- Queries exceeding a byte limit are rejected

This guarantees predictable cost behavior.

***

## 🔍 Optional SQL Lookup (Controlled)

User input may not match categorical values exactly (e.g. “iluminação” vs “Iluminação Pública”).

To handle this safely, the SQL Generator may emit **one optional lookup query**:
- Fetches valid values (e.g. `DISTINCT tipo`)
- Uses the result to build the final query
- **Lookup is limited to one per request** (no loops)

This avoids guessing while keeping the pipeline simple.

***

## 💬 Example Interaction
```
User: Quantos chamados foram abertos ontem na Barra da Tijuca?
Agent: Ontem foram abertos 127 chamados na Barra da Tijuca.

User: E em Copacabana?
Agent: Ontem foram abertos 89 chamados em Copacabana.

User: Quais os tipos mais frequentes?
Agent: Preciso confirmar: você quer os tipos mais frequentes em Copacabana ontem?

What happens internally:
- The Router reuses context automatically
- No follow-up heuristics are applied
- Clarifications are asked only when necessary
```
***

## 🧠 Design Principles

**LLMs for reasoning, deterministic code for safety**
The Router handles all intent classification and context understanding. SQL validation uses regex and parsing rules that cannot be bypassed.

**Single source of truth**
One component decides intent, reformulates questions, and manages context. No coordination between multiple classifiers.

**No heuristic follow-up detection**
Chat history flows to the Router on every turn. The LLM reasons about context naturally, without regex patterns or keyword matching.

**Minimal state, explicit control flow**
State is a flat TypedDict. Routing is conditional but explicit (no hidden loops or retry logic).

**Complexity only where it adds value**
No vector databases, no multi-agent orchestration, no chain-of-thought refinement. Simple prompt engineering and controlled lookup queries solve 90% of cases.

***

## 🚀 How to Run

### Requirements
- Python 3.12+
- BigQuery access (via `gcloud auth application-default login`)
- Gemini API key

### Setup

```bash
git clone <repo-url>
cd desafio_data_rio

python -m venv .venv
source .venv/bin/activate

pip install -r requirements.txt
```
Create a .env file:
```bash
GEMINI_API_KEY=your_key_here
```
Usage

Single query:
```bash
python -m src.agent.cli "Quantos chamados ontem na Barra?"
```
Interactive mode:
```bash
python -m src.agent.cli --interactive
```

Verbose mode (shows execution trace):
```bash
python -m src.agent.cli --interactive --verbose
# Displays: graph path, intent classification, resolved questions
```

Debug mode (detailed internal logging):
```bash
# Set in .env file:
DEBUG=1

# Then run normally - debug output will appear automatically
python -m src.agent.cli --interactive
# Shows: LLM responses, routing decisions, internal state transitions
```

**Note:** `--verbose` is a CLI flag for user-friendly execution traces. `DEBUG=1` is an environment variable for developer-level debugging. They can be used together.

***

📁 Project Structure
```bash
src/
 ├─ agent/
 │   ├─ nodes/        # Router, SQL generator, validator, executor
 │   ├─ graph.py      # LangGraph workflow
 │   ├─ cli.py        # Command-line interface
 │   └─ state.py      # Agent state definition
 ├─ llm/              # LLM abstraction (Gemini, mocks)
 └─ bq/               # BigQuery client
tests/
schemas/

```
***

📊 Data Source
	•	Dataset: datario.adm_central_atendimento_1746.chamado
	•	Neighborhoods: datario.dados_mestres.bairro
	•	Partitioned by data_particao (mandatory filter)

***

📄 License

MIT

***

Built for the Data Rio Challenge using public data from data.rio￼.