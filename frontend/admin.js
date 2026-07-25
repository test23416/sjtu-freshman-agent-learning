const form = document.getElementById("uploadForm");
const adminPassword = document.getElementById("adminPassword");
const titleInput = document.getElementById("titleInput");
const categorySelect = document.getElementById("categorySelect");
const yearInput = document.getElementById("yearInput");
const fileInput = document.getElementById("fileInput");
const uploadButton = document.getElementById("uploadButton");
const refreshButton = document.getElementById("refreshButton");
const exportButton = document.getElementById("exportButton");
const statusText = document.getElementById("statusText");
const knowledgeList = document.getElementById("knowledgeList");

const PASSWORD_KEY = "sjtu_admin_password";

function setStatus(message, type = "") {
  statusText.textContent = message;
  statusText.className = `status ${type}`.trim();
}

function getPassword() {
  return adminPassword.value.trim();
}

function savePassword() {
  const password = getPassword();
  if (password) {
    sessionStorage.setItem(PASSWORD_KEY, password);
  }
}

function adminHeaders() {
  return {
    "X-Admin-Password": getPassword(),
  };
}

async function parseResponse(response) {
  let data = null;
  try {
    data = await response.json();
  } catch {
    data = {};
  }

  if (!response.ok) {
    throw new Error(data.detail || "请求失败");
  }

  return data;
}

function renderItems(items) {
  if (!items.length) {
    knowledgeList.innerHTML = '<div class="empty">还没有导入资料。</div>';
    return;
  }

  knowledgeList.innerHTML = items
    .map(
      (item) => `
        <article class="item">
          <div>
            <p class="item-title">${escapeHtml(item.title || "未命名资料")}</p>
            <div class="item-meta">
              ${escapeHtml(item.category_label || item.category || "其他资料")}
              ${item.year ? ` · ${escapeHtml(item.year)}` : ""}
              ${item.updated_at ? ` · ${escapeHtml(item.updated_at)}` : ""}
              <br />
              Markdown：${escapeHtml(item.knowledge_file || "-")}
            </div>
          </div>
          <button class="danger" data-id="${escapeHtml(item.id)}">删除</button>
        </article>
      `,
    )
    .join("");
}

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

async function loadKnowledge() {
  if (!getPassword()) {
    renderItems([]);
    setStatus("请输入管理密码后刷新列表");
    return;
  }

  savePassword();
  setStatus("正在读取资料列表...");
  try {
    const response = await fetch("/api/admin/knowledge", {
      headers: adminHeaders(),
    });
    const data = await parseResponse(response);
    renderItems(data.items || []);
    setStatus("资料列表已更新", "ok");
  } catch (error) {
    console.error("load knowledge failed", error);
    setStatus(error.message || "读取失败", "error");
  }
}

async function uploadKnowledge(event) {
  event.preventDefault();

  const file = fileInput.files[0];
  if (!file) {
    setStatus("请选择 PDF 文件", "error");
    return;
  }

  if (!getPassword()) {
    setStatus("请输入管理密码", "error");
    return;
  }

  const body = new FormData();
  body.append("title", titleInput.value.trim());
  body.append("category", categorySelect.value);
  body.append("year", yearInput.value.trim());
  body.append("overwrite", "true");
  body.append("file", file);

  savePassword();
  uploadButton.disabled = true;
  setStatus("正在上传并转换 PDF...");

  try {
    const response = await fetch("/api/admin/knowledge/upload", {
      method: "POST",
      headers: adminHeaders(),
      body,
    });
    await parseResponse(response);
    form.reset();
    adminPassword.value = sessionStorage.getItem(PASSWORD_KEY) || "";
    setStatus("资料已导入，知识库已刷新", "ok");
    await loadKnowledge();
  } catch (error) {
    console.error("upload knowledge failed", error);
    setStatus(error.message || "上传失败", "error");
  } finally {
    uploadButton.disabled = false;
  }
}

async function deleteKnowledge(itemId) {
  if (!itemId || !getPassword()) {
    return;
  }

  if (!confirm("确定删除这份资料吗？")) {
    return;
  }

  setStatus("正在删除资料...");
  try {
    const response = await fetch(`/api/admin/knowledge/${encodeURIComponent(itemId)}`, {
      method: "DELETE",
      headers: adminHeaders(),
    });
    await parseResponse(response);
    setStatus("资料已删除，知识库已刷新", "ok");
    await loadKnowledge();
  } catch (error) {
    console.error("delete knowledge failed", error);
    setStatus(error.message || "删除失败", "error");
  }
}

async function exportKnowledge() {
  if (!getPassword()) {
    setStatus("请输入管理密码后导出", "error");
    return;
  }

  savePassword();
  exportButton.disabled = true;
  setStatus("正在生成资料包...");

  try {
    const response = await fetch("/api/admin/knowledge/export", {
      headers: adminHeaders(),
    });
    if (!response.ok) {
      await parseResponse(response);
    }

    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = `knowledge_export_${new Date()
      .toISOString()
      .slice(0, 19)
      .replace(/[-:T]/g, "")}.zip`;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    setStatus("资料包已导出", "ok");
  } catch (error) {
    console.error("export knowledge failed", error);
    setStatus(error.message || "导出失败", "error");
  } finally {
    exportButton.disabled = false;
  }
}

form.addEventListener("submit", uploadKnowledge);
refreshButton.addEventListener("click", loadKnowledge);
exportButton.addEventListener("click", exportKnowledge);
knowledgeList.addEventListener("click", (event) => {
  const button = event.target.closest("button[data-id]");
  if (button) {
    deleteKnowledge(button.dataset.id);
  }
});

adminPassword.value = sessionStorage.getItem(PASSWORD_KEY) || "";
loadKnowledge();
