✅ Graph visualization saved to graph.md
📊 File size: 3560 bytes
 LangGraph to orchestrate a multi-step workflow:

### Graph Flow

```mermaid
---
config:
  flowchart:
    curve: linear
---
graph TD;
	__start__([<p>__start__</p>]):::first
	memory_resolver(memory_resolver)
	router_intent(router_intent)
	respond_chat(respond_chat)
	clarify_question(clarify_question)
	sql_generator(sql_generator)
	sql_validator(sql_validator)
	sql_executor(sql_executor)
	response_synthesizer(response_synthesizer)
	__end__([<p>__end__</p>]):::last
	__start__ --> memory_resolver;
	memory_resolver -.-> clarify_question;
	memory_resolver -.-> router_intent;
	router_intent -.-> clarify_question;
	router_intent -.-> respond_chat;
	router_intent -. &nbsp;data_path&nbsp; .-> sql_generator;
	sql_executor --> response_synthesizer;
	sql_generator --> sql_validator;
	sql_validator --> sql_executor;
	clarify_question --> __end__;
	respond_chat --> __end__;
	response_synthesizer --> __end__;
	classDef default fill:#f2f0ff,line-height:1.2
	classDef first fill-opacity:0
	classDef last fill:#bfb6fc

```

## Node Descriptions

### Entry Point: `__start__`
Begins the agent execution.

### 1. Intent Router (`router_intent`)
- **Input**: User question
- **Output**: Detected intent (`chat` or `data`)
- **Purpose**: Determines if the question requires data analysis or is conversational
- **Type**: LLM-based classification using JSON output

### Chat Path (if intent = "chat")
#### 2. Chat Responder (`respond_chat`)
- **Input**: User question
- **Output**: Portuguese conversational response
- **Purpose**: Handle greetings, off-topic questions, and general help
- **Type**: LLM-based response generation

### Data Path (if intent = "data")
#### 2. SQL Generator (`sql_generator`)
- **Input**: User question + table schemas
- **Output**: Valid BigQuery SQL query
- **Purpose**: Translate natural language to SQL with safety guardrails
- **Type**: LLM-based code generation

#### 3. SQL Validator (`sql_validator`)
- **Input**: Generated SQL
- **Output**: Validation result + cleaned SQL
- **Purpose**: Enforce deterministic rules (SELECT-only, no *, partition filters, etc.)
- **Type**: Deterministic policy validation (no LLM)

#### 4. SQL Executor (`sql_executor`)
- **Input**: Validated SQL
- **Output**: Query results from BigQuery
- **Purpose**: Execute SQL with cost controls (dry-run, max bytes billed)
- **Type**: BigQuery client call

#### 5. Response Synthesizer (`response_synthesizer`)
- **Input**: Query results + original question
- **Output**: Natural language Portuguese answer
- **Purpose**: Convert raw data into human-readable insights
- **Type**: LLM-based synthesis

### Exit Point: `__end__`
Returns final response to user.

## Routing Logic

```
router_intent → [conditional edge on intent field]
    ├─ intent == "chat" → respond_chat → END
    └─ intent == "data" → sql_generator → sql_validator → sql_executor → response_synthesizer → END
```

## Key Design Principles

1. **Separation of Concerns**: Each node has a single, well-defined responsibility
2. **LLM Usage**: LLMs used only for reasoning/synthesis, not validation
3. **Deterministic Safety**: Validation rules are policy-based, not LLM-based
4. **Cost Control**: BigQuery executions use dry-run and byte limits
5. **Portuguese Localization**: Final responses are in Brazilian Portuguese
6. **Model Flexibility**: Works with Gemini (system prompts) and Gemma (merged prompts)

## Generated at

This file is auto-generated. Update by running:

```bash
python scripts/visualize_graph.py
```
