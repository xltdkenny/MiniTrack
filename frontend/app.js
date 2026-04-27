const state = {
  token: localStorage.getItem("minitrack.token") || "",
  user: null,
  view: "boards",
  departments: [],
  boards: [],
  columns: [],
  tasks: [],
  notifications: [],
  selectedDepartmentId: null,
  selectedBoardId: null,
  error: "",
};

const app = document.querySelector("#app");

const routes = [
  { id: "boards", label: "Доски" },
  { id: "departments", label: "Отделы" },
  { id: "notifications", label: "Уведомления" },
  { id: "profile", label: "Профиль" },
];

function setError(message) {
  state.error = message || "";
  render();
}

function authHeaders() {
  return state.token ? { Authorization: `Bearer ${state.token}` } : {};
}

async function api(path, options = {}) {
  const response = await fetch(path, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...authHeaders(),
      ...(options.headers || {}),
    },
  });

  if (!response.ok) {
    let message = `Ошибка ${response.status}`;
    try {
      const payload = await response.json();
      message = payload.message || payload.error || JSON.stringify(payload);
    } catch (_) {
      message = await response.text();
    }
    throw new Error(message);
  }

  if (response.status === 204) {
    return null;
  }

  const text = await response.text();
  return text ? JSON.parse(text) : null;
}

async function boot() {
  if (!state.token) {
    renderLogin();
    return;
  }

  try {
    state.user = await api("/auth/token");
    await refreshWorkspace();
    render();
  } catch (error) {
    localStorage.removeItem("minitrack.token");
    state.token = "";
    state.user = null;
    renderLogin(error.message);
  }
}

async function refreshWorkspace() {
  const [departments, boards] = await Promise.all([api("/departments/"), api("/boards/")]);
  state.departments = departments;
  state.boards = boards;

  if (!state.selectedDepartmentId && departments.length) {
    state.selectedDepartmentId = departments[0].id;
  }

  if (!state.selectedBoardId && boards.length) {
    state.selectedBoardId = boards[0].id;
  }

  await refreshBoardData();
}

async function refreshBoardData() {
  if (!state.selectedBoardId) {
    state.columns = [];
    state.tasks = [];
    return;
  }
  const [columns, tasks] = await Promise.all([
    api(`/columns/?boardId=${state.selectedBoardId}`),
    api(`/tasks/?boardId=${state.selectedBoardId}`),
  ]);
  state.columns = columns;
  state.tasks = tasks;
}

async function refreshNotifications() {
  if (!state.user) {
    state.notifications = [];
    return;
  }
  state.notifications = await api(`/notifications/?userId=${state.user.id}&page=1&limit=50`);
}

function renderLogin(error = "") {
  app.className = "app-shell";
  app.innerHTML = `
    <section class="login-page">
      <div class="login-panel">
        <div class="brand-row">
          <div class="brand-mark">M</div>
          <div>
            <h1 class="brand-title">MiniTrack</h1>
            <p class="brand-subtitle">Рабочее пространство команды</p>
          </div>
        </div>
        <form id="login-form" class="form-grid">
          <label class="field">
            <span>Email</span>
            <input name="email" type="email" value="admin@minitrack.dev" autocomplete="username" required />
          </label>
          <label class="field">
            <span>Пароль</span>
            <input name="password" type="password" value="admin123" autocomplete="current-password" required />
          </label>
          <button class="button" type="submit">Войти</button>
          <div class="notice">${escapeHtml(error)}</div>
        </form>
      </div>
    </section>
  `;

  document.querySelector("#login-form").addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    try {
      const payload = await api("/auth/login", {
        method: "POST",
        body: JSON.stringify({
          email: form.get("email"),
          password: form.get("password"),
        }),
      });
      state.token = payload.token;
      localStorage.setItem("minitrack.token", payload.token);
      await boot();
    } catch (loginError) {
      renderLogin(loginError.message);
    }
  });
}

