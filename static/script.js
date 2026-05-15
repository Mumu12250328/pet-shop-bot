// =========================================================================
// State
// =========================================================================
const state = {
  conversation: [],    // { role, content }
  productContext: "",
};

// =========================================================================
// DOM refs
// =========================================================================
const chatMessages = document.getElementById("chatMessages");
const userInput = document.getElementById("userInput");
const sendBtn = document.getElementById("sendBtn");
const clearChatBtn = document.getElementById("clearChatBtn");
const syncProductsBtn = document.getElementById("syncProductsBtn");
const productTextarea = document.getElementById("productContext");
const syncStatus = document.getElementById("syncStatus");
const productList = document.getElementById("productList");
const quickBtns = document.querySelectorAll(".quick-btn");
const queryLogisticsBtn = document.getElementById("queryLogisticsBtn");
const orderNoInput = document.getElementById("orderNoInput");
const logisticsResult = document.getElementById("logisticsResult");

// =========================================================================
// Init
// =========================================================================
document.addEventListener("DOMContentLoaded", () => {
  loadProducts();
  userInput.focus();
});

// =========================================================================
// Event listeners
// =========================================================================
sendBtn.addEventListener("click", handleSend);
userInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    handleSend();
  }
});
clearChatBtn.addEventListener("click", clearChat);
syncProductsBtn.addEventListener("click", syncProducts);
queryLogisticsBtn.addEventListener("click", queryLogistics);
orderNoInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter") {
    e.preventDefault();
    queryLogistics();
  }
});

quickBtns.forEach((btn) => {
  btn.addEventListener("click", () => {
    userInput.value = btn.dataset.text;
    handleSend();
  });
});

// =========================================================================
// Product context
// =========================================================================
function syncProducts() {
  state.productContext = productTextarea.value.trim();
  if (state.productContext) {
    syncStatus.textContent = "✅ 已同步";
    syncStatus.style.color = "#16a34a";
    setTimeout(() => { syncStatus.textContent = ""; }, 2000);
  } else {
    syncStatus.textContent = "⚠️ 内容为空";
    syncStatus.style.color = "#dc2626";
  }
}

async function loadProducts() {
  try {
    const res = await fetch("/api/products");
    const products = await res.json();
    renderProductList(products);
  } catch (err) {
    productList.innerHTML = '<p class="loading-text">加载失败</p>';
  }
}

async function queryLogistics() {
  const orderNo = orderNoInput.value.trim();
  if (!orderNo) {
    logisticsResult.innerHTML = '<p style="color:#dc2626">请输入订单号</p>';
    logisticsResult.classList.add("show");
    return;
  }

  try {
    const res = await fetch(`/api/logistics?order_no=${encodeURIComponent(orderNo)}`);
    const data = await res.json();

    if (data.error) {
      logisticsResult.innerHTML = `<p style="color:#dc2626">${escapeHtml(data.error)}</p>`;
    } else {
      const timelineHtml = data.timeline
        .map((t, i) => {
          const isLatest = i === data.timeline.length - 1;
          return `<div class="timeline-item${isLatest ? ' latest' : ''}">${t.time}  ${t.desc} - ${t.location}</div>`;
        })
        .join("");

      logisticsResult.innerHTML = `
        <div class="order-status">${data.status}</div>
        <div class="order-meta">${data.carrier} · ${data.tracking_no}</div>
        <div class="order-meta">${data.eta}</div>
        <div class="timeline">${timelineHtml}</div>
      `;
    }
    logisticsResult.classList.add("show");
  } catch (err) {
    logisticsResult.innerHTML = '<p style="color:#dc2626">查询失败，请稍后重试</p>';
    logisticsResult.classList.add("show");
  }
}

function renderProductList(products) {
  if (!products.length) {
    productList.innerHTML = '<p class="loading-text">暂无商品数据</p>';
    return;
  }
  productList.innerHTML = products
    .map(
      (p) => `
    <div class="product-item">
      <div class="name">${escapeHtml(p.name)}</div>
      <div class="meta">
        ${escapeHtml(p.category)} · ${escapeHtml(p.pet_type === "all" ? "猫犬通用" : p.pet_type === "dog" ? "狗狗" : "猫咪")} · <span class="price">¥${p.price}</span>
      </div>
    </div>`
    )
    .join("");
}

// =========================================================================
// Chat core
// =========================================================================
async function handleSend() {
  const text = userInput.value.trim();
  if (!text) return;

  // Disable input while waiting
  setInputEnabled(false);

  // Add user message to UI
  appendMessage("user", text);

  // Add to conversation
  state.conversation.push({ role: "user", content: text });

  // Clear input
  userInput.value = "";
  userInput.focus();

  // Show typing indicator
  const typingMsg = appendMessage("assistant", "", true);

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        message: text,
        history: state.conversation.slice(0, -1), // exclude the just-added user msg
        product_context: state.productContext,
      }),
    });

    const data = await res.json();

    // Remove typing indicator
    typingMsg.remove();

    if (data.error) {
      appendMessage("assistant", `抱歉，出了点问题：${data.error}`);
    } else {
      appendMessage("assistant", data.reply);
      state.conversation.push({ role: "assistant", content: data.reply });
    }
  } catch (err) {
    typingMsg.remove();
    appendMessage("assistant", "网络请求失败，请检查服务是否正常运行。");
  }

  setInputEnabled(true);
  userInput.focus();
}

// =========================================================================
// UI helpers
// =========================================================================
function appendMessage(role, content, isTyping = false) {
  const msgDiv = document.createElement("div");
  msgDiv.className = `message ${role}`;

  const avatar = role === "user" ? "👤" : "🐾";
  msgDiv.innerHTML = `
    <div class="message-avatar">${avatar}</div>
    <div class="message-bubble">
      ${isTyping
        ? '<div class="typing-dots"><span></span><span></span><span></span></div>'
        : formatContent(content)
      }
    </div>
  `;

  chatMessages.appendChild(msgDiv);
  scrollToBottom();
  return msgDiv;
}

function formatContent(text) {
  // Escape HTML first, then convert **bold** and line breaks
  let out = escapeHtml(text);
  out = out.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
  out = out.replace(/\n/g, "<br>");
  return out;
}

function setInputEnabled(enabled) {
  userInput.disabled = !enabled;
  sendBtn.disabled = !enabled;
}

function clearChat() {
  state.conversation = [];
  chatMessages.innerHTML = `
    <div class="message assistant">
      <div class="message-avatar">🐾</div>
      <div class="message-bubble">
        <p>对话已清空～有什么可以帮你的？</p>
      </div>
    </div>`;
}

function scrollToBottom() {
  chatMessages.scrollTop = chatMessages.scrollHeight;
}

function escapeHtml(str) {
  const map = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
  return str.replace(/[&<>"']/g, (c) => map[c]);
}
