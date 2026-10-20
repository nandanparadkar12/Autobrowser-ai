
from pydantic import BaseModel, Field, ConfigDict
from typing import Any, Optional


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

    # Visible texts from Node_Vision_Extractor
    dom_UI: Optional[list[str]] = None

    sequential_workflow: list[str] = Field(default_factory=list)
    functions: list[str] = Field(default_factory=list)

    # DOM elements extracted by Node_DOM_Extractor
    dom_result: Optional[Any] = None

    # Text used to find a DOM element
    target_text: str = ""


class WorkflowResult(BaseModel):

    model_config = ConfigDict(extra="forbid")

    sequential_workflow: list[str] = Field(min_length=1)
    functions: list[str] = Field(min_length=1)

class DomElement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    step: int
    workflow_action: str
    status: str
    element: Optional[dict[str, Any]] = None


class DomResult(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dom_elements: list[DomElement] = Field(default_factory=list)