function render() {
  if (!state.token || !state.user) {
    renderLogin();
    return;
  }

  app.className = "workspace";
  app.innerHTML = `
    <aside class="sidebar">
      <div class="brand-row">
        <div class="brand-mark">M</div>
        <div>
          <h1 class="brand-title">MiniTrack</h1>
          <p class="brand-subtitle">${escapeHtml(state.user.role)}</p>
        </div>
      </div>
      <nav class="nav">
        ${routes.map((route) => `<button class="${state.view === route.id ? "active" : ""}" data-view="${route.id}">${route.label}</button>`).join("")}
      </nav>
      <div class="sidebar-footer">
        <div class="item-title">${escapeHtml(state.user.name || state.user.email || "Пользователь")}</div>
        <div class="item-meta">${escapeHtml(state.user.email || "")}</div>
      </div>
    </aside>
    <section class="main">
      <header class="topbar">
        <div>
          <h1>${viewTitle()}</h1>
          <p class="muted">${viewSubtitle()}</p>
        </div>
        <div class="toolbar">
          <button class="button secondary" id="refresh-btn" type="button">Обновить</button>
          <button class="button secondary" id="logout-btn" type="button">Выйти</button>
        </div>
      </header>
      <div class="content">
        <div class="error-box ${state.error ? "visible" : ""}">${escapeHtml(state.error)}</div>
        ${renderView()}
      </div>
    </section>
  `;

  bindCommonEvents();
  bindViewEvents();
}

function viewTitle() {
  if (state.view === "departments") return "Отделы";
  if (state.view === "notifications") return "Уведомления";
  if (state.view === "profile") return "Профиль";
  return "Доски и задачи";
}

function viewSubtitle() {
  if (state.view === "departments") return "Команды, отделы и принадлежность досок";
  if (state.view === "notifications") return "События по задачам и комментариям";
  if (state.view === "profile") return "Текущий пользователь и права доступа";
  return "Канбан-доска, колонки и задачи";
}

function renderView() {
  if (state.view === "departments") return renderDepartments();
  if (state.view === "notifications") return renderNotifications();
  if (state.view === "profile") return renderProfile();
  return renderBoards();
}

function renderBoards() {
  const boards = state.selectedDepartmentId
    ? state.boards.filter((board) => board.departmentId === state.selectedDepartmentId)
    : state.boards;
  const selectedBoard = state.boards.find((board) => board.id === state.selectedBoardId);

  return `
    <div class="layout-grid">
      <aside class="panel">
        <div class="panel-header"><h2>Навигация</h2></div>
        <div class="panel-body form-grid">
          <label class="field">
            <span>Отдел</span>
            <select id="department-select">
              <option value="">Все отделы</option>
              ${state.departments.map((department) => `
                <option value="${department.id}" ${department.id === state.selectedDepartmentId ? "selected" : ""}>${escapeHtml(department.name)}</option>
              `).join("")}
            </select>
          </label>
          <form id="board-form" class="form-grid">
            <label class="field">
              <span>Новая доска</span>
              <input name="name" placeholder="Например, Sprint 12" required />
            </label>
            <button class="button" type="submit">Создать доску</button>
          </form>
          <div class="list">
            ${boards.length ? boards.map((board) => `
              <button class="list-item ${board.id === state.selectedBoardId ? "selected" : ""}" data-board-id="${board.id}" type="button">
                <span class="item-main">
                  <span class="item-title">${escapeHtml(board.name)}</span>
                  <span class="item-meta">ID ${board.id}</span>
                </span>
              </button>
            `).join("") : `<div class="empty">Создайте первую доску</div>`}
          </div>
        </div>
      </aside>
      <section class="panel">
        <div class="panel-header">
          <h2>${escapeHtml(selectedBoard?.name || "Доска не выбрана")}</h2>
          <form id="column-form" class="toolbar">
            <input name="name" placeholder="Новая колонка" ${state.selectedBoardId ? "" : "disabled"} required />
            <button class="button secondary" type="submit" ${state.selectedBoardId ? "" : "disabled"}>Добавить</button>
          </form>
        </div>
        <div class="panel-body">
          ${state.selectedBoardId ? renderKanban() : `<div class="empty">Выберите или создайте доску</div>`}
        </div>
      </section>
    </div>
  `;
}

