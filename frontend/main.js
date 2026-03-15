// frontend/main.js

const API_BASE = "http://127.0.0.1:8000";

const uploadForm = document.getElementById("upload-form");
const uploadStatus = document.getElementById("upload-status");
const currentManualIdEl = document.getElementById("current-manual-id");
const uploadBtn = document.getElementById("upload-btn");

const askForm = document.getElementById("ask-form");
const askStatus = document.getElementById("ask-status");
const askBtn = document.getElementById("ask-btn");
const answerContainer = document.getElementById("answer-container");
const answerEl = document.getElementById("answer");
const sourcesEl = document.getElementById("sources");

let currentManualId = null;

// Helper to set status messages
function setStatus(el, message, type = "") {
  el.textContent = message;
  el.className = "status";
  if (type) el.classList.add(type);
}

// Show backend connection status on load
async function checkBackend() {
  const el = document.getElementById("upload-status");
  try {
    const res = await fetch(`${API_BASE}/health`);
    if (res.ok) {
      setStatus(el, "Backend connected. You can upload a PDF.", "success");
    } else {
      setStatus(el, "Backend returned an error. Check that the server is running on port 8001.", "error");
    }
  } catch (_) {
    setStatus(el, "Cannot reach the backend. Start it with: cd backend && python -m uvicorn app:app --host 127.0.0.1 --port 8001", "error");
  }
}
checkBackend();

// --------- Upload Manual ---------
uploadForm.addEventListener("submit", async (e) => {
  e.preventDefault();

  const fileInput = document.getElementById("manual-file");
  const idInput = document.getElementById("manual-id");

  if (!fileInput.files[0]) {
    setStatus(uploadStatus, "Please select a PDF file first.", "error");
    return;
  }

  const file = fileInput.files[0];
  const manualId = idInput.value.trim();

  const formData = new FormData();
  formData.append("file", file);
  if (manualId) {
    formData.append("manual_id", manualId);
  }

  uploadBtn.disabled = true;
  setStatus(uploadStatus, "Uploading and indexing manual...", "");

  try {
    const res = await fetch(`${API_BASE}/upload_manual`, {
      method: "POST",
      body: formData,
    });

    const responseText = await res.text();
    if (!res.ok) {
      let detail = responseText;
      try {
        const errJson = JSON.parse(responseText);
        if (errJson.detail) detail = typeof errJson.detail === "string" ? errJson.detail : JSON.stringify(errJson.detail);
      } catch (_) {}
      throw new Error(detail);
    }

    const data = JSON.parse(responseText);

    currentManualId = data.manual_id;
    currentManualIdEl.textContent = currentManualId;

    setStatus(
      uploadStatus,
      `Manual indexed successfully. ID: ${data.manual_id}, chunks: ${data.num_chunks}`,
      "success"
    );
  } catch (err) {
    console.error(err);
    setStatus(uploadStatus, err.message || "Upload failed.", "error");
  } finally {
    uploadBtn.disabled = false;
  }
});

// --------- Ask Question ---------
askForm.addEventListener("submit", async (e) => {
  e.preventDefault();

  if (!currentManualId) {
    setStatus(
      askStatus,
      "Please upload and index a manual first. No manual_id available.",
      "error"
    );
    return;
  }

  const questionInput = document.getElementById("question");
  const topKInput = document.getElementById("top-k");

  const question = questionInput.value.trim();
  if (!question) {
    setStatus(askStatus, "Please enter a question.", "error");
    return;
  }

  const topK = topKInput.value.trim();
  const payload = {
    manual_id: currentManualId,
    question: question,
  };
  if (topK) {
    const parsed = parseInt(topK, 10);
    if (!isNaN(parsed) && parsed > 0) {
      payload.top_k = parsed;
    }
  }

  askBtn.disabled = true;
  setStatus(askStatus, "Thinking with RAG...", "");
  answerContainer.style.display = "none";

  try {
    const res = await fetch(`${API_BASE}/ask`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });

    if (!res.ok) {
      const errorText = await res.text();
      throw new Error(`Ask failed: ${res.status} - ${errorText}`);
    }

    const data = await res.json();
    setStatus(askStatus, "Answer received.", "success");

    // Show answer
    answerEl.textContent = data.answer || "(no answer)";
    answerContainer.style.display = "block";

    // Show sources
    sourcesEl.innerHTML = "";
    if (data.sources && data.sources.length > 0) {
      data.sources.forEach((src) => {
      const div = document.createElement("div");
      div.className = "source-item";
      const pagePart = src.page !== null && src.page !== undefined ? `, page=${src.page}` : "";
      div.textContent = `manual_id=${src.manual_id}${pagePart}, chunk_id=${src.chunk_id} → ${src.preview}`;
      sourcesEl.appendChild(div);
    });

    } else {
      const div = document.createElement("div");
      div.className = "small";
      div.textContent = "No source chunks returned.";
      sourcesEl.appendChild(div);
    }
  } catch (err) {
    console.error(err);
    setStatus(askStatus, err.message || "Ask failed.", "error");
  } finally {
    askBtn.disabled = false;
  }
});
