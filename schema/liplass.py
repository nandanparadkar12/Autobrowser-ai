import requests

response = requests.get(
    "http://127.0.0.1:9222/json/version"
)

data = response.json()

ws_url = data["webSocketDebuggerUrl"]

uuid = ws_url.split("/devtools/browser/")[-1]

print("WebSocket:", ws_url)
print("UUID:", uuid)