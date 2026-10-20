project/
│
├── agents/
│   ├── main_agent.py
│   ├── browser_agent.py
│   └── desktop_agent.py
│
├── tools/
│   ├── browser/
│   │   ├── goto.py
│   │   ├── click.py
│   │   ├── fill.py
│   │   └── screenshot.py
│   │  
│   └── desktop/
│       ├── open_app.py
│       ├── click.py
│       ├── type.py
│       └── file_operations.py
│__ Skills/
│   ├── browser/
│   │   ├── Workflow.py
│   │   ├── click.py
│   │   ├── fill.py
│   │   └── screenshot.py
│   │
│   └── desktop/
│       ├── Workflow.py
│       ├── click.py
│       ├── type.py
│       └── file_operations.py
├── graph/
│   └── graph.py
│
├── schema/
│   └── state.py
│
└── main.py


                    CLOUD / SERVER
              ┌──────────────────────┐
              │       Docker         │
              │                      │
              │  LangGraph           │
              │  Agent Logic         │
              │  LLM                 │
              │  Vector DB / Memory  │
              │  API                 │
              │  WebSocket Server    │
              └──────────┬───────────┘
                         │
                    WebSocket
                         │
                         ▼
              ┌──────────────────────┐
              │   Local Connector    │
              │      (Bridge)        │
              └──────────┬───────────┘
                         │
                       CDP
                         │
                         ▼
              ┌──────────────────────┐
              │   User's Chrome      │
              │                      │
              │ Gmail / WhatsApp /   │
              │ YouTube / Websites   │
              └──────────────────────┘
                    USER'S PC
                    