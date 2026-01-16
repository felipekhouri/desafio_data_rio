from typing import TypedDict
from langgraph.graph import StateGraph, END


class State(TypedDict):
    question: str
    answer: str


def node_a(state: State) -> State:
    print("Node A recebeu:", state["question"])
    state["answer"] = "LangGraph está vivo"
    return state


graph = StateGraph(State)
graph.add_node("a", node_a)
graph.set_entry_point("a")
graph.add_edge("a", END)

app = graph.compile()

if __name__ == "__main__":
    out = app.invoke({"question": "teste"})
    print("Resultado final:", out)
