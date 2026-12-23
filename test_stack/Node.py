
import time
from playwright.sync_api import sync_playwright
from test_stack.state import AgentState
from test_stack.Dom_Exctractor import wait_for_page, extract_visible_texts, scan_page
import json
from agents import partially_known_Agent,Memory_mamager_agent,unknown_task_Agent
import os
import platform
import requests
# ============================================================
# START CHROME
# ============================================================


_pw = None
_browser = None

CDP_PORT = 9222
CDP_HTTP = f"http://127.0.0.1:{CDP_PORT}"


def _user_data_dir():
    system = platform.system()
    home = os.path.expanduser("~")
    if system == "Windows":
        return os.path.join(os.environ["LOCALAPPDATA"], "Google", "Chrome", "User Data")
    if system == "Darwin":
        return os.path.join(home, "Library", "Application Support", "Google", "Chrome")
    return os.path.join(home, ".config", "google-chrome")


def _get_ws_endpoint():
    # 1) Jar HTTP endpoint chalu asel (--remote-debugging-port + --user-data-dir)
    try:
        r = requests.get(f"{CDP_HTTP}/json/version", timeout=1)
        if r.ok:
            return r.json()["webSocketDebuggerUrl"]
    except Exception:
        pass

    # 2) chrome://inspect madhun enable kelela asel: DevToolsActivePort file vach
    path = os.path.join(_user_data_dir(), "DevToolsActivePort")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            lines = f.read().strip().splitlines()
        port, browser_path = lines[0], lines[1]   # 2nd line = /devtools/browser/<uuid>
        return f"ws://127.0.0.1:{port}{browser_path}"

    raise RuntimeError(
        "Chrome debugging chalu nahi. chrome://inspect/#remote-debugging madhe enable kara."
    )


def _get_browser():
    global _pw, _browser

    if _browser is not None and _browser.is_connected():
        return _browser

    if _pw is not None:
        try:
            _pw.stop()
        except Exception:
            pass

    ws = _get_ws_endpoint()           # UUID aata automatic
    _pw = sync_playwright().start()
    _browser = _pw.chromium.connect_over_cdp(ws)
    print("CONNECTED")
    return _browser


def Start_Browser(state: AgentState):
    browser = _get_browser()

    if not browser.contexts:
        raise RuntimeError("No browser context found")

    context = browser.contexts[0]
    pages = context.pages

    page = pages[0] if pages else context.new_page()
    print("PAGE:", page.url)

    state.playwright = _pw
    state.browser = browser
    state.context = context
    state.page = page

    return state
# ============================================================
# NODE CREATOR
# ============================================================

def Node_create(llm_output: dict, step: int):

    node = {
        "step": step,
        "function": llm_output["function"],
        "target": llm_output.get("target"),
        "arguments": llm_output.get("arguments", {})
    }

    if "locator_id" in llm_output:
        node["locator_id"] = llm_output["locator_id"]

    if "page_id" in llm_output:
        node["page_id"] = llm_output["page_id"]

    if "new_locator_id" in llm_output:
        node["new_locator_id"] = llm_output["new_locator_id"]

    return node


# ============================================================
# CREATE PIPELINE
# ============================================================

def Node_create_pipeline(state: AgentState):

    pipeline = []

    for step, llm_output in enumerate(
        state.llm_outputs,
        start=1
    ):

        node = Node_create(
            llm_output,
            step
        )

        pipeline.append(node)

    state.pipeline = pipeline

    return state
# ============================================================
# PLAYWRIGHT HANDLERS
# ============================================================
def handle_goto(page, node, locators):

    arguments = node["arguments"]

    page.goto(
        arguments["url"]
    )

def handle_locator(page, node, locators):

    arguments = node["arguments"]

    locator = page.locator(
        arguments["selector"]
    )

    locators[node["locator_id"]] = locator


def handle_click(page, node, locators):
    args = node.get("arguments") or {}
    locator_id = node.get("locator_id")

    # 1) आधी सापडलेला locator असेल तर तो वापरा (जुना मार्ग)
    if locator_id and locator_id in locators:
        locator = locators[locator_id]

    # 2) नाहीतर selector + has_text वरून नवा locator बनवा (generic)
    elif args.get("selector"):
        locator = page.locator(args["selector"])
        if args.get("has_text"):
            locator = locator.filter(has_text=args["has_text"])
        locator = locator.first
        if locator_id:
            locators[locator_id] = locator   # पुढच्या steps साठी साठवा

    else:
        raise KeyError(
            f"No locator for click: locator_id={locator_id!r}, arguments={args}"
        )

    locator.click()



