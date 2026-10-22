from langgraph.graph import StateGraph, START, END

from test_stack.state import AgentState
from test_stack.Node import (
    Node_Partil_agent,                 # नवीन
    Node_create_pipeline,
    Node_Exicution_Phase,
    Start_Browser,
    Node_Vision_Extractor,
    Node_DOM_Extractor,
)


def create_browser_graph():
    builder = StateGraph(AgentState)

    builder.add_node("start_browser", Start_Browser)
    builder.add_node("agent", Node_Partil_agent)                    # नवीन
    builder.add_node("create_pipeline", Node_create_pipeline)
    builder.add_node("execute_pipeline", Node_Exicution_Phase)
    builder.add_node("DOM_Value", Node_Vision_Extractor)
    builder.add_node("DOM_Extractor", Node_DOM_Extractor)

    builder.add_edge(START, "start_browser")
    builder.add_edge("start_browser", "agent")               # नवीन
    builder.add_edge("agent", "create_pipeline")             # नवीन
    builder.add_edge("create_pipeline", "execute_pipeline")
    builder.add_edge("execute_pipeline", "DOM_Value")
    builder.add_edge("DOM_Value", "DOM_Extractor")
    builder.add_edge("DOM_Extractor", END)

    return builder.compile()


graph = create_browser_graph()


def run_browser_graph(user_input: str, target_text: str = ""):
    initial_state = AgentState(
        user_input=user_input,
        llm_outputs=[],            # agent भरेल
        vector_results=[],
        pipeline=[],
        step=0,
        locators={},
        page=None,
        dom_UI=None,
        target_text=target_text,
        dom_result=None,
    )
    return graph.invoke(initial_state)


if __name__ == "__main__":
    final_state = run_browser_graph(
        user_input="Open YouTube and search Langgraph",
        target_text="Create",
    )

    print("\n==============================")
    print("GRAPH EXECUTION COMPLETED")
    print("==============================")

    print("\nAGENT STEPS (llm_outputs):")
    print(final_state["llm_outputs"])

    print("\nVISIBLE TEXTS (dom_UI):")
    print(final_state["dom_UI"])

    print("\nDOM ELEMENT (dom_result):")
    print(final_state["dom_result"])