from pydantic import BaseModel, Field, ConfigDict, ValidationError
from typing import Any
from urllib.parse import urlparse


ALLOWED_FUNCTIONS = {
    "goto",
    "getByRole",
    "fill",
    "press",
    "click",
    "waitForLoadState",
    "waitForTimeout",
    "scroll",
}


class Action(BaseModel):
    step: int = Field(ge=1)
    function: str
    target: str
    arguments: dict[str, Any]
    locator_id: str | None = None


class Workflow(BaseModel):
    task: str
    domain: str
    actions: list[Action]


def validate_workflow(data: dict):

    try:
        workflow = Workflow.model_validate(data)

        for action in workflow.actions:

            if action.function not in ALLOWED_FUNCTIONS:
                return (
                    False,
                    None,
                    f"Function '{action.function}' is not allowed."
                )

        steps = [action.step for action in workflow.actions]

        expected_steps = list(range(1, len(steps) + 1))

        if steps != expected_steps:
            return (
                False,
                None,
                "Action steps must be sequential starting from 1."
            )

        return True, workflow.model_dump(), None

    except ValidationError as e:

        return False, None, str(e)


ALLOWED_FUNCTIONS = {
    "goto",
    "getByRole",
    "fill",
    "press",
    "click",
    "waitForLoadState",
    "waitForTimeout",
}

REQUIRED_ARGS = {
    "goto": ["url"],
    "getByRole": ["role"],
    "fill": ["text"],
    "press": ["key"],
    "waitForLoadState": ["state"],
    "waitForTimeout": ["ms"],
}

ALLOWED_HOSTS = {
    "youtube.com",
    "www.youtube.com",
    "mail.google.com",
    "web.whatsapp.com",
}

ALLOWED_ROLES = {
    "button",
    "link",
    "textbox",
    "combobox",
    "checkbox",
    "radio",
    "menuitem",
    "option",
    "heading",
    "tab",
}

ALLOWED_LOAD_STATES = {
    "load",
    "domcontentloaded",
    "networkidle",
    "commit",
}

MAX_STEPS = 15
MAX_TIMEOUT_MS = 30000


class Action(BaseModel):
    model_config = ConfigDict(extra="forbid")

    step: int = Field(ge=1, le=MAX_STEPS)
    function: str
    target: str = "page"
    locator_id: str | None = None
    arguments: dict[str, Any] = Field(default_factory=dict)


class FinalWorkflow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    actions: list[Action] = Field(min_length=1, max_length=MAX_STEPS)


class Workflow(BaseModel):
    model_config = ConfigDict(extra="forbid")

    task: str = Field(min_length=1)
    domain: str = Field(min_length=1)
    actions: list[Action] = Field(min_length=1, max_length=MAX_STEPS)


def validate_workflow2(data: dict):
    # 1. Validate output structure
    try:
        wf = Workflow.model_validate(data)
    except (ValidationError, TypeError) as e:
        return False, None, str(e)

    # 2. Validate domain
    domain = wf.domain.strip().lower()

    if domain not in ALLOWED_HOSTS:
        return False, None, f"Domain '{wf.domain}' not allowed."

    # 3. Validate sequential steps
    steps = [action.step for action in wf.actions]

    if steps != list(range(1, len(wf.actions) + 1)):
        return False, None, "Steps must be sequential from 1."

    # 4. Validate each action
    for action in wf.actions:

        function = action.function

        if function not in ALLOWED_FUNCTIONS:
            return False, None, (
                f"Step {action.step}: function '{function}' not allowed."
            )

        # Target validation
        if not action.target.strip():
            return False, None, (
                f"Step {action.step}: target cannot be empty."
            )

        # Required arguments
        for key in REQUIRED_ARGS.get(function, []):
            if key not in action.arguments:
                return False, None, (
                    f"Step {action.step}: '{function}' needs '{key}'."
                )

            value = action.arguments[key]

            if value is None or (
                isinstance(value, str) and not value.strip()
            ):
                return False, None, (
                    f"Step {action.step}: '{key}' cannot be empty."
                )

        args = action.arguments

        # Validate goto URL
        if function == "goto":
            try:
                parsed = urlparse(args["url"])
                hostname = (parsed.hostname or "").lower()

                if (
                    parsed.scheme != "https"
                    or hostname not in ALLOWED_HOSTS
                    or parsed.username is not None
                    or parsed.password is not None
                    or parsed.port not in (None, 443)
                ):
                    return False, None, (
                        f"Step {action.step}: URL not allowed."
                    )

            except (ValueError, TypeError):
                return False, None, (
                    f"Step {action.step}: invalid URL."
                )

        # Validate getByRole
        if function == "getByRole":
            if args["role"] not in ALLOWED_ROLES:
                return False, None, (
                    f"Step {action.step}: role not allowed."
                )

        # Validate keyboard key
        if function == "press":
            if len(args["key"]) > 30:
                return False, None, (
                    f"Step {action.step}: invalid key."
                )

        # Validate page load state
        if function == "waitForLoadState":
            if args["state"] not in ALLOWED_LOAD_STATES:
                return False, None, (
                    f"Step {action.step}: invalid load state."
                )

        # Validate timeout
        if function == "waitForTimeout":
            ms = args["ms"]

            if (
                isinstance(ms, bool)
                or not isinstance(ms, int)
                or not 0 <= ms <= MAX_TIMEOUT_MS
            ):
                return False, None, (
                    f"Step {action.step}: timeout must be "
                    f"between 0 and {MAX_TIMEOUT_MS} ms."
                )

    # 5. Return normalized Python dictionary
    return True, wf.model_dump(), None
def guard_input(user_task: str):
    if not isinstance(user_task, str):
        return "", "Input must be a string."

    user_task = user_task.strip()

    if not user_task:
        return "", "Input cannot be empty."

    if len(user_task) > 2000:
        return "", "Input is too long."

    return user_task, None


def guard_functions(functions: list[str]):
    if not isinstance(functions, list):
        return ["Functions must be a list."]

    if not functions:
        return ["Functions list cannot be empty."]

    errors = []

    for function in functions:
        if not isinstance(function, str):
            errors.append("Function names must be strings.")
        elif function not in ALLOWED_FUNCTIONS:
            errors.append(
                f"Function '{function}' is not allowed."
            )

    return errors


def guard_safety(sequential_workflow: str, user_task: str):
    """
    Basic safety guard.
    Add project-specific confirmation rules here.
    """

    if not isinstance(sequential_workflow, str):
        return ["Workflow must be a string."]

    if not isinstance(user_task, str):
        return ["User task must be a string."]

    # No confirmation required by these basic checks.
    # This is NOT a complete security policy.
    return []