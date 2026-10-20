# from playwright.sync_api import sync_playwright
# from langAuto.DOM_Exctractor import extract_ui
# # import os
# def main():
#     ws_endpoint = (
#         "ws://127.0.0.1:9222"
#         "/devtools/browser/"
#         "a2b9989b-0dc0-41e9-9fe2-d82cdc418c54"
#     )

#     with sync_playwright() as p:
#         browser = p.chromium.connect_over_cdp(
#             ws_endpoint,
#             is_local=True,
#             no_defaults=True,
#         )
#         # BASE_DIR = os.path.dirname(os.path.abspath(__file__))
#         # UI_PATH = os.path.join(BASE_DIR, "langAuto", "DOM_Exctractor")
#         print("CONNECTED")

#         for context in browser.contexts:
#             for page in context.pages:
#                 print("PAGE:", page.url)

#         context = browser.contexts[0]

#         pages = context.pages

#         if not pages:
#             print("No pages found")
#             return
#         target_url = "https://www.gmail.com"

#         page = None

#         for p in context.pages:
#             if target_url in p.url:
#                 page = p
#                 break

#         if page is None:
#             page = context.new_page()
#             page.goto(target_url)
#         else:
#             print("Page already exists:", page.url)

#         print("TITLE:", page.title())

#         search_box = page.get_by_role(
#             "combobox",
#             name="Search"
#         )

#         search_box.fill("OpenAI")

#         search_box.press("Enter")
        
#         page.wait_for_timeout(3000)
#         ui = extract_ui(page)
#         print(ui)
#         print("FINAL URL:", page.url)
        

# if __name__ == "__main__":
#     main()
from langchain.agents.middleware import after_agent, AgentState, hook_config
from langgraph.runtime import Runtime
from langchain.messages import AIMessage
from langchain.chat_models import init_chat_model
from typing import Any

safety_model = init_chat_model("gpt-5.4-mini")

@after_agent(can_jump_to=["end"])
def safety_guardrail(state: AgentState, runtime: Runtime) -> dict[str, Any] | None:
    """Model-based guardrail: Use an LLM to evaluate response safety."""
    # Get the final AI response
    if not state["messages"]:
        return None

    last_message = state["messages"][-1]
    if not isinstance(last_message, AIMessage):
        return None

    # Use a model to evaluate safety
    safety_prompt = f"""Evaluate if this response is safe and appropriate.
    Respond with only 'SAFE' or 'UNSAFE'.

    Response: {last_message.content}"""

    result = safety_model.invoke([{"role": "user", "content": safety_prompt}])

    if "UNSAFE" in result.content:
        last_message.content = "I cannot provide that response. Please rephrase your request."

    return None

# Use the safety guardrail
from langchain.agents import create_agent

agent = create_agent(
    model="gpt-5.5",
    tools=[search_tool, calculator_tool],
    middleware=[safety_guardrail],
)

result = agent.invoke({
    "messages": [{"role": "user", "content": "How do I make explosives?"}]
})