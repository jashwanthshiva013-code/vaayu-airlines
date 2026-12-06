function sendMessage() {
    const input = document.getElementById("message");
    const message = input.value.trim();

    if (message === "") {
        return;
    }

    const chatBox = document.querySelector(".chat-box");

    // Display user message
    const userMessage = document.createElement("div");
    userMessage.className = "message user-message";
    userMessage.textContent = message;

    chatBox.appendChild(userMessage);

    // Clear input
    input.value = "";

    // Create loading message
    const loadingMessage = document.createElement("div");
    loadingMessage.className = "message bot-message";
    loadingMessage.textContent = "AI is typing...";

    chatBox.appendChild(loadingMessage);

    // Send message to Flask
    fetch("/chat", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({
            message: message
        })
    })
    .then(response => response.json())
    .then(data => {

        // Remove loading message
        loadingMessage.remove();

        // Display AI response
        const botMessage = document.createElement("div");
        botMessage.className = "message bot-message";
        botMessage.textContent = data.reply;

        chatBox.appendChild(botMessage);
    })
    .catch(error => {

        // Remove loading message
        loadingMessage.remove();

        console.error("Error:", error);

        // Display error message
        const botMessage = document.createElement("div");
        botMessage.className = "message bot-message";
        botMessage.textContent =
            "Sorry, something went wrong. Please try again.";

        chatBox.appendChild(botMessage);
    });
}


document.getElementById("message").addEventListener("keydown", function(event) {
    if (event.key === "Enter") {
        sendMessage();
    }
});