// Daily Brew client-side helpers (Product gallery, Support copy-reply, Brew Buddy chat)

document.addEventListener("DOMContentLoaded", () => {
  initGallerySwitchers();
  initCopyButtons();
  initChatbot();
});

function initGallerySwitchers() {
  const mainImg = document.getElementById("product-main-image");
  const thumbs = document.querySelectorAll(".gallery-thumb");
  if (!mainImg || !thumbs.length) return;

  thumbs.forEach((thumb) => {
    thumb.addEventListener("click", () => {
      const src = thumb.getAttribute("data-src");
      const alt = thumb.getAttribute("data-alt");
      if (src) mainImg.setAttribute("src", src);
      if (alt) mainImg.setAttribute("alt", alt);
      thumbs.forEach((t) => t.classList.remove("active"));
      thumb.classList.add("active");
    });
  });
}

function initCopyButtons() {
  document.querySelectorAll(".copy-reply-btn").forEach((btn) => {
    btn.addEventListener("click", async () => {
      const targetId = btn.getAttribute("data-target");
      const textarea = targetId ? document.getElementById(targetId) : null;
      if (!textarea) return;
      try {
        await navigator.clipboard.writeText(textarea.value);
        const original = btn.innerHTML;
        btn.innerHTML = '<i class="bi bi-check2-circle me-1"></i>Copied';
        btn.classList.replace("btn-espresso", "btn-success");
        setTimeout(() => {
          btn.innerHTML = original;
          btn.classList.replace("btn-success", "btn-espresso");
        }, 1600);
      } catch (_err) {
        textarea.select();
        document.execCommand("copy");
      }
    });
  });
}

function initChatbot() {
  const form = document.getElementById("chat-form");
  const input = document.getElementById("chat-input");
  const messagesEl = document.getElementById("chat-messages");
  const clearBtn = document.getElementById("clear-chat-btn");
  const countrySelect = document.getElementById("chat-country");
  const langSelect = document.getElementById("chat-lang");
  const cacheToggle = document.getElementById("chat-use-cache");
  if (!form || !input || !messagesEl) return;

  const welcomeText = messagesEl.getAttribute("data-welcome") || "Hi! Ask Brew Buddy anything about Daily Brew.";

  function appendBubble(role, text, meta = null) {
    const wrapper = document.createElement("div");
    wrapper.className = `d-flex flex-column mb-3 ${role === "user" ? "align-items-end" : "align-items-start"}`;

    const bubble = document.createElement("div");
    bubble.className = `chat-bubble ${role === "user" ? "chat-bubble-user" : "chat-bubble-bot"}`;
    bubble.textContent = text; // Escapes HTML safely against XSS
    wrapper.appendChild(bubble);

    if (meta && role === "bot") {
      const metaLine = document.createElement("div");
      metaLine.className = "chat-meta-tag mt-1 px-1";
      const cacheTag = meta.cache_hit ? " | Cache HIT" : "";
      const skipTag = meta.skipped_llm && !meta.cache_hit ? " | LLM Skipped (Rule)" : "";
      const kbTag = Array.isArray(meta.retrieved_ids) && meta.retrieved_ids.length
        ? ` | KB: ${meta.retrieved_ids.join(", ")}`
        : "";
      metaLine.textContent = `Model: ${meta.model}${skipTag}${cacheTag}${kbTag} | ${meta.latency_s}s`;
      wrapper.appendChild(metaLine);
    }

    messagesEl.appendChild(wrapper);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  function appendLoader() {
    const loader = document.createElement("div");
    loader.id = "chat-loading-bubble";
    loader.className = "d-flex align-items-start mb-3";
    loader.innerHTML =
      '<div class="chat-bubble chat-bubble-bot text-muted"><span class="spinner-border spinner-border-sm me-2" role="status"></span>Brewing your answer...</div>';
    messagesEl.appendChild(loader);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  function removeLoader() {
    const existing = document.getElementById("chat-loading-bubble");
    if (existing) existing.remove();
  }

  async function sendQuestion(questionText) {
    const trimmed = questionText.trim();
    if (!trimmed) return;

    appendBubble("user", trimmed);
    input.value = "";
    input.disabled = true;
    appendLoader();

    try {
      const resp = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: trimmed,
          country: countrySelect ? countrySelect.value : "india",
          language: langSelect ? langSelect.value : "en",
          use_cache: cacheToggle ? cacheToggle.checked : true,
        }),
      });
      const data = await resp.json();
      removeLoader();
      if (!resp.ok || !data.ok) {
        appendBubble("bot", data.error || "Sorry, Brew Buddy could not respond right now. Please try again.");
      } else {
        appendBubble("bot", data.answer, data.meta || null);
      }
    } catch (_err) {
      removeLoader();
      appendBubble("bot", "Network error while contacting Brew Buddy. Please check your connection.");
    } finally {
      input.disabled = false;
      input.focus();
    }
  }

  form.addEventListener("submit", (e) => {
    e.preventDefault();
    sendQuestion(input.value);
  });

  document.querySelectorAll(".suggested-q-btn").forEach((btn) => {
    btn.addEventListener("click", () => {
      const q = btn.getAttribute("data-question") || btn.textContent;
      sendQuestion(q);
    });
  });

  if (clearBtn) {
    clearBtn.addEventListener("click", () => {
      messagesEl.innerHTML = "";
      appendBubble("bot", welcomeText);
    });
  }
}
