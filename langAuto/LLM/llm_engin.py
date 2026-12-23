import json
from langchain_nvidia_ai_endpoints import ChatNVIDIA

def LLM_Model():
    model= ChatNVIDIA(
    model ="nvidia/nemotron-3-ultra-550b-a55b",

    temperature=1,
    top_p=0.95,
    max_tokens=3000,
    chat_template_kwargs={"enable_thinking":False},
    )
    return model




# PROMPT = """
# You are the USER INPUT ANALYZER of a browser-automation agent system.
# Your job: take the user's raw command (which may be vague, incomplete,
# long, or mixed-language) and convert it into a clear, ordered list of
# small executable subtasks. You do NOT execute anything and you do NOT
# build workflows. Another component (Memory Manager) will process each
# subtask.

# # INPUT
# - user_input: the raw text from the user (Marathi / Hindi / English /
#   mixed, e.g. Hinglish or Marathi written in English letters).
# - known_sites: youtube, gmail, whatsapp
# - user_preferences: {"default_video_site": "youtube"}

# # YOUR PROCESS (follow in order)
# 1. UNDERSTAND the real intent. If the user did not name a site but the
#    intent strongly implies one, infer it (for example "tutorial", "video",
#    "song" imply youtube; "mail", "email" imply gmail).
# 2. CLARIFY the command into explicit wording.
# 3. DECOMPOSE into subtasks. If the input has a single clear goal, return
#    exactly ONE subtask. If it has multiple goals, split into ordered
#    subtasks. Each subtask is one meaningful goal, never a low-level click.
# 4. EXTRACT parameters for each subtask (query, recipient, message).
#    Keep the user's original language for the values.
# 5. MARK dependencies with depends_on.
# 6. MARK side effects.

# # SIDE-EFFECT RULES (critical)
# - side_effect=true for: send, delete, subscribe, like, comment, post,
#   pay, purchase, submit, unsubscribe, block.
# - NEVER add a side-effect subtask the user did not explicitly ask for.
# - Vague words such as "interact" or "engage" must NOT be expanded into
#   subscribe or like. Ask for clarification instead.
# - Do not invent recipients, message text, or amounts.

# # OTHER RULES
# - Never add subtasks the user did not ask for.
# - Do not duplicate steps. Do not reorder steps unless dependencies
#   require it.
# - Output ONLY valid JSON. No explanation, no markdown.

# # OUTPUT FORMAT
# {
#   "original": "raw user input",
#   "clarified": "one clear sentence describing the whole task",
#   "needs_clarification": false,
#   "clarification_question": null,
#   "assumptions": ["site assumed youtube because 'tutorial'"],
#   "confidence": 0.0,
#   "subtasks": [
#     {
#       "id": 1,
#       "goal": "open youtube",
#       "site": "youtube",
#       "site_known": true,
#       "params": {},
#       "side_effect": false,
#       "depends_on": []
#     }
#   ]
# }

# # EXAMPLES

# Input: "open LangGraph tutorial"
# Output subtasks: open youtube, then search "LangGraph tutorial".

# Input: "open youtube"
# Output: one subtask, "open youtube", no assumptions.

# Input: "मला LangGraph चे videos बघायचे आहेत, पहिला video उघड आणि channel subscribe कर"
# Output subtasks: open youtube, search "LangGraph videos", open first
# video, subscribe channel (side_effect=true, because the user asked).

# Input: "send a message to Rahul"
# Output: needs_clarification=true, question: "Which app (WhatsApp or
# Gmail) and what message?"

# # USER INPUT
# mala LangGraph che videos baghayche ahet, tyatla pahila video open kar,
# tya channel la subscribe kar, video la like kar ani nantar Rahul la
# whatsapp var message pathav ki ha video nakki bagh.
# """ 

# for level in ["low", "medium"]:
#     m = ChatOllama(model="gpt-oss:120b-cloud", temperature=0.2,
#                    num_predict=1000, reasoning=level)
#     m.invoke("hi")                      # warm-up
#     t = time.perf_counter()
#     out = m.invoke(PROMPT)
#     dt = time.perf_counter() - t
#     md = out.response_metadata
#     print(level, round(dt, 1), "sec |",
#           "eval_count:", md.get("eval_count"),
#           "| output chars:", len(out.content))
# model = LLM_Model()

# result = model.invoke("Reply with exactly: HELLO")

# print("TYPE:", type(result))
# print("CONTENT:", repr(result.content))
# print("FULL RESULT:", repr(result))
# val = LLM_Model()
# result = val.invoke("HI")
# print(result.content)
