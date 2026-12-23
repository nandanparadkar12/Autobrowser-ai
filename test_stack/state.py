from pydantic import BaseModel, Field, ConfigDict
from typing import Any, Optional,Literal , TypedDict


class AgentState(BaseModel):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    user_input: str

    llm_outputs: list[dict] = Field(default_factory=list)
    vector_results: list[dict] = Field(default_factory=list)
    pipeline: list[dict] = Field(default_factory=list)
    step: int = 0
    locators: dict[str, Any] = Field(default_factory=dict)

    page: Any = None
    playwright: Any = None
    browser: Any = None
    context: Any = None

    dom_UI: Optional[list[str]] = None
    sequential_workflow: list[str] = Field(default_factory=list)
    functions: list[str] = Field(default_factory=list)          # FIX: ek ch, purna allowed list

    dom_result: Optional[Any] = None
    target_text: str = ""
    subtasks: list = Field(default_factory=list)
    segments: list = Field(default_factory=list)
    agents: list = Field(default_factory=list)
    workflow_indexes: list = Field(default_factory=list)
    task_index: int = 0
    clarify: str | None = None
    initial_result: Optional[Any] = None

    phase: str = "initial"                                      # FIX: default
    workflow: list | None = None                                # FIX: default
    Dom_values: list | None = None                              # FIX: default

    dom_requirement: Optional[str] = None                       # NEW
    route_value: Optional[str] = None                           # NEW
    batch_functions: Optional[list[str]] = None                 # NEW
    plan_sig: Optional[str] = None
    plan_repeat: int = 0
    done_steps: Optional[list] = None
class WorkflowResult(BaseModel):

    model_config = ConfigDict(extra="forbid")

    sequential_workflow: list[str] = Field(min_length=1)
    functions: list[str] = Field(min_length=1)
    dom_required: list[str] = []
class DomElement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    step: int
    workflow_action: str
    status: str
    element: Optional[dict[str, Any]] = None


class DomResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dom_elements: list[DomElement] = Field(default_factory=list)

class MemoryDecision(BaseModel):
    decision: Literal["reuse_full", "reuse_partial", "use_subtasks"]
    subtasks: list[str] = Field(default_factory=list)
    reason: str

class SubtaskResult(BaseModel):
    sequencial_Task: list[str] = Field(description="Ordered small subtasks extracted from the user task")

class Segment(BaseModel):
    subtasks: list[str]
    agent: Literal[
        "Simple_Task_Agent",
        "Known_Task_Agent",
        "Partially_Known_Task_Agent",
        "Unknown_Task_Agent",
    ]
    workflow_index: Optional[int] = None

class AgentSelection(BaseModel):
    segments: list[Segment]

class State(TypedDict):
    user_task: str
    subtasks: list[str]
    agents: list[str]
    workflow_indexes: list
    index: int
    results: list[str]
    failed: bool

class PlanResult(BaseModel):
    clarify: Optional[str] = None
    subtasks: list[str] = Field(default_factory=list)
    agents: list[Literal[
        "Simple_Task_Agent",
        "Known_Task_Agent",
        "Partially_Known_Task_Agent",
        "Unknown_Task_Agent",
    ]] = Field(default_factory=list)
    workflow_indexes: list[Optional[int]] = Field(default_factory=list)
    reason: str = ""