def handle_fill(page, node, locators):

    arguments = node["arguments"]

    locator = locators[
        node["locator_id"]
    ]

    locator.fill(
        arguments["value"]
    )


def handle_type(page, node, locators):

    arguments = node["arguments"]

    locator = locators[
        node["locator_id"]
    ]

    locator.type(
        arguments["text"]
    )


def handle_press(page, node, locators):

    arguments = node["arguments"]

    locator = locators[
        node["locator_id"]
    ]

    locator.press(
        arguments["key"]
    )


def handle_getByRole(page, node, locators):

    arguments = node["arguments"]

    locator = page.get_by_role(
        arguments["role"],
        name=arguments.get("name")
    )

    locators[node["locator_id"]] = locator


def handle_getByText(page, node, locators):

    arguments = node["arguments"]

    locator = page.get_by_text(
        arguments["text"]
    )

    locators[node["locator_id"]] = locator


def handle_getByLabel(page, node, locators):

    arguments = node["arguments"]

    locator = page.get_by_label(
        arguments["label"]
    )

    locators[node["locator_id"]] = locator


def handle_getByPlaceholder(page, node, locators):

    arguments = node["arguments"]

    locator = page.get_by_placeholder(
        arguments["placeholder"]
    )

    locators[node["locator_id"]] = locator


def handle_waitForSelector(page, node, locators):

    arguments = node["arguments"]

    page.wait_for_selector(
        arguments["selector"]
    )


def handle_waitForLoadState(page, node, locators):

    arguments = node["arguments"]

    page.wait_for_load_state(
        arguments["state"]
    )


def handle_waitForURL(page, node, locators):

    arguments = node["arguments"]

    page.wait_for_url(
        arguments["url"]
    )


def handle_evaluate(page, node, locators):

    arguments = node["arguments"]

    return page.evaluate(
        arguments["expression"]
    )


def handle_reload(page, node, locators):

    page.reload()


def handle_goBack(page, node, locators):

    page.go_back()


def handle_newPage(page, node, locators):

    new_page = page.context.new_page()

    locators[
        node["page_id"]
    ] = new_page


def handle_close(page, node, locators):

    page.close()


def handle_screenshot(page, node, locators):

    arguments = node["arguments"]

    page.screenshot(
        path=arguments["path"]
    )


def handle_selectOption(page, node, locators):

    arguments = node["arguments"]

    locator = locators[
        node["locator_id"]
    ]

    locator.select_option(
        arguments["value"]
    )


def handle_setInputFiles(page, node, locators):

    arguments = node["arguments"]

    locator = locators[
        node["locator_id"]
    ]

    locator.set_input_files(
        arguments["path"]
    )


def handle_hover(page, node, locators):

    locator = locators[
        node["locator_id"]
    ]

    locator.hover()


def handle_check(page, node, locators):

    locator = locators[
        node["locator_id"]
    ]

    locator.check()


def handle_uncheck(page, node, locators):

    locator = locators[
        node["locator_id"]
    ]

    locator.uncheck()


def handle_textContent(page, node, locators):

    locator = locators[
        node["locator_id"]
    ]

    return locator.text_content()


def handle_inputValue(page, node, locators):

    locator = locators[
        node["locator_id"]
    ]

    return locator.input_value()


def handle_count(page, node, locators):

    locator = locators[
        node["locator_id"]
    ]

    return locator.count()


def handle_nth(page, node, locators):

    arguments = node["arguments"]

    locator = locators[
        node["locator_id"]
    ]

    new_locator = locator.nth(
        arguments["index"]
    )

    locators[
        node["new_locator_id"]
    ] = new_locator


def handle_isVisible(page, node, locators):

    locator = locators[
        node["locator_id"]
    ]

    return locator.is_visible()


def handle_scrollIntoViewIfNeeded(page, node, locators):

    locator = locators[
        node["locator_id"]
    ]

    locator.scroll_into_view_if_needed()

# ============================================================
# FUNCTION DISPATCHER
# ============================================================

