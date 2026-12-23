
const API_URL = "";

const input = document.getElementById("userInput");
const sendButton = document.getElementById("sendButton");
const messages = document.getElementById("messages");
const welcomeScreen = document.getElementById("welcomeScreen");
const apiStatus = document.getElementById("apiStatus");

let isRunning = false;

// Check backend connection
async function checkAPI() {
    try {
        const response = await fetch(`${API_URL}/health`);

        if (!response.ok) throw new Error("API unavailable");

        apiStatus.textContent = "Connected";
    } catch (error) {
        apiStatus.textContent = "Disconnected";
    }
}

checkAPI();

// Add message to chat
function addMessage(role, text, result = null) {
    const message = document.createElement("div");
    message.className = `message ${role}`;

    const avatar = document.createElement("div");
    avatar.className = "avatar";
    avatar.textContent = role === "user" ? "U" : "◈";

    const content = document.createElement("div");
    content.className = "message-content";
    content.textContent = text;

    if (result !== null) {
        const details = document.createElement("details");
        details.className = "result-box";

        const summary = document.createElement("summary");
        summary.textContent = "View execution response";

        const pre = document.createElement("pre");
        pre.textContent = JSON.stringify(result, null, 2);

        details.append(summary, pre);
        content.appendChild(details);
    }

    message.append(avatar, content);
    messages.appendChild(message);

    document.getElementById("chatArea").scrollTop =
        document.getElementById("chatArea").scrollHeight;

    return content;
}

// Show loading message
function showLoading() {
    return addMessage("assistant", "Orbit is executing your task...");
}

// Send task to FastAPI
async function sendMessage() {
    const userInput = input.value.trim();

    if (!userInput || isRunning) return;

    welcomeScreen.style.display = "none";

    addMessage("user", userInput);

    input.value = "";
    input.style.height = "auto";

    isRunning = true;
    sendButton.disabled = true;

    const loadingContent = showLoading();

    try {
        const response = await fetch(`${API_URL}/tasks/run`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                user_input: userInput,
                target_text: ""
            })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(
                data.detail || `HTTP Error ${response.status}`
            );
        }

        loadingContent.textContent = "Task execution completed successfully.";

        const details = document.createElement("details");
        details.className = "result-box";

        const summary = document.createElement("summary");
        summary.textContent = "View execution response";

        const pre = document.createElement("pre");
        pre.textContent = JSON.stringify(data, null, 2);

        details.append(summary, pre);
        loadingContent.appendChild(details);

    } catch (error) {
        loadingContent.textContent = `Task failed: ${error.message}`;
    } finally {
        isRunning = false;
        sendButton.disabled = false;
        input.focus();
    }
}

// Send button
sendButton.addEventListener("click", sendMessage);

// Enter to send, Shift + Enter for new line
input.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
});

// Auto resize input
input.addEventListener("input", () => {
    input.style.height = "auto";
    input.style.height = `${input.scrollHeight}px`;
});

// New chat
document.getElementById("newChat").addEventListener("click", () => {
    if (isRunning) return;

    messages.innerHTML = "";
    welcomeScreen.style.display = "block";
    input.value = "";
});

// Suggestion buttons
document.querySelectorAll(".suggestion").forEach(button => {
    button.addEventListener("click", () => {
        input.value = button.dataset.prompt;
        sendMessage();
    });
});
