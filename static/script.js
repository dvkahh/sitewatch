
let websites = [];
let chart = null;
let previousStatuses = new Map();
let refreshing = false;
let chartRequestId = 0;

const $ = (id) => document.getElementById(id);

const modal = $("add-modal");
const chartSelect = $("chart-website");


// Prevent HTML injection from user-provided data
function escapeHTML(value) {
    return String(value ?? "").replace(
        /[&<>"']/g,
        char => ({
            "&": "&amp;",
            "<": "&lt;",
            ">": "&gt;",
            '"': "&quot;",
            "'": "&#39;"
        })[char]
    );
}


// Reusable API helper
async function api(url, options = {}) {

    const response = await fetch(url, {
        ...options,
        headers: {
            "Content-Type": "application/json",
            ...options.headers
        }
    });

    const data = await response.json();

    if (!response.ok) {
        throw new Error(data.error || "Request failed");
    }

    return data;
}


// Convert SQLite UTC timestamps to local time
function formatTime(value) {

    if (!value) return "—";

    const date = new Date(
        value.replace(" ", "T") + "Z"
    );

    return date.toLocaleString();
}


// Display notifications
function toast(message, type = "success") {

    const element = document.createElement("div");

    element.className = `toast ${type}`;
    element.textContent = message;

    $("toast-container").appendChild(element);

    setTimeout(() => element.remove(), 5000);
}


// Update overview cards
function updateStats() {

    $("total-count").textContent = websites.length;

    $("up-count").textContent =
        websites.filter(s => s.status === "UP").length;

    $("slow-count").textContent =
        websites.filter(s => s.status === "SLOW").length;

    $("down-count").textContent =
        websites.filter(s => s.status === "DOWN").length;
}


// Render website table
function renderWebsites() {

    const search = $("search-input").value.toLowerCase();

    const filtered = websites.filter(site =>
        site.name.toLowerCase().includes(search) ||
        site.url.toLowerCase().includes(search)
    );

    const tbody = $("website-table");

    if (!filtered.length) {
        tbody.innerHTML = `
            <tr>
                <td colspan="6" class="empty-state">
                    No websites found. Add a monitor to begin.
                </td>
            </tr>
        `;
        return;
    }

    tbody.innerHTML = filtered.map(site => {

        const status = site.status.toLowerCase();

        const uptime = site.uptime === null
            ? "—"
            : `${site.uptime.toFixed(2)}%`;

        const latency = site.response_time === null
            ? "—"
            : `${Math.round(site.response_time)} ms`;

        return `
            <tr>
                <td>
                    <div class="site-name">
                        ${escapeHTML(site.name)}
                    </div>
                    <div class="site-url">
                        ${escapeHTML(site.url)}
                    </div>
                </td>

                <td>
                    <span class="status status-${status}">
                        ● ${escapeHTML(site.status)}
                    </span>
                </td>

                <td>${uptime}</td>
                <td>${latency}</td>

                <td>
                    ${escapeHTML(formatTime(site.checked_at))}
                </td>

                <td>
                    <button class="action-btn"
                            data-action="check"
                            data-id="${site.id}">
                        Check
                    </button>

                    <button class="action-btn"
                            data-action="chart"
                            data-id="${site.id}">
                        Chart
                    </button>

                    <button class="action-btn delete-btn"
                            data-action="delete"
                            data-id="${site.id}">
                        Remove
                    </button>
                </td>
            </tr>
        `;

    }).join("");
}


// Populate website chart selector
function updateChartOptions() {

    const selected = chartSelect.value;

    chartSelect.innerHTML = `
        <option value="">Select a website</option>
        ${websites.map(site => `
            <option value="${site.id}">
                ${escapeHTML(site.name)}
            </option>
        `).join("")}
    `;

    if (websites.some(s => String(s.id) === selected)) {
        chartSelect.value = selected;
    } else if (websites.length) {
        chartSelect.value = websites[0].id;
    }
}


// Render response-time chart
async function updateChart() {

    const id = chartSelect.value;
    const requestId = ++chartRequestId;

    if (!id) {
        if (chart) {
            chart.destroy();
            chart = null;
        }
        return;
    }

    if (typeof Chart === "undefined") {
        throw new Error("Chart.js could not be loaded");
    }

    const history = await api(
        `/api/websites/${id}/history?limit=50`
    );

    // Ignore outdated responses
    if (requestId !== chartRequestId) return;

    const labels = history.map(item =>
        new Date(
            item.checked_at.replace(" ", "T") + "Z"
        ).toLocaleTimeString()
    );

    const values = history.map(item =>
        item.response_time
    );

    const colors = history.map(item => {
        if (item.status === "DOWN") return "#f87171";
        if (item.status === "SLOW") return "#fbbf24";
        return "#34d399";
    });

    if (chart) {

        chart.data.labels = labels;
        chart.data.datasets[0].data = values;
        chart.data.datasets[0].pointBackgroundColor = colors;

        chart.update("none");
        return;
    }

    chart = new Chart($("response-chart"), {

        type: "line",

        data: {
            labels,
            datasets: [{
                label: "Response time (ms)",
                data: values,
                borderColor: "#818cf8",
                backgroundColor: "#6366f115",
                pointBackgroundColor: colors,
                pointRadius: 4,
                borderWidth: 2,
                tension: 0.3,
                fill: true,
                spanGaps: false
            }]
        },

        options: {
            responsive: true,
            maintainAspectRatio: false,

            plugins: {
                legend: {
                    labels: { color: "#94a3b8" }
                }
            },

            scales: {
                x: {
                    ticks: {
                        color: "#94a3b8",
                        maxTicksLimit: 8
                    },
                    grid: { display: false }
                },

                y: {
                    beginAtZero: true,
                    ticks: {
                        color: "#94a3b8",
                        callback: value => `${value} ms`
                    },
                    grid: { color: "#263247" }
                }
            }
        }
    });
}


// Display incident history
function renderIncidents(incidents) {

    const active = incidents.filter(i => !i.resolved_at);

    $("incident-count").textContent =
        `${active.length} active`;

    const container = $("incident-list");

    if (!incidents.length) {
        container.innerHTML = `
            <div class="empty-state">
                No incidents detected.
            </div>
        `;
        return;
    }

    container.innerHTML = incidents.map(incident => {

        const resolved = Boolean(incident.resolved_at);

        const style = resolved
            ? "resolved"
            : incident.status.toLowerCase();

        return `
            <article class="incident-card ${style}">

                <div class="incident-header">
                    <strong>
                        ${escapeHTML(incident.website_name)}
                    </strong>

                    <span class="status status-${
                        resolved ? "up" :
                        incident.status.toLowerCase()
                    }">
                        ${resolved ? "RESOLVED" :
                            escapeHTML(incident.status)}
                    </span>
                </div>

                <p>${escapeHTML(incident.error)}</p>

                <p>
                    Started:
                    ${escapeHTML(formatTime(incident.started_at))}
                </p>

                ${resolved ? `
                    <p>
                        Resolved:
                        ${escapeHTML(formatTime(incident.resolved_at))}
                    </p>
                ` : ""}

                <div class="ai-explanation">
                    <strong>AI INCIDENT ANALYSIS</strong>
                    <p>${escapeHTML(
                        incident.ai_explanation ||
                        "AI explanation not available yet."
                    )}</p>
                </div>

            </article>
        `;

    }).join("");
}


// Detect status transitions
function detectAlerts() {

    const currentStatuses = new Map();

    websites.forEach(site => {

        const previous = previousStatuses.get(site.id);

        if (site.status === "DOWN" && previous !== "DOWN") {
            toast(`${site.name} is DOWN`, "error");
        }

        if (
            previous === "DOWN" &&
            ["UP", "SLOW"].includes(site.status)
        ) {
            toast(`${site.name} has recovered`);
        }

        currentStatuses.set(site.id, site.status);
    });

    previousStatuses = currentStatuses;
}


// Refresh dashboard
async function refreshDashboard() {

    if (refreshing) return;

    refreshing = true;

    try {

        const [sites, incidents] = await Promise.all([
            api("/api/websites"),
            api("/api/incidents")
        ]);

        websites = sites;

        detectAlerts();
        updateStats();
        renderWebsites();
        updateChartOptions();
        renderIncidents(incidents);

        $("connection-status").textContent =
            "● Live monitoring";

        $("connection-status").style.color = "#34d399";

        $("last-updated").textContent =
            `Updated ${new Date().toLocaleTimeString()}`;

        try {
            await updateChart();
        } catch (error) {
            console.error("Chart error:", error);
        }

    } catch (error) {

        $("connection-status").textContent =
            "● Connection error";

        $("connection-status").style.color = "#f87171";

        console.error(error);

    } finally {
        refreshing = false;
    }
}


// Add website
$("add-form").addEventListener("submit", async event => {

    event.preventDefault();

    const button = $("submit-btn");

    button.disabled = true;
    button.textContent = "Checking website...";
    $("form-error").textContent = "";

    try {

        await api("/api/websites", {
            method: "POST",
            body: JSON.stringify({
                name: $("website-name").value.trim(),
                url: $("website-url").value.trim()
            })
        });

        modal.close();
        $("add-form").reset();

        toast("Website added successfully");

        await refreshDashboard();

    } catch (error) {

        $("form-error").textContent = error.message;

    } finally {

        button.disabled = false;
        button.textContent = "Start Monitoring";
    }
});


// Handle website actions
$("website-table").addEventListener("click", async event => {

    const button = event.target.closest("[data-action]");

    if (!button) return;

    const id = button.dataset.id;
    const action = button.dataset.action;

    if (action === "chart") {
        chartSelect.value = id;
        updateChart().catch(error =>
            toast(error.message, "error")
        );
        return;
    }

    if (
        action === "delete" &&
        !confirm("Remove this website and its monitoring history?")
    ) {
        return;
    }

    button.disabled = true;

    try {

        if (action === "check") {

            const result = await api(
                `/api/websites/${id}/check`,
                { method: "POST" }
            );

            toast(`Check completed: ${result.status}`);

        } else if (action === "delete") {

            await api(`/api/websites/${id}`, {
                method: "DELETE"
            });

            toast("Website removed");
        }

        await refreshDashboard();

    } catch (error) {

        toast(error.message, "error");

    } finally {
        button.disabled = false;
    }
});


// UI event listeners
$("add-btn").addEventListener("click", () => {
    $("form-error").textContent = "";
    modal.showModal();
});

$("close-modal").addEventListener("click", () => {
    modal.close();
});

$("search-input").addEventListener(
    "input",
    renderWebsites
);

chartSelect.addEventListener("change", () => {
    updateChart().catch(error =>
        toast(error.message, "error")
    );
});


// Initial load and automatic refresh
refreshDashboard();

setInterval(refreshDashboard, 10000);
