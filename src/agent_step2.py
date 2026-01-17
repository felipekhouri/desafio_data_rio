from typing import TypedDict
from langgraph.graph import StateGraph, END
from google.cloud import bigquery
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage
from dotenv import load_dotenv
import re

load_dotenv()


class State(TypedDict):
    question: str
    sql: str
    answer: str


llm = ChatGoogleGenerativeAI(model="gemini-2.5-flash", temperature=0)

SYSTEM_PROMPT = """
Você é um assistente de dados da Prefeitura do Rio de Janeiro.

Sua tarefa é gerar APENAS uma query SQL válida para BigQuery.

Regras obrigatórias:
- Use apenas SELECT
- Use somente a tabela:
  datario.adm_central_atendimento_1746.chamado
- SEMPRE filtre pela coluna data_particao
- Se o período não for informado, use últimos 7 dias
- Use agregações (COUNT, GROUP BY) quando possível
- NÃO use SELECT *
- NÃO escreva explicações, apenas SQL
"""


def extract_sql(text: str) -> str:
    t = text.strip()

    # remove code fences ```sql ... ```
    t = re.sub(r"^```(?:sql)?\s*", "", t, flags=re.IGNORECASE)
    t = re.sub(r"\s*```$", "", t)

    # remove prefixos comuns tipo "Aqui está a query:"
    # pega do primeiro SELECT em diante
    m = re.search(r"\bSELECT\b", t, flags=re.IGNORECASE)
    if m:
        t = t[m.start() :]

    # limpa espaços e ponto e vírgula no final
    return t.strip()


def plan_sql(state: State) -> State:
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=state["question"]),
    ]
    raw = llm.invoke(messages).content
    state["sql"] = extract_sql(raw)
    print("\n--- SQL BRUTO DO LLM ---\n", state["sql"])
    return state


def validate_sql(state: State) -> State:
    sql = state["sql"].strip()
    sql_lower = sql.lower()

    if not sql_lower.startswith("select"):
        raise ValueError("SQL inválido: apenas SELECT permitido")

    forbidden = ["insert", "update", "delete", "drop", "alter", "create"]
    if any(word in sql_lower for word in forbidden):
        raise ValueError("SQL inválido: comando proibido")

    if "data_particao" not in sql_lower:
        raise ValueError("SQL inválido: filtro de partição obrigatório")

    if "limit" not in sql_lower:
        state["sql"] += "\nLIMIT 1000"

    return state


def run_query(state: State) -> State:
    client = bigquery.Client()
    job = client.query(state["sql"])
    result = job.result()

    for row in result:
        state["answer"] = f"Resultado: {dict(row)}"
    return state


graph = StateGraph(State)
graph.add_node("plan_sql", plan_sql)
graph.add_node("validate_sql", validate_sql)
graph.add_node("run_query", run_query)

graph.set_entry_point("plan_sql")
graph.add_edge("plan_sql", "validate_sql")
graph.add_edge("validate_sql", "run_query")
graph.add_edge("run_query", END)

app = graph.compile()

if __name__ == "__main__":
    print(app.get_graph().draw_mermaid())
    question = input("Pergunta: ")
    out = app.invoke({"question": question})
    print("\nSQL gerado:\n", out["sql"])
    print("\nResposta:\n", out["answer"])
