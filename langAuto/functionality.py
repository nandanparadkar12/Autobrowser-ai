import subprocess
import time
import json
from playwright.sync_api import sync_playwright

# START CHROME WITH DEBUG PROFILE

def start_chrome():

    subprocess.Popen([
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        "--remote-debugging-port=9222",
        r"--user-data-dir=C:\ChromeDebugProfile",
        "--profile-directory=Profile 1"
    ])

    time.sleep(3)

# NODE CREATOR

def create_node(llm_output, step):
    
    node = {
        "step": step,
        "function": llm_output["function"],
        "target": llm_output["target"],
        "arguments": llm_output["arguments"]
    }

    if "locator_id" in llm_output:
        node["locator_id"] = llm_output["locator_id"]

    return node

# CREATE PIPELINE

def create_pipeline(llm_outputs):

    pipeline = []

    for step, llm_output in enumerate(
        llm_outputs,
        start=1
    ):

        node = create_node(
            llm_output,
            step
        )

        pipeline.append(node)

    return pipeline



# PLAYWRIGHT HANDLERS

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

    locators[
        node["locator_id"]
    ] = locator


def handle_click(page, node, locators):

    locator = locators[
        node["locator_id"]
    ]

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

    locators[
        node["locator_id"]
    ] = locator


def handle_getByText(page, node, locators):

    arguments = node["arguments"]

    locator = page.get_by_text(
        arguments["text"]
    )

    locators[
        node["locator_id"]
    ] = locator


def handle_getByLabel(page, node, locators):

    arguments = node["arguments"]

    locator = page.get_by_label(
        arguments["label"]
    )

    locators[
        node["locator_id"]
    ] = locator


def handle_getByPlaceholder(page, node, locators):

    arguments = node["arguments"]

    locator = page.get_by_placeholder(
        arguments["placeholder"]
    )

    locators[
        node["locator_id"]
    ] = locator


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

# FUNCTION DISPATCHER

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

# EXECUTE NODE

def execute_node(page, node, locators):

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

# EXECUTE PIPELINE

def execute_pipeline(page, pipeline):

 print(">>> execute_pipeline CALLED")

 locators = {}

 for node in pipeline:

        print(
            f"Executing Step {node['step']}: "
            f"{node['function']}"
        )

        execute_node(
            page,
            node,
            locators
        )

        print(">>> execute_pipeline FINISHED")

# LOAD LLM OUTPUT

def connect_browser():

    playwright = sync_playwright().start()

    browser = playwright.chromium.connect_over_cdp(
        "http://127.0.0.1:9222"
    )

    context = browser.contexts[0]

    page = (
        context.pages[0]
        if context.pages
        else context.new_page()
    )

    return playwright, browser, context, page