function renderKanban() {
  if (!state.columns.length) {
    return `
      <div class="empty">На доске пока нет колонок. Добавьте Backlog, To Do, In Progress, Review или Done.</div>
    `;
  }

  return `
    <div class="kanban">
      ${state.columns.map((column) => {
        const tasks = state.tasks.filter((task) => task.columnId === column.id);
        return `
          <article class="column">
            <div class="column-header">
              <strong>${escapeHtml(column.name)}</strong>
              <span class="badge">${tasks.length}</span>
            </div>
            <div class="task-list">
              ${tasks.map(renderTaskCard).join("")}
              <form class="task-form form-grid" data-column-id="${column.id}">
                <label class="field">
                  <span>Новая задача</span>
                  <input name="name" placeholder="Название" required />
                </label>
                <label class="field">
                  <span>Приоритет</span>
                  <select name="priority">
                    <option value="">Без приоритета</option>
                    <option value="low">Low</option>
                    <option value="medium">Medium</option>
                    <option value="high">High</option>
                  </select>
                </label>
                <button class="button secondary" type="submit">Создать</button>
              </form>
            </div>
          </article>
        `;
      }).join("")}
    </div>
  `;
}

function renderTaskCard(task) {
  const deadline = task.deadline ? new Date(task.deadline).toLocaleDateString("ru-RU") : "";
  return `
    <article class="task-card">
      <h3>${escapeHtml(task.name)}</h3>
      <div class="muted">${escapeHtml(task.description || "Описание не заполнено")}</div>
      <div class="badge-row">
        ${task.priority ? `<span class="badge warn">${escapeHtml(task.priority)}</span>` : ""}
        ${task.assigneeId ? `<span class="badge">Исполнитель #${task.assigneeId}</span>` : ""}
        ${deadline ? `<span class="badge ok">${deadline}</span>` : ""}
      </div>
    </article>
  `;
}

function renderDepartments() {
  return `
    <div class="layout-grid">
      <aside class="panel">
        <div class="panel-header"><h2>Новый отдел</h2></div>
        <div class="panel-body">
          <form id="department-form" class="form-grid">
            <label class="field">
              <span>Название</span>
              <input name="name" placeholder="Разработка" required />
            </label>
            <button class="button" type="submit">Создать отдел</button>
          </form>
        </div>
      </aside>
      <section class="panel">
        <div class="panel-header"><h2>Список отделов</h2></div>
        <div class="panel-body">
          <div class="list">
            ${state.departments.length ? state.departments.map((department) => `
              <div class="list-item">
                <div class="item-main">
                  <div class="item-title">${escapeHtml(department.name)}</div>
                  <div class="item-meta">Пользователей: ${department.userIds.length}, досок: ${department.boardIds.length}</div>
                </div>
                <span class="badge">ID ${department.id}</span>
              </div>
            `).join("") : `<div class="empty">Отделов пока нет</div>`}
          </div>
        </div>
      </section>
    </div>
  `;
}

function renderNotifications() {
  return `
    <section class="panel">
      <div class="panel-header">
        <h2>Последние уведомления</h2>
        <button class="button secondary" id="load-notifications" type="button">Загрузить</button>
      </div>
      <div class="panel-body">
        <div class="list">
          ${state.notifications.length ? state.notifications.map((item) => `
            <div class="list-item">
              <div class="item-main">
                <div class="item-title">${escapeHtml(item.text)}</div>
                <div class="item-meta">${escapeHtml(item.eventType)} · ${new Date(item.createdAt).toLocaleString("ru-RU")}</div>
              </div>
              <span class="badge ${item.isRead ? "ok" : "warn"}">${item.isRead ? "Прочитано" : "Новое"}</span>
            </div>
          `).join("") : `<div class="empty">Нажмите «Загрузить», чтобы получить уведомления</div>`}
        </div>
      </div>
    </section>
  `;
}

function renderProfile() {
  return `
    <section class="panel">
      <div class="panel-header"><h2>${escapeHtml(state.user.name || "Пользователь")}</h2></div>
      <div class="panel-body">
        <div class="list">
          <div class="list-item"><span>Email</span><strong>${escapeHtml(state.user.email || "")}</strong></div>
          <div class="list-item"><span>Роль</span><strong>${escapeHtml(state.user.role)}</strong></div>
          <div class="list-item"><span>Отдел</span><strong>${state.user.departmentId || "Не указан"}</strong></div>
        </div>
        <h3 class="panel-title" style="margin-top: 18px;">Права</h3>
        <div class="badge-row">
          ${state.user.permissions.map((permission) => `<span class="badge">${escapeHtml(permission)}</span>`).join("")}
        </div>
      </div>
    </section>
  `;
}

function bindCommonEvents() {
  document.querySelectorAll("[data-view]").forEach((button) => {
    button.addEventListener("click", async () => {
      state.view = button.dataset.view;
      state.error = "";
      if (state.view === "notifications") await refreshNotifications().catch((error) => setError(error.message));
      render();
    });
  });

  document.querySelector("#logout-btn").addEventListener("click", () => {
    localStorage.removeItem("minitrack.token");
    state.token = "";
    state.user = null;
    renderLogin();
  });

  document.querySelector("#refresh-btn").addEventListener("click", async () => {
    try {
      state.error = "";
      await refreshWorkspace();
      if (state.view === "notifications") await refreshNotifications();
      render();
    } catch (error) {
      setError(error.message);
    }
  });
}

function bindViewEvents() {
  if (state.view === "boards") bindBoardEvents();
  if (state.view === "departments") bindDepartmentEvents();
  if (state.view === "notifications") bindNotificationEvents();
}

function bindBoardEvents() {
  document.querySelector("#department-select")?.addEventListener("change", async (event) => {
    state.selectedDepartmentId = event.target.value ? Number(event.target.value) : null;
    const board = state.boards.find((item) => !state.selectedDepartmentId || item.departmentId === state.selectedDepartmentId);
    state.selectedBoardId = board?.id || null;
    await refreshBoardData().catch((error) => setError(error.message));
    render();
  });

  document.querySelectorAll("[data-board-id]").forEach((button) => {
    button.addEventListener("click", async () => {
      state.selectedBoardId = Number(button.dataset.boardId);
      state.error = "";
      await refreshBoardData().catch((error) => setError(error.message));
      render();
    });
  });

  document.querySelector("#board-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    try {
      const departmentId = state.selectedDepartmentId || state.departments[0]?.id;
      if (!departmentId) throw new Error("Сначала создайте отдел");
      const board = await api("/boards/", {
        method: "POST",
        body: JSON.stringify({
          departmentId,
          name: form.get("name"),
          visibility: "department",
        }),
      });
      state.selectedBoardId = board.id;
      await refreshWorkspace();
      render();
    } catch (error) {
      setError(error.message);
    }
  });

  document.querySelector("#column-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    try {
      await api("/columns/", {
        method: "POST",
        body: JSON.stringify({ boardId: state.selectedBoardId, name: form.get("name") }),
      });
      await refreshBoardData();
      render();
    } catch (error) {
      setError(error.message);
    }
  });

  document.querySelectorAll(".task-form").forEach((formElement) => {
    formElement.addEventListener("submit", async (event) => {
      event.preventDefault();
      const form = new FormData(event.currentTarget);
      try {
        await api("/tasks/", {
          method: "POST",
          body: JSON.stringify({
            columnId: Number(event.currentTarget.dataset.columnId),
            name: form.get("name"),
            priority: form.get("priority") || null,
          }),
        });
        await refreshBoardData();
        render();
      } catch (error) {
        setError(error.message);
      }
    });
  });
}

function bindDepartmentEvents() {
  document.querySelector("#department-form")?.addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    try {
      const department = await api("/departments/", {
        method: "POST",
        body: JSON.stringify({ name: form.get("name") }),
      });
      state.selectedDepartmentId = department.id;
      await refreshWorkspace();
      render();
    } catch (error) {
      setError(error.message);
    }
  });
}

function bindNotificationEvents() {
  document.querySelector("#load-notifications")?.addEventListener("click", async () => {
    try {
      await refreshNotifications();
      render();
    } catch (error) {
      setError(error.message);
    }
  });
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

boot();
