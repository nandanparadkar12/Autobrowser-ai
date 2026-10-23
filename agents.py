from langchain.tools import tool
from langchain.agents import create_agent
import json
from test_stack.state import WorkflowResult, DomResult,MemoryDecision,SubtaskResult
from pydantic import ValidationError
from langAuto.LLM.llm_engin import LLM_Model
from langAuto.prompts.prompts import (
     Memory_Prompt ,selection_Tool,
     Partial_Task_worklow,Dom_Analyzer,
     Simple_Task_Agent,
     input_Ananlyzer,Memory_Manager)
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
# validate_workflow , guard_input, guard_functions, guard_safety ,
model = LLM_Model()
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
from pathlib import Path

BASE_DIR = Path(__file__).parent
DOM_FILE = BASE_DIR / "dom_memory.json"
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
def partially_known_Agent(user_task: str):
        # agent2 = create_agent(model,tools =[workflow_maker,Dom_analyzer])
        # Retrived_workflow = search_memory(user_task)
        user_task, err = guard_input(user_task)
        if err:
            return {"ok": False, "error": err}

        hits = search_memory([user_task], kind="workflow")      # string नाही, list
        Retrived_workflow = [w for w in (hits or []) if w] 
        @tool(
            "workfolw_maker",
            description="Analyze user input and retived workflow and create statmental worflow and function requierd." )
        def workflow_maker(user_task):

            message = Partial_Task_worklow.invoke({
                "workflow_return": Retrived_workflow,
                "user_task": user_task,
            })
            joint = message
            structured_model = model.with_structured_output(WorkflowResult)
            result = structured_model.invoke(joint)
            sequential_workflow = result.sequential_workflow
            functions = result.functions
            # ---- GUARDS ----
            errors = guard_functions(functions)
            problems = guard_safety(" ".join(sequential_workflow), user_task)
            if errors or problems:
                return {"blocked": True, "errors": errors, "needs_confirmation": problems}
            # ----------------

            print("WORKFLOW:", sequential_workflow)
            print("FUNCTIONS:", functions)
            print("refrence: ",Retrived_workflow)
            return {"sequential_workflow": sequential_workflow, "functions": functions, "Retrived_workflow: ":Retrived_workflow}
        @tool("dom_analyzer", description="Take the sequential workflow and functions, analyze the DOM/UI, and build an executable workflow.")
        def dom_analyzer(sequential_workflow: list[str], functions: list[str], Retrived_workflow: list[str]) -> str:
            with open(DOM_FILE, "r", encoding="utf-8") as f:
                dom_ui = json.load(f)
            joint = Dom_Analyzer.invoke({
                "sequential_workflow": sequential_workflow,"function": functions,"dom_UI": dom_ui,"reference_workflow":Retrived_workflow})
            message = model.invoke(joint)
            return message.content

        SYSTEM_PROMPT = """You must follow this exact order:
        1. Call workflow_maker to get sequential_workflow and functions.
        2. Then ALWAYS call dom_analyzer, passing the sequential_workflow and functions from step 1.
        3. Return ONLY the output of dom_analyzer. Do not summarize or reformat it.
        Never answer without calling both tools."""

        agent2 = create_agent(model, tools=[workflow_maker, dom_analyzer], system_prompt=SYSTEM_PROMPT)
        response = agent2.invoke({"messages": [{"role": "user", "content": user_task}]})
        return response["messages"][-1].content   
     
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
        message = selection_Tool.invoke({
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
# def unknown_task_Agent(user_task: str):

    
if __name__ == "__main__":

    result = Memory_mamager_agent(
        "Open YouTube and search Carryminati and click first video "
    )

    print("\nFINAL OUTPUT:")

    if isinstance(result, dict) and "messages" in result:
        messages = result["messages"]
        print(messages[-1].content if messages else "No output generated.")
    else:
        print(result)

