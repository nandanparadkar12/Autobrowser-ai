from langgraph.graph import StateGraph, START, END

from test_stack.state import AgentState
from test_stack.Node import (
    Node_create_pipeline,
    Node_Exicution_Phase,
    Start_Browser,
    Node_Vision_Extractor,
    Node_DOM_Extractor,
)


# ============================================================
# CREATE BROWSER GRAPH
# ============================================================

def create_browser_graph():

    builder = StateGraph(AgentState)

    builder.add_node("start_browser", Start_Browser)
    builder.add_node("create_pipeline", Node_create_pipeline)
    builder.add_node("execute_pipeline", Node_Exicution_Phase)

    # visible texts -> state.dom_UI
    builder.add_node("DOM_Value", Node_Vision_Extractor)

    # input text -> DOM element -> state.dom_result
    builder.add_node("DOM_Extractor", Node_DOM_Extractor)

    # --------------------------------------------------------
    # Graph flow
    # --------------------------------------------------------

    builder.add_edge(START, "start_browser")
    builder.add_edge("start_browser", "create_pipeline")
    builder.add_edge("create_pipeline", "execute_pipeline")
    builder.add_edge("execute_pipeline", "DOM_Value")
    builder.add_edge("DOM_Value", "DOM_Extractor")
    builder.add_edge("DOM_Extractor", END)

    return builder.compile()


# ============================================================
# COMPILED GRAPH
# ============================================================

graph = create_browser_graph()


# ============================================================
# RUN BROWSER GRAPH
# ============================================================

def run_browser_graph(
    user_input: str,
    llm_outputs: list[dict],
    target_text: str = ""
):

    initial_state = AgentState(
        user_input=user_input,
        llm_outputs=llm_outputs,
        vector_results=[],
        pipeline=[],
        step=0,
        locators={},
        page=None,
        dom_UI=None,
        target_text=target_text,
        dom_result=None,
    )

    final_state = graph.invoke(initial_state)

    # dict: final_state["dom_UI"], final_state["dom_result"]
    return final_state


# ============================================================
# TESTING
# ============================================================

if __name__ == "__main__":

    llm_outputs = [

{
    "step": 1,
    "function": "goto",
    "target": "page",
    "arguments": {
      "url": "https://www.youtube.com/"
    }
  },
  {
    "step": 2,
    "function": "getByRole",
    "target": "element",
    "locator_id": "",
    "arguments": {
      "role": "combobox",
      "name": "Search"
    }
  },
  {
    "step": 3,
    "function": "fill",
    "target": "locator",
    "locator_id": "",
    "arguments": {
      "value": "Langgraph"
    }
  },
  {
    "step": 4,
    "function": "press",
    "target": "locator",
    "locator_id": "",
    "arguments": {
      "key": "Enter"
    }
  },
  {
    "step": 5,
    "function": "waitForLoadState",
    "target": "page",
    "arguments": {
      "state": "domcontentloaded"
    }
  }

    ]

    final_state = run_browser_graph(
        user_input="open youtube",
        llm_outputs=llm_outputs,
        target_text="Create",
    )

    print("\n==============================")
    print("GRAPH EXECUTION COMPLETED")
    print("==============================")

    print("\nVISIBLE TEXTS (dom_UI):")
    print(final_state["dom_UI"])

    print("\nDOM ELEMENT (dom_result):")
    print(final_state["dom_result"])
    