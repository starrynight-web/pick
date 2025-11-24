(function () {
  if (window.PickTaskAssistantLoaded) return;
  window.PickTaskAssistantLoaded = true;

  const GOOGLE_API_KEY = "AIzaSyAM9Zl4mkbRiY3X1YVk1AF_ZMwknBfFVi0"; // <-- TEMPORARY FOR TESTING ONLY

  // --- Styles ---
  const style = document.createElement("style");
  style.textContent = `
    .pt-chat-btn {
      position: fixed;
      bottom: 20px;
      right: 20px;
      width: 60px;
      height: 60px;
      border-radius: 50%;
      background: linear-gradient(135deg, var(--primary-teal), var(--primary-green));
      display: flex;
      align-items: center;
      justify-content: center;
      color: white;
      cursor: pointer;
      font-size: 24px;
      z-index: 9999;
      box-shadow: var(--shadow-lg);
      border: none;
      transition: all 0.3s ease;
    }
    .pt-chat-btn:hover {
      transform: translateY(-2px);
      box-shadow: var(--shadow-xl);
    }
    .pt-chat-popup {
      position: fixed;
      bottom: 90px;
      right: 20px;
      width: 400px;
      height: 520px;
      background: var(--white);
      border-radius: var(--border-radius);
      box-shadow: var(--shadow-xl);
      display: none;
      flex-direction: column;
      overflow: hidden;
      z-index: 9998;
      border: 1px solid var(--gray-200);
    }
    .pt-chat-popup.active { display: flex; }
    .pt-header {
      background: linear-gradient(135deg, var(--primary-teal), var(--primary-green));
      padding: 1rem 1.25rem;
      color: white;
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-weight: 600;
      font-size: 1rem;
    }
    .pt-body {
      flex: 1;
      padding: 1rem;
      overflow-y: auto;
      background: var(--gray-50);
      display: flex;
      flex-direction: column;
      gap: 0.75rem;
    }
    .pt-input-box {
      padding: 1rem;
      background: var(--white);
      border-top: 1px solid var(--gray-200);
      display: flex;
      gap: 0.75rem;
      align-items: center;
    }
    .pt-input-box input {
      flex: 1;
      padding: 0.75rem 1rem;
      border-radius: var(--border-radius-sm);
      border: 2px solid var(--gray-300);
      background: var(--white);
      font-size: 0.9rem;
      transition: all 0.3s ease;
    }
    .pt-input-box input:focus {
      outline: none;
      border-color: var(--primary-teal);
      box-shadow: 0 0 0 3px rgba(123, 104, 238, 0.1);
    }
    .pt-input-box button {
      background: linear-gradient(135deg, var(--primary-teal), var(--primary-green));
      border: none;
      padding: 0.75rem 1.25rem;
      border-radius: var(--border-radius-sm);
      color: white;
      cursor: pointer;
      font-weight: 600;
      font-size: 0.9rem;
      transition: all 0.3s ease;
      display: flex;
      align-items: center;
      gap: 0.5rem;
    }
    .pt-input-box button:hover {
      transform: translateY(-1px);
      box-shadow: var(--shadow-md);
    }
    .pt-msg {
      padding: 0.75rem 1rem;
      border-radius: var(--border-radius);
      margin-bottom: 0.25rem;
      max-width: 85%;
      font-size: 0.9rem;
      line-height: 1.4;
      position: relative;
      animation: fadeIn 0.3s ease;
    }
    .pt-user {
      background: linear-gradient(135deg, var(--primary-teal), var(--primary-green));
      color: white;
      margin-left: auto;
      border-bottom-right-radius: 4px;
    }
    .pt-bot {
      background: var(--white);
      color: var(--gray-800);
      margin-right: auto;
      border: 1px solid var(--gray-200);
      border-bottom-left-radius: 4px;
      box-shadow: var(--shadow);
    }
    .pt-close-btn {
      background: none;
      border: none;
      color: white;
      font-size: 1.5rem;
      cursor: pointer;
      width: 32px;
      height: 32px;
      border-radius: var(--border-radius-sm);
      display: flex;
      align-items: center;
      justify-content: center;
      transition: all 0.2s ease;
    }
    .pt-close-btn:hover {
      background: rgba(255, 255, 255, 0.1);
    }
    @keyframes fadeIn {
      from {
        opacity: 0;
        transform: translateY(10px);
      }
      to {
        opacity: 1;
        transform: translateY(0);
      }
    }
    /* Scrollbar styling */
    .pt-body::-webkit-scrollbar {
      width: 6px;
    }
    .pt-body::-webkit-scrollbar-track {
      background: var(--gray-100);
    }
    .pt-body::-webkit-scrollbar-thumb {
      background: var(--gray-400);
      border-radius: 3px;
    }
    .pt-body::-webkit-scrollbar-thumb:hover {
      background: var(--gray-500);
    }
  `;
  document.head.appendChild(style);

  // --- UI HTML ---
  document.body.insertAdjacentHTML(
    "beforeend",
    `
    <div class="pt-chat-btn">
      <i class="fas fa-robot"></i>
    </div>

    <div class="pt-chat-popup" id="ptChat">
      <div class="pt-header">
        <span>PickTask Assistant</span>
        <button class="pt-close-btn" id="ptClose">
          <i class="fas fa-times"></i>
        </button>
      </div>
      <div class="pt-body" id="ptBody">
        <div class="pt-msg pt-bot">
          <strong>Hello! I'm PickTask Assistant. 👋</strong><br>
          I can help you create tasks, organize team workflow, suggest priorities, and explain PickTask features. How can I help you today?
        </div>
      </div>
      <div class="pt-input-box">
        <input type="text" id="ptInput" placeholder="Ask anything about tasks or productivity...">
        <button id="ptSend">
          <i class="fas fa-paper-plane"></i>
          Send
        </button>
      </div>
    </div>
  `
  );

  // --- Elements ---
  const btn = document.querySelector(".pt-chat-btn");
  const popup = document.getElementById("ptChat");
  const closeBtn = document.getElementById("ptClose");
  const body = document.getElementById("ptBody");
  const input = document.getElementById("ptInput");
  const send = document.getElementById("ptSend");

  // --- Toggle Popup ---
  btn.onclick = () => {
    popup.classList.toggle("active");
    if (popup.classList.contains("active")) {
      input.focus();
    }
  };

  closeBtn.onclick = () => popup.classList.remove("active");

  // --- Add Message ---
  function addMessage(text, type) {
    const msg = document.createElement("div");
    msg.classList.add("pt-msg", type === "user" ? "pt-user" : "pt-bot");
    msg.textContent = text;
    body.appendChild(msg);
    body.scrollTop = body.scrollHeight;
  }

  // --- Send Message ---
  async function sendMessage() {
    const text = input.value.trim();
    if (!text) return;

    addMessage(text, "user");
    input.value = "";
    input.disabled = true;
    send.disabled = true;
    send.innerHTML = '<i class="fas fa-spinner fa-spin"></i> Sending...';

    try {
      const res = await fetch(
        `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key=${GOOGLE_API_KEY}`,
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            contents: [
              {
                role: "model",
                parts: [
                  {
                    text: "You are PickTask Assistant, a helpful AI for a task management application called PickTask. Keep responses concise, professional, and focused on productivity, task management, team collaboration, project workflow, and related topics. Provide practical advice and helpful tips. If asked about unrelated topics, politely redirect back to PickTask-related subjects.",
                  },
                ],
              },
              { role: "user", parts: [{ text }] },
            ],
          }),
        }
      );

      const data = await res.json();
      const reply =
        data?.candidates?.[0]?.content?.parts?.[0]?.text ||
        "I apologize, but I'm having trouble responding right now. Please try again shortly.";
      addMessage(reply, "bot");
    } catch (e) {
      addMessage(
        "Sorry, I'm experiencing connection issues. Please check your internet connection and try again.",
        "bot"
      );
      console.error("PickTask Assistant Error:", e);
    } finally {
      input.disabled = false;
      send.disabled = false;
      send.innerHTML = '<i class="fas fa-paper-plane"></i> Send';
      input.focus();
    }
  }

  send.onclick = sendMessage;
  input.addEventListener("keypress", (e) => {
    if (e.key === "Enter") {
      sendMessage();
    }
  });

  // Close popup when clicking outside
  document.addEventListener("click", (e) => {
    if (
      popup.classList.contains("active") &&
      !popup.contains(e.target) &&
      !btn.contains(e.target)
    ) {
      popup.classList.remove("active");
    }
  });

  // Close with Escape key
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && popup.classList.contains("active")) {
      popup.classList.remove("active");
    }
  });

  console.log("PickTask Assistant initialized with enhanced theme");
})();
