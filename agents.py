from langchain.tools import tool
from langchain.agents import create_agent
import json
from test_stack.state import WorkflowResult, DomResult,MemoryDecision,SubtaskResult,Segment,AgentSelection,PlanResult
from pydantic import ValidationError
from langAuto.LLM.llm_engin import LLM_Model
from langAuto.prompts.prompts import (
     Memory_Prompt ,
     Partial_Task_worklow,Dom_Analyzer,
     Simple_Task_Agent,
     selection_agent_prompt,
     Memory_Manager,initial_planner,unknown_plan, unknown_build)
from langAuto.searchdb2 import search_memory
from langAuto.searchdb1 import search_functions
from gaurdrails import (
    guard_input,
    guard_functions,
    guard_safety,
    validate_workflow2
)
import os
import re
def dumps(x):
    return json.dumps(x, ensure_ascii=False)
import time
# ... tujhe baaki imports ...

def invoke_with_retry(fn, tries=4):
    for i in range(tries):
        try:
            return fn()
        except Exception as e:
            if "DEGRADED" in str(e) or "429" in str(e):
                time.sleep(5 * 2 ** i)      # 5, 10, 20, 40 sec
                continue
            raise
    raise RuntimeError("model unavailable after retries")
model = LLM_Model()
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
from pathlib import Path

BASE_DIR = Path(__file__).parent
DOM_FILE = BASE_DIR / "dom_ui.json"
def subagents():

    # model = LLM_Model()

    @tool(
        "browser_subagent",
        description="Analyze the browser automation task using retrieved workflow memory and produce an execution plan."
    )
    def browser_subagent(user_task: str):
        # 1. Retrieve workflow from vector DB
        retrieved_workflow = search_memory(user_task)
        print("\nRETRIEVED WORKFLOW:")
        print(retrieved_workflow)
        # 2. Create prompt using retrieved workflow
        memory_messages = Memory_Prompt.invoke({
            "workflow_return": retrieved_workflow,
            "user_task": user_task
        })
        messages = memory_messages

        MAX_RETRIES = 3
        for attempt in range(MAX_RETRIES):
            print(f"\nLLM ATTEMPT: {attempt + 1}")
            # 4. Send prompt to LLM
            response = model.invoke(messages)

            raw_output = response.content
            print("\nRAW LLM OUTPUT:")
            print(raw_output)
        # 5. Try parsing JSON
            try:
                data = json.loads(raw_output)
            except json.JSONDecodeError:
                data = None
            # 6. JSON itself invalid
            if data is None:
                error = "Output is not valid JSON."
            else:
                # 7. Validate workflow structure
                valid, workflow, error = validate_workflow(data)

                if valid:

                    print("\nGUARDRAIL: PASSED")
                    print("\nVALID WORKFLOW:")
                    print(workflow)

                    # Return Python dictionary
                    return workflow

            # 8. Guardrail failed
            print("\nGUARDRAIL: FAILED")
            print("Reason:", error)

            # 9. If retry available, send feedback to LLM
            messages.append({
                "role": "user",
                "content": f"""
Your previous output failed validation.

Validation error:
{error}

Generate the workflow again.

Return ONLY a valid JSON object.

Required structure:

{{
    "task": "current user task",
    "domain": "website domain",
    "actions": [
        {{
            "step": 1,
            "function": "function_name",
            "target": "page_or_element_or_locator",
            "arguments": {{}}
        }}
    ]
}}

Do not include:
- explanations
- markdown
- ```json
- any text before the JSON
- any text after the JSON
"""
            })

        # 10. All retries failed
        raise RuntimeError(
            "LLM failed to produce a valid workflow after 3 attempts."
        )

    # Main agent
    agent = create_agent(
        model,
        tools=[browser_subagent]
    )
    return agent
    # @tool(
    # "partially_known_Agent",
    # description="Analyze the browser automation task using retrieved workflow memory and produce an execution plan.")

def parse_llm_json(text):
    text = text.strip()
# ```json ... ``` fence kadh
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
        text = text.strip()
 # 1) normal
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
# 2) model ne [ ] visrle: {...}, {...} -> [{...}, {...}]
    try:
        return json.loads("[" + text + "]")
    except json.JSONDecodeError:
        pass
 # 3) JSON chya aaju baaju text asel (e.g. "Here is the plan: [...]")
    for open_c, close_c in (("[", "]"), ("{", "}")):
        start, end = text.find(open_c), text.rfind(close_c)
        if start != -1 and end > start:
            try:
                return json.loads(text[start:end + 1])
            except json.JSONDecodeError:
                continue

    raise json.JSONDecodeError("Could not parse LLM output as JSON", text, 0)

def partially_known_Agent(user_task: str, dom_result=None,workflow=None, functions=None):
    user_task, err = guard_input(user_task)
    if err:
        return {"ok": False, "error": err}
    try:
        with open(DOM_FILE, "r", encoding="utf-8") as f:
            vision_text = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print("VISION TEXT ERROR:", e)
        vision_text = None

    hits = search_memory([user_task], kind="workflow")
    Retrived_workflow = [w for w in (hits or []) if w]
    state = {"initial_result": None, "workflow": workflow, "functions": functions, "Dom_values": None, "final": None}

    @tool("Intial_Exicution", description="Make an initial execution plan from retrieved workflow. Always call this.")
    def initial_exicution(user_task: str) -> str:
        prompt = initial_planner.invoke({"user_task": user_task,"workflow_return": Retrived_workflow, })
        result = model.invoke(prompt)
        try:
            state["initial_result"] = parse_llm_json(result.content)
        except json.JSONDecodeError as e:
            print("JSON PARSE ERROR:", e)
            print("RAW:", result.content)
            state["initial_result"] = None
        return "Plan created. Reply with only: done"

    @tool("workflow_maker", description="Create the sequential workflow and functions for the user task. Always call this.")
    def workflow_maker(user_task: str) -> str:
        prompt = Partial_Task_worklow.invoke({"workflow_return": Retrived_workflow,"user_task": user_task, "visible_content": vision_text, })

        result = model.with_structured_output(WorkflowResult).invoke(prompt)
        if result is None:
            return "ERROR: could not build workflow"
        errors = guard_functions(result.functions)
        problems = guard_safety(" ".join(result.sequential_workflow), user_task)
        if errors or problems:
            state["blocked"] = {"errors": errors, "needs_confirmation": problems}
            return "BLOCKED"
        state["workflow"] = result.sequential_workflow
        state["functions"] = result.functions
        state["Dom_values"] = getattr(result, "dom_required", [])
        print("WORKFLOW:", state["workflow"])
        print("FUNCTIONS:", state["functions"])
        return "Workflow created. Reply with only: done"

    @tool("dom_analyzer", description="Build the final executable workflow from the DOM. Always call this.")
    def dom_analyzer(user_task: str) -> str:
        if state["workflow"] is None:
            return "ERROR: workflow missing"
        joint = Dom_Analyzer.invoke({"user_task": user_task,"sequential_workflow": state["workflow"],
                                 "function": state["functions"],"reference_workflow": Retrived_workflow,"dom_UI": dom_result,})
        out = model.invoke(joint).content
        try:
            state["final"] = parse_llm_json(out)
        except json.JSONDecodeError as e:
            print("JSON PARSE ERROR:", e)
            print("RAW:", out)
        return "done"

    if dom_result == None and vision_text == {} and workflow==None and functions==None:
        SYSTEM_PROMPT = "You MUST call the tool `Intial_Exicution` with the user's task. After it returns, reply with only: done"
        tool_list = [initial_exicution]
    elif dom_result == None and vision_text != {} and workflow==None and functions==None:
        SYSTEM_PROMPT = "You MUST call the tool `workflow_maker` with the user's task. After it returns, reply with only: done"
        tool_list = [workflow_maker]
    elif dom_result != None and vision_text != {} and workflow!=None and functions!=None:
        SYSTEM_PROMPT = "You MUST call the tool `dom_analyzer` with the user's task. After it returns, reply with only: done"
        tool_list = [dom_analyzer]

    agent2 = create_agent(model, tools=tool_list, system_prompt=SYSTEM_PROMPT)
    agent_result = agent2.invoke(
        {"messages": [{"role": "user", "content": user_task}]},
        config={"recursion_limit": 8},
    )

    print("\n========== AGENT DEBUG ==========")
    print("TOOLS:", [t.name for t in tool_list])
    for msg in agent_result["messages"]:
        print("MESSAGE TYPE:", type(msg).__name__)
        print("MESSAGE CONTENT:", repr(msg.content))
        print("TOOL CALLS:", getattr(msg, "tool_calls", None))
    print("INTERNAL STATE:", state)
    print("=================================")

    if "blocked" in state:
        return {"ok": False, **state["blocked"]}

    if state.get("final"):
        return state["final"]

    if state.get("initial_result") is not None:
        return state["initial_result"]

    if state.get("workflow") is not None:
        return {
            "workflow": state["workflow"],
            "functions": state["functions"],
            "Dom_values": state["Dom_values"],
        }

    return None   

def simple_Task_Agent(user_Task: str):
    @tool(
      "function_selection",
      description = "You have a Task to plans a function by the refrence of page vision"
    )
    def function_planner():
        with open("dom_memory.json", "w", encoding="utf-8") as f:
            dom_ui = json.load(f)
        message = Simple_Task_Agent.invoke({"user_task": user_Task,"dom_UI": dom_ui})
        result = model.invoke(message)
        messages = result.content
        return messages
    @tool(
      "function_attach",
      description = "you have to "
    )
    def function_attach(messages: str):
       function = search_functions(messages)
       message = Attach_Simple.invoke({"retrive_function":function})


def Memory_mamager_agent(user_Task: str):

    
    store = {"subtasks": None, "retrieved": None, "decision": None, "agent": None}

    @tool(
        "user_input_analyzer",
        description="Analyze the user task and split it into ordered small subtasks. Call this FIRST."
    )
    def user_input_Analayzer() -> list[str]:
        prompt = input_Ananlyzer.invoke({"user_task": user_Task})
        text = model.invoke(prompt).content.strip()

        if text.upper().startswith("CLARIFY:"):
            store["clarify"] = text
            store["subtasks"] = []
            return [text]

        # "1. open youtube" -> "open youtube"
        subtasks = [re.sub(r"^\s*\d+[\.\)]\s*", "", line).strip()
                    for line in text.splitlines() if line.strip()]
        store["subtasks"] = subtasks
        return subtasks

    @tool(
        "memory_manager",
        description="Search memory using the subtasks, then decide if a saved workflow covers the task. Call this SECOND, after user_input_analyzer."
    )
    def Memory_manager() -> str:
        subtasks = store["subtasks"]
        hits = search_memory(subtasks, kind="workflow")
        store["retrieved"] = [h for h in (hits or []) if h]

        prompt = Memory_Manager.invoke({
            "user_input": user_Task,
            "subtasks": subtasks,
            "retrieved_workflow": store["retrieved"],
        })
        decision = model.with_structured_output(MemoryDecision).invoke(prompt)
        store["decision"] = decision
        return decision.model_dump_json()

    @tool(
        "agent_selector",
        description="Choose which agent should run (known, partially_known or simple) from the memory manager decision. Call this THIRD, last."
    )
    def AgentSelector() -> str:
        message = selection_agent_prompt.invoke({
            "memory_result": store["decision"].model_dump_json(),
            "workflow_return": store["retrieved"],
        })
        store["agent"] = model.invoke(message).content
        return store["agent"]

    AGENT_PROMPT = """
You must follow this exact order and never skip a step:
1. Call user_input_analyzer to get the subtasks.
2. Call memory_manager to compare the subtasks with saved workflows.
3. Call agent_selector to choose the agent.
Return ONLY the output of agent_selector. Do not summarize or reformat it.
"""
    agent3 = create_agent(
        model,
        tools=[user_input_Analayzer, Memory_manager, AgentSelector],
        system_prompt=AGENT_PROMPT,
    )

    agent3.invoke({"messages": [{"role": "user", "content": user_Task}]})

    return {
        # "subtasks": store["subtasks"],
        # "decision": store["decision"],
        # "retrieved": store["retrieved"],
        "agent": store["agent"]
    }

def unknown_task_Agent(
    user_task: str,
    functions=None,
    workflow=None,
    dom_result=None,
    dom_requirement=None,
    route_value=None,
    page_url=None,
):
    user_task, err = guard_input(user_task)
    
    if err:
        return {"ok": False, "error": err}

    # vision text nehmi file madhun, LangGraph ne to aadhich lihila aahe
    try:
        with open(DOM_FILE, "r", encoding="utf-8") as f:
            vision_text = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        print("VISION TEXT ERROR:", e)
        vision_text = None
    if not vision_text:
        vision_text = None

    # mode code tharavto, model nahi
    mode = "BUILD" if (workflow and (route_value == "agent" or dom_result)) else "PLAN"
    print("MODE:", mode, flush=True)

    if mode == "BUILD":
        prompt = unknown_build.invoke({
            "user_task": user_task,
            "steps": dumps(workflow),
            "functions": dumps(functions or []),
            "dom_data": dumps(dom_result),
        })
        need = "workflow"
    else:
        prompt = unknown_plan.invoke({
            "user_task": user_task,
            "functions": dumps(functions or []),
            "page_url": page_url or "",
            "vision_hint": dumps(vision_text),
        })
        need = "sequential_workflow"

    out = None
    for _ in range(2):
        result = invoke_with_retry(lambda: model.invoke(prompt))
        try:
            cand = parse_llm_json(result.content)
        except json.JSONDecodeError as e:
            print("JSON PARSE ERROR:", e)
            print("RAW:", result.content)
            continue
        if isinstance(cand, dict) and need in cand:
            out = cand
            break
        print(f"WRONG SHAPE for mode {mode}: {cand}", flush=True)

    if out is None:
        return {"ok": False, "error": f"no valid output for mode {mode}"}

    # ---- guards (code, prompt var avalambun nako) ----
    steps = out.get("workflow") or []
    names = [s.get("function") for s in steps if isinstance(s, dict)] or out.get("function", [])
    bad = [n for n in names if n not in (functions or [])]
    text = " ".join(out.get("sequential_workflow", [])) or " ".join(
        f'{s.get("function")} {s.get("arguments", {})}' for s in steps if isinstance(s, dict)
    )
    problems = guard_safety(text, user_task)

    if bad or problems:
        return {"ok": False, "blocked": {"errors": bad, "needs_confirmation": problems}}

    return {"ok": True, "result": out}
    
if __name__ == "__main__":

    result = partially_known_Agent(
        "open youtube and click on first video "
    )

    print("\nFINAL OUTPUT:")

    if isinstance(result, dict) and "messages" in result:
        messages = result["messages"]
        print(messages[-1].content if messages else "No output generated.")
    else:
        print(result)


