from typing import TypedDict
from langgraph.graph import StateGraph, END
from google.cloud import bigquery


class State(TypedDict):
    question: str
    sql: str
    answer: str


def plan_sql(state: State) -> State:
    # SQL fixo, só para provar o fluxo
    state[
        "sql"
    ] = """
    SELECT
      COUNT(*) AS total
    FROM `datario.adm_central_atendimento_1746.chamado`
    WHERE data_particao >= DATE_SUB(CURRENT_DATE(), INTERVAL 7 DAY)
    """
    return state


def run_query(state: State) -> State:
    client = bigquery.Client()
    job = client.query(state["sql"])
    result = job.result()

    for row in result:
        state["answer"] = f"Total de chamados nos últimos 7 dias: {row['total']}"
    return state


graph = StateGraph(State)
graph.add_node("plan_sql", plan_sql)
graph.add_node("run_query", run_query)

graph.set_entry_point("plan_sql")
graph.add_edge("plan_sql", "run_query")
graph.add_edge("run_query", END)

app = graph.compile()

if __name__ == "__main__":
    out = app.invoke({"question": "Quantos chamados tivemos na última semana?"})
    print(out["answer"])