FUNCTION_DISPATCHER = {

    "goto": handle_goto,
    "locator": handle_locator,
    "click": handle_click,
    "fill": handle_fill,
    "type": handle_type,
    "press": handle_press,

    "getByRole": handle_getByRole,
    "getByText": handle_getByText,
    "getByLabel": handle_getByLabel,
    "getByPlaceholder": handle_getByPlaceholder,

    "waitForSelector": handle_waitForSelector,
    "waitForLoadState": handle_waitForLoadState,
    "waitForURL": handle_waitForURL,

    "evaluate": handle_evaluate,

    "reload": handle_reload,
    "goBack": handle_goBack,
    "newPage": handle_newPage,
    "close": handle_close,
    "screenshot": handle_screenshot,

    "selectOption": handle_selectOption,
    "setInputFiles": handle_setInputFiles,

    "hover": handle_hover,
    "check": handle_check,
    "uncheck": handle_uncheck,

    "textContent": handle_textContent,
    "inputValue": handle_inputValue,
    "count": handle_count,
    "nth": handle_nth,
    "isVisible": handle_isVisible,
    "scrollIntoViewIfNeeded": handle_scrollIntoViewIfNeeded
}


# ============================================================
# EXECUTE ONE NODE
# ============================================================

def execute_action(
    page,
    node,
    locators
):

    function_name = node["function"]

    handler = FUNCTION_DISPATCHER.get(
        function_name
    )

    if handler is None:

        raise ValueError(
            f"Unsupported function: {function_name}"
        )

    return handler(
        page,
        node,
        locators
    )


# ============================================================
# EXECUTE PIPELINE
# ============================================================

def Node_Exicution_Phase(state: AgentState):

    print(">>> execute_pipeline CALLED")

    if state.page is None:
        raise ValueError(
            "Playwright page is not available in AgentState"
        )

    for node in state.pipeline:

        print(
            f"Executing Step {node['step']}: "
            f"{node['function']}"
        )

        result = execute_action(
            state.page,
            node,
            state.locators
        )

        # Optional: store result if handler returns something
        if result is not None:
            node["result"] = result

        state.step = node["step"]

    print(">>> execute_pipeline FINISHED")

    return state

# ============================================================
# VISIBLE TEXT NODE  ->  dom_UI
# ============================================================

def Node_Vision_Extractor(state: AgentState):

    wait_for_page(state.page)

    visible_texts = extract_visible_texts(state.page)

    print("TOTAL VISIBLE TEXTS:", len(visible_texts))

    # JSON file madhe save kara
    data = {
        "url": state.page.url,
        "total": len(visible_texts),
        "visible_texts": visible_texts
    }

    with open("dom_ui.json", "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    return {"dom_UI": visible_texts}


# ============================================================
# TEXT -> DOM ELEMENT NODE  ->  dom_result
# ============================================================


def prepare_dom(elements):
    priority = {"a": 0, "button": 0, "input": 0, "textarea": 0}
    best = {}
    for el in sorted(elements, key=lambda e: priority.get(e["type"], 1)):
        label = (el["text"] or el["aria_label"] or el["placeholder"] or "").strip()
        key = (el["role"], label or el["selector"])
        best.setdefault(key, el)   # real <a>/<button> first
    return [{**el, "locator_id": f"el{i}"} for i, el in enumerate(best.values(), 1)]


def find_fields(page, q):                                            # NEW
    pattern = re.compile(rf"\b{re.escape(q)}\b", re.I)   # purna shabd
    found = []
    for role in ("textbox", "combobox", "searchbox"):
        for loc in page.get_by_role(role, name=pattern).filter(visible=True).all():
            for attr in ("aria-label", "placeholder", "name"):
                value = loc.get_attribute(attr)
                if value:
                    safe = value.replace("\\", "\\\\").replace('"', '\\"')
                    found.append({"type": "input", "role": role, "text": None,
                                  "aria_label": value, "placeholder": None,
                                  "title": None, "name": None,
                                  "selector": f'[{attr}="{safe}"]'})
                    break
    return found


def Node_DOM_Extractor(state: AgentState):
    q = state.dom_requirement or state.target_text
    if not q:
        return {"dom_result": []}

    wait_for_page(state.page)

    # planner ne "(button)" sakat nav dila tar te kadha
    wanted = re.sub(r"\s*\((text field|button|link|combobox|textbox|searchbox|menuitem|tab)\)$",
                    "", q).strip().lower()

    items = scan_page(state.page)
    if (state.batch_functions or [""])[0] in ("fill", "press"):
        items = [e for e in items if e["type"] == "input"]

    found = [e for e in items if e["aria_label"].lower() == wanted]
    if not found:                        # exact nahi tar purna shabd match
        pattern = re.compile(rf"(?<!\w){re.escape(wanted)}(?!\w)", re.I)
        found = [e for e in items if pattern.search(e["aria_label"])]

    found = prepare_dom(found[:10])

    print(f"FOUND {len(found)} DOM ELEMENTS for '{q}':", flush=True)
    for e in found:
        print("  ", e, flush=True)
    return {"dom_result": found}


def exact_selector(el):
    return el["selector"]                # scan cha selector aadhich unique aahe
# =============================================================
import re


def norm(t):
    return re.sub(
        r"\s+", " ",
        str(t).replace("\u202f", " ").replace("\xa0", " ")
    ).strip()

def Node_Partil_agent(state: AgentState):
    result = partially_known_Agent(
        state.user_input,
        dom_result=state.dom_result,
        workflow=state.workflow,
        functions=state.functions,
    )
    print("RESULT TYPE:", type(result), flush=True)

    if isinstance(result, dict) and result.get("ok") is False:
        raise ValueError(f"Agent blocked: {result}")

    # तिसरी फेरी: dom_analyzer (dom_result भरलेला)
    if state.dom_result is not None:
        print("DOM ANALYZER RESULT:", result, flush=True)

        # {'workflow': [...]} असेल तर आतली list काढा
        if isinstance(result, dict) and "workflow" in result:
            result = result["workflow"]

        if not isinstance(result, list) or not all(isinstance(i, dict) for i in result):
            raise TypeError(f"final steps must be list[dict], got {type(result)}: {result}")

        # LLM ने arguments रिकामे ठेवले तर dom_result मधून भरा (generic fallback)
        for s in result:
            if s.get("function") in ("click", "fill", "press") and not s.get("arguments"):
                s["arguments"] = {
                    "selector": state.dom_result["selector"],
                    "has_text": state.dom_result["text"],
                }

        # जुने 5 steps बदला, नाहीतर ते पुन्हा चालतील
        return {"llm_outputs": result, "pipeline": [], "step": 0}

    # दुसरी फेरी: workflow_maker
    if isinstance(result, dict) and "workflow" in result:
        page_texts = state.dom_UI["visible_texts"] if isinstance(state.dom_UI, dict) else state.dom_UI
        dom_values = result["Dom_values"]
        if not dom_values:
            raise ValueError("Dom_values is empty")
        missing = [v for v in dom_values if v not in page_texts]
        if missing:
            raise ValueError(f"Dom_values not found in page texts: {missing}")
        return {
            "workflow": result["workflow"],
            "functions": result["functions"],
            "Dom_values": dom_values,
            "target_text": dom_values[0],
        }

    # पहिली फेरी: Intial_Exicution
    steps = result

    # LLM ने {"sequential_workflow": [...], "functions": [...]} दिला तर आतली list काढा
    if isinstance(steps, dict) and "sequential_workflow" in steps:
        steps = steps["sequential_workflow"]

    if isinstance(steps, str):
        text = steps.strip()
        if text.startswith("```"):
            text = text.removeprefix("```json").removeprefix("```").removesuffix("```").strip()
        steps = json.loads(text)
        if isinstance(steps, dict) and "sequential_workflow" in steps:
            steps = steps["sequential_workflow"]

    if not isinstance(steps, list) or not all(isinstance(i, dict) for i in steps):
        raise TypeError(f"llm_outputs must be list[dict], got {type(steps)}")
    return {"llm_outputs": steps}
    

def Node_memory_agent(state: AgentState):
    result = Memory_mamager_agent(state.user_input)

    if result.get("clarify"):          # result ha normal dict aahe, ithe ["..."] chalto
        return {
            "clarify": result["clarify"],
            "subtasks": [],
            "segments": [],
            "agents": [],
            "workflow_indexes": [],
            "task_index": 0,
        }

    out = result["agent"]
    return {
        "clarify": None,
        "segments": out["subtasks"],
        "subtasks": ["; ".join(seg) for seg in out["subtasks"]],
        "agents": out["agents"],
        "workflow_indexes": out["workflow_indexes"],
        "task_index": 0,
    }
def Node_Subtask_Agent(state: AgentState):
    i = state.task_index
    task = state.subtasks[i]
    agent = state.agents[i]
    wf = state.workflow_indexes[i]

    # TUMCHA JUNA Node_Partil_agent LOGIC ITHE:
    # junya node madhe jo agent state.user_input vaprun llm_outputs banvat hota,
    # to ata `task` vaprun chalva.
    llm_outputs = Node_memory_agent(task, agent, wf)



    return {"llm_outputs": llm_outputs}

def _as_list(d):
    if d is None:
        return []
    return d if isinstance(d, list) else [d]


def _useful(e):
    """Naav, text kiwa label nasleli element (jase 'ntp-app') kachra aahe."""
    return isinstance(e, dict) and any(
        e.get(k) for k in ("name", "text", "aria_label", "placeholder", "title")
    )


def _is_input(e):
    return (e.get("type") in ("input", "textarea")
            or e.get("role") in ("textbox", "searchbox", "combobox"))


def _norm(s):
    return " ".join(str(s or "").lower().split())


def _find_el(dom, locator_id):
    key = _norm(locator_id)
    if key:
        for e in dom:
            for k in ("name", "aria_label", "placeholder", "text", "title"):
                if _norm(e.get(k)) == key:
                    return e
    if len(dom) == 1:                 # ek ch element milala asel tar toch
        return dom[0]
    return None

def clean_name(name):
    """'Compose (button)' -> 'Compose'"""
    return re.sub(r"\s*\((text field|button|link|combobox|textbox|searchbox|menuitem|tab)\)$",
                  "", (name or "").strip(" :")).strip()

def exact_selector(el):                                              # NEW
    name = el.get("aria_label") or el.get("text")
    role = el.get("role") or {"a": "link", "button": "button"}.get(el.get("type"))
    if role in ("button", "link", "tab", "menuitem") and name:
        safe = name.replace("\\", "\\\\").replace('"', '\\"')
        return f'role={role}[name="{safe}"s]'
    return el["selector"]


def quoted(step):
    return [q.strip(" :") for q in re.findall(r"'([^']*)'", step)]


def Node_Unknown_agent(state: AgentState):
    rv = None if state.route_value == "execute" else state.route_value
    page_url = getattr(state.page, "url", "") if state.page else ""
    dom = [e for e in _as_list(state.dom_result) if _useful(e)]
    wf = state.sequential_workflow
    funcs = set(state.batch_functions or [])
    done = list(state.done_steps or [])

    if state.route_value == "dom_extractor":
        if not dom:
            return {"route_value": "ask_user",
                    "clarify": f"DOM madhe '{state.dom_requirement}' milala nahi. Page: {page_url}"}
        if funcs & {"fill", "press"}:
            dom = [e for e in dom if _is_input(e)]
            if not dom:
                return {"route_value": "ask_user",
                        "clarify": f"'{state.dom_requirement}' navacha input field milala nahi."}
        elif "click" in funcs:
            dom = [e for e in dom if not _is_input(e)] or dom

    # planner la zalelya steps sanga
    task = state.user_input
    if done and state.route_value not in ("agent", "dom_extractor", "extract_best"):
        task += "\nALREADY DONE (never plan these again, continue after them): " + "; ".join(done)

    result = unknown_task_Agent(
        task,
        functions=state.functions,
        workflow=wf,
        dom_result=dom or None,
        dom_requirement=state.dom_requirement,
        route_value=rv,
        page_url=page_url,
    )

    if not isinstance(result, dict) or result.get("ok") is not True:
        blocked = result.get("blocked") if isinstance(result, dict) else None
        if blocked and blocked.get("needs_confirmation") and not blocked.get("errors"):
            return {"route_value": "ask_user",
                    "clarify": f"Confirm karaycha aahe: {blocked['needs_confirmation']}"}
        raise ValueError(f"Agent blocked: {result}")

    out = result["result"]
    if not isinstance(out, dict):
        raise TypeError(f"result must be dict, got {type(out)}: {out}")
    allowed = set(state.functions or [])

    # ---- BUILD ----
    if "workflow" in out:
        print("BUILD RESULT:", out, flush=True)
        steps = out["workflow"]
        if not isinstance(steps, list) or not all(isinstance(i, dict) for i in steps):
            raise TypeError(f"final steps must be list[dict], got {type(steps)}: {steps}")

        if not dom:
            safe_steps = []
            for s in steps:
                if s.get("function") in ("goto", "waitForLoadState"):
                    safe_steps.append(s)
                else:
                    break
            steps = safe_steps
        if not steps:
            return {"route_value": "ask_user",
                    "clarify": f"BUILD madhe valid step nahi. PLAN: {wf}"}

        by_id = {e["locator_id"]: e for e in dom if e.get("locator_id")}
        new_locators = dict(state.locators or {})

        for s in steps:
            if s.get("function") not in allowed:
                raise ValueError(f"invalid function: {s.get('function')}")
            if s.get("target") != "element":
                continue
            args = s.setdefault("arguments", {})
            el = by_id.get(s.get("locator_id"))
            if el is None and not s.get("locator_id"):
                if len(dom) == 1:
                    el = dom[0]
                else:
                    el = next((e for e in dom if e["selector"] == args.get("selector")), None)
            if el is None:
                raise ValueError(
                    f"locator_id not in DOM: {s.get('locator_id')}, available: {list(by_id)}")

            s["locator_id"] = el["locator_id"]
            args["selector"] = exact_selector(el)
            args.pop("has_text", None)          # selector unique, has_text nako

            loc = state.page.locator(args["selector"]).filter(visible=True)
            if loc.count() == 0:
                return {"route_value": "ask_user",
                        "clarify": f"Element page var sapadla nahi: {args['selector']}"}
            new_locators[s["locator_id"]] = loc.first

        return {
            "llm_outputs": steps, "pipeline": [], "step": 0, "route_value": "execute",
            "sequential_workflow": [], "dom_result": None, "dom_requirement": None,
            "batch_functions": None, "plan_sig": None, "plan_repeat": 0, "rank": None,
            "locators": new_locators,
            "done_steps": done + list(wf or []),
        }

    # ---- PLAN ----
    if "sequential_workflow" in out:
        print("PLAN RESULT:", out, flush=True)
        seq = out["sequential_workflow"]
        route = out.get("route_value")
        batch_funcs = out.get("function", [])
        dom_req = out.get("dom_requirement")

        if route not in ("agent", "dom_extractor", "extract_best", "ask_user", "done"):
            raise ValueError(f"invalid route_value: {route}")
        if route in ("agent", "dom_extractor", "extract_best"):
            if not isinstance(seq, list) or not seq or not all(isinstance(i, str) for i in seq):
                raise TypeError(f"sequential_workflow must be non-empty list[str], got {seq}")
            bad = [f for f in batch_funcs if f not in allowed]
            if bad:
                raise ValueError(f"invalid functions in plan: {bad}")
        if route == "extract_best" and not (isinstance(out.get("rank"), dict) and out["rank"].get("criterion")):
            raise ValueError(f"rank missing/invalid: {out.get('rank')}")
        if route == "ask_user" and not out.get("question"):
            raise ValueError("question is empty")

        email_re = r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"
        wrong = set(re.findall(email_re, " ".join(seq or []))) - set(re.findall(email_re, state.user_input))
        if wrong:
            return {"route_value": "ask_user",
                    "clarify": f"Plan madhe chukicha email aala: {wrong}. Recipient confirm kara."}

        if route == "dom_extractor":
            # aadhich zalele click kadha
            clicked = {quoted(s)[-1].lower() for s in done if s.startswith("Click") and quoted(s)}
            while seq and batch_funcs and batch_funcs[0] == "click" \
                    and quoted(seq[0]) and quoted(seq[0])[-1].lower() in clicked:
                print("SKIP (already done):", seq[0], flush=True)
                seq, batch_funcs = seq[1:], batch_funcs[1:]
                dom_req = quoted(seq[0])[-1] if seq and quoted(seq[0]) else None

            # ek batch = ek element
            n = 2 if batch_funcs[:2] == ["fill", "press"] else 1
            seq, batch_funcs = seq[:n], batch_funcs[:n]
            dom_req = clean_name(dom_req)
            if not seq or not dom_req:
                return {"route_value": "ask_user",
                        "clarify": f"Pudhchi step tharavta aali nahi. Zalele: {done}"}

        if route not in ("done", "extract_best") and batch_funcs and batch_funcs[0] == "goto" \
                and len(batch_funcs) > 1:
            seq, batch_funcs, route, dom_req = seq[:1], ["goto"], "agent", None

        sig = f"{route}|{dom_req}"
        repeat = state.plan_repeat + 1 if sig == state.plan_sig else 0
        if repeat >= 2:
            return {"route_value": "ask_user", "plan_sig": None, "plan_repeat": 0,
                    "clarify": "Agent atakla aahe, same plan parat parat yetoy."}

        return {
            "sequential_workflow": seq, "batch_functions": batch_funcs,
            "dom_requirement": dom_req, "target_text": dom_req or "",
            "route_value": route, "rank": out.get("rank"),
            "clarify": out.get("question"), "dom_result": None,
            "plan_sig": sig, "plan_repeat": repeat,
        }

    raise ValueError(f"unknown output shape: {out}")