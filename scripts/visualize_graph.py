#!/usr/bin/env python3
"""
Generate and save the agent graph visualization to markdown.

Usage:
    python scripts/visualize_graph.py
"""

import os
import sys
from pathlib import Path

# Add parent directory to path so we can import src
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.agent.graph import visualize_graph


def save_graph_visualization():
    """Generate graph Mermaid and save to graph.md."""
    # Get the graph mermaid
    mermaid = visualize_graph()

    # Create markdown content
    markdown_content = """# Agent Graph Visualization

## Architecture

The Data Rio Agent uses LangGraph to orchestrate a multi-step workflow:

### Graph Flow

```mermaid
{mermaid}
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
""".format(
        mermaid=mermaid
    )

    # Write to file
    output_file = Path("graph.md")
    output_file.write_text(markdown_content)

    print(f"✅ Graph visualization saved to {output_file}")
    print(f"📊 File size: {len(markdown_content)} bytes")


if __name__ == "__main__":
    save_graph_visualization()
