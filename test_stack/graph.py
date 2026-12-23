from langgraph.graph import StateGraph, START, END

from test_stack.state import AgentState
from test_stack.Node import (
    Node_Partil_agent,                 # नवीन
    Node_create_pipeline,
    Node_Exicution_Phase,
    Start_Browser,
    Node_Vision_Extractor,
    Node_DOM_Extractor,
    Node_Unknown_agent
)


# def partially_known_agent_graph():
#     builder = StateGraph(AgentState)

#     builder.add_node("Subagent_1", Node_Partil_agent)        # पहिली फेरी
#     builder.add_node("create_pipeline", Node_create_pipeline)
#     builder.add_node("execute_pipeline", Node_Exicution_Phase)
#     builder.add_node("DOM_Value", Node_Vision_Extractor)
#     builder.add_node("Subagent_2", Node_Partil_agent)        # दुसरी फेरी (तोच function)
#     builder.add_node("DOM_Extractor", Node_DOM_Extractor)
#     builder.add_node("Subagent_3", Node_Partil_agent)

#     builder.add_edge(START, "Subagent_1")
#     builder.add_edge("Subagent_1", "create_pipeline")
#     builder.add_edge("create_pipeline", "execute_pipeline")
#     builder.add_edge("execute_pipeline", "DOM_Value")
#     builder.add_edge("DOM_Value", "Subagent_2")
#     builder.add_edge("Subagent_2", "DOM_Extractor")
#     builder.add_edge("DOM_Extractor", "Subagent_3")
#     builder.add_edge("Subagent_3","create_pipeline")
#     builder.add_edge("create_pipeline","execute_pipeline")
#     builder.add_edge("execute_pipeline",END)
#     return builder.compile()


# def create_browser_graph():
#     builder = StateGraph(AgentState)

#     builder.add_node("start_browser", Start_Browser)
#     builder.add_node("agent", partially_known_agent_graph())   # () महत्त्वाचं: compiled subgraph

#     builder.add_edge(START, "start_browser")
#     builder.add_edge("start_browser", "agent")
#     builder.add_edge("agent", END)

#     return builder.compile()


# graph = create_browser_graph()


# def run_browser_graph(user_input: str):
#     initial_state = AgentState(
#         user_input=user_input,
#         llm_outputs=[],
#         vector_results=[],
#         pipeline=[],
#         step=0,
#         locators={},
#         page=None,
#         dom_UI=None,
#         target_text="",
#         dom_result=None,
#         phase="initial",
#         workflow=None,
#         functions=None,
#         Dom_values=None,
#     )
#     return graph.invoke(initial_state)


# if __name__ == "__main__":
#     final_state = run_browser_graph(
#         user_input="Open YouTube and search LLM Tutorial and click on the highest viwed video",
#     )

#     print("\n==============================")
#     print("GRAPH EXECUTION COMPLETED")
#     print("==============================")

#     print("\nAGENT STEPS (llm_outputs):")
#     print(final_state["llm_outputs"])

#     print("\nVISIBLE TEXTS (dom_UI):")
#     print(final_state["dom_UI"])

#     print("\nDOM ELEMENT (dom_result):")
#     print(final_state["dom_result"])




def route_after_unknown(state: AgentState):
    r = state.route_value
    print("ROUTE ->", r, flush=True)
    if r == "execute":            return "create_pipeline"
    if r == "dom_extractor":      return "DOM_Extractor"
    if r in ("ask_user", "done"): return END
    return "Subagent"                                    


def unknown_agent_graph():
    builder = StateGraph(AgentState)

    builder.add_node("Subagent", Node_Unknown_agent)
    builder.add_node("DOM_Extractor", Node_DOM_Extractor)
    builder.add_node("create_pipeline", Node_create_pipeline)
    builder.add_node("execute_pipeline", Node_Exicution_Phase)
    builder.add_node("DOM_Value", Node_Vision_Extractor)

    builder.add_edge(START, "Subagent")
    builder.add_conditional_edges(
        "Subagent", route_after_unknown,
        {"create_pipeline": "create_pipeline", "DOM_Extractor": "DOM_Extractor",
         "Subagent": "Subagent", END: END},
    )
    builder.add_edge("DOM_Extractor", "Subagent")
    builder.add_edge("create_pipeline", "execute_pipeline")
    builder.add_edge("execute_pipeline", "DOM_Value")
    builder.add_edge("DOM_Value", "Subagent")
    return builder.compile()


def create_browser_graph():
    builder = StateGraph(AgentState)

    builder.add_node("start_browser", Start_Browser)
    builder.add_node("agent", unknown_agent_graph())

    builder.add_edge(START, "start_browser")
    builder.add_edge("start_browser", "agent")
    builder.add_edge("agent", END)

    return builder.compile()

                                        
graph = create_browser_graph()


def run_browser_graph(user_input: str):
    initial_state = AgentState(
        user_input=user_input,
        functions=["goto", "click", "fill", "press", "waitForLoadState"],
        phase="initial",
    )
    return graph.invoke(initial_state)

if __name__ == "__main__":
    final_state = run_browser_graph(
        user_input="open youtube and search LLM Tutorials and click on highest viwed video",
    )

    print("\n==============================")
    print("GRAPH EXECUTION COMPLETED")
    print("==============================")

    print("\nAGENT STEPS (llm_outputs):")
    print(final_state["llm_outputs"])

    print("\nQUESTION (clarify):")
    print(final_state["clarify"])

    print("\nROUTE (route_value):")
    print(final_state["route_value"])

    print("\nDOM ELEMENT (dom_result):")
    print(final_state["dom_result"])
