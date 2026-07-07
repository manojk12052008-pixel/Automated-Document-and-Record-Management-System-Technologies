// Base URL of the Flask backend
const API_BASE = "http://127.0.0.1:5000/api";

const uploadForm = document.getElementById("uploadForm");
const uploadStatus = document.getElementById("uploadStatus");
const recordsBody = document.getElementById("recordsBody");
const emptyMsg = document.getElementById("emptyMsg");
const searchInput = document.getElementById("searchInput");
const categoryFilter = document.getElementById("categoryFilter");
const searchBtn = document.getElementById("searchBtn");
const clearBtn = document.getElementById("clearBtn");

// ---------------------------------------------------------------------
// Load and render records
// ---------------------------------------------------------------------
async function loadRecords() {
  const search = searchInput.value.trim();
  const category = categoryFilter.value;

  const params = new URLSearchParams();
  if (search) params.append("search", search);
  if (category) params.append("category", category);

  try {
    const res = await fetch(`${API_BASE}/documents?${params.toString()}`);
    const data = await res.json();
    renderTable(data);
  } catch (err) {
    console.error(err);
    recordsBody.innerHTML = "";
    emptyMsg.style.display = "block";
    emptyMsg.textContent = "Could not connect to backend. Is app.py running?";
  }
}

function renderTable(records) {
  recordsBody.innerHTML = "";

  if (!records || records.length === 0) {
    emptyMsg.style.display = "block";
    emptyMsg.textContent = "No documents found.";
    return;
  }
  emptyMsg.style.display = "none";

  records.forEach((doc) => {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td>${doc.id}</td>
      <td>${escapeHtml(doc.title)}</td>
      <td>${escapeHtml(doc.category)}</td>
      <td>${escapeHtml(doc.description || "")}</td>
      <td>${escapeHtml(doc.original_name)}</td>
      <td>${doc.uploaded_at}</td>
      <td>
        <button class="action-btn download-btn" onclick="downloadDoc(${doc.id})">Download</button>
        <button class="action-btn edit-btn" onclick="editDoc(${doc.id}, '${escapeAttr(doc.title)}', '${escapeAttr(doc.category)}', '${escapeAttr(doc.description || "")}')">Edit</button>
        <button class="action-btn delete-btn" onclick="deleteDoc(${doc.id})">Delete</button>
      </td>
    `;
    recordsBody.appendChild(tr);
  });
}

function escapeHtml(str) {
  const div = document.createElement("div");
  div.textContent = str;
  return div.innerHTML;
}

function escapeAttr(str) {
  return String(str).replace(/'/g, "\\'");
}

// ---------------------------------------------------------------------
// Upload new document
// ---------------------------------------------------------------------
uploadForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  uploadStatus.textContent = "Uploading...";
  uploadStatus.style.color = "#555";

  const formData = new FormData(uploadForm);

  try {
    const res = await fetch(`${API_BASE}/documents`, {
      method: "POST",
      body: formData,
    });
    const data = await res.json();

    if (!res.ok) {
      uploadStatus.textContent = data.error || "Upload failed.";
      uploadStatus.style.color = "red";
      return;
    }

    uploadStatus.textContent = "Uploaded successfully!";
    uploadStatus.style.color = "green";
    uploadForm.reset();
    loadRecords();
  } catch (err) {
    console.error(err);
    uploadStatus.textContent = "Could not connect to backend.";
    uploadStatus.style.color = "red";
  }
});

// ---------------------------------------------------------------------
// Download
// ---------------------------------------------------------------------
function downloadDoc(id) {
  window.open(`${API_BASE}/documents/${id}/download`, "_blank");
}

// ---------------------------------------------------------------------
// Edit (simple prompt-based edit for a mini project)
// ---------------------------------------------------------------------
async function editDoc(id, currentTitle, currentCategory, currentDescription) {
  const newTitle = prompt("Edit Title:", currentTitle);
  if (newTitle === null) return;
  const newCategory = prompt("Edit Category:", currentCategory);
  if (newCategory === null) return;
  const newDescription = prompt("Edit Description:", currentDescription);
  if (newDescription === null) return;

  try {
    const res = await fetch(`${API_BASE}/documents/${id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: newTitle,
        category: newCategory,
        description: newDescription,
      }),
    });
    if (!res.ok) {
      const data = await res.json();
      alert(data.error || "Update failed.");
      return;
    }
    loadRecords();
  } catch (err) {
    console.error(err);
    alert("Could not connect to backend.");
  }
}

// ---------------------------------------------------------------------
// Delete
// ---------------------------------------------------------------------
async function deleteDoc(id) {
  if (!confirm("Are you sure you want to delete this document?")) return;

  try {
    const res = await fetch(`${API_BASE}/documents/${id}`, { method: "DELETE" });
    if (!res.ok) {
      const data = await res.json();
      alert(data.error || "Delete failed.");
      return;
    }
    loadRecords();
  } catch (err) {
    console.error(err);
    alert("Could not connect to backend.");
  }
}

// ---------------------------------------------------------------------
// Search / filter events
// ---------------------------------------------------------------------
searchBtn.addEventListener("click", loadRecords);
clearBtn.addEventListener("click", () => {
  searchInput.value = "";
  categoryFilter.value = "";
  loadRecords();
});
searchInput.addEventListener("keyup", (e) => {
  if (e.key === "Enter") loadRecords();
});

// Initial load
loadRecords();
