
let currentUser = null;
let tickets = [];
let approvals = [];
let selectedTicketId = null;

const $ = (id) => document.getElementById(id);

// Create elements using textContent so customer-provided text is not
// interpreted as HTML.
function addText(parent, tag, value, className = "") {
    const element = document.createElement(tag);
    element.textContent = value ?? "";

    if (className) {
        element.className = className;
    }

    parent.appendChild(element);
    return element;
}

async function apiRequest(path, options = {}) {
    const response = await fetch(path, {
        ...options,
        credentials: "same-origin",
        headers: {
            "Content-Type": "application/json",
            ...(options.headers || {})
        }
    });

    if (!response.ok) {
        const error = await response.json().catch(() => ({}));
        throw new Error(error.detail || `API error: ${response.status}`);
    }

    return response.json();
}

// Log in with a username and password; the server sets an HTTP-only cookie.
$("loginForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    $("loginMessage").textContent = "";

    try {
        const result = await apiRequest("/auth/login", {
            method: "POST",
            body: JSON.stringify({
                username: $("username").value.trim(),
                password: $("password").value
            })
        });

        currentUser = result.user;
        await loadDashboard();

        $("userInfo").textContent =
            `${currentUser.full_name} | ${currentUser.user_role.replace("_", " ")}`;
        $("userInfo").hidden = false;
        $("loginPanel").hidden = true;
        $("dashboard").hidden = false;
        $("logoutButton").hidden = false;
    } catch (error) {
        currentUser = null;
        $("loginMessage").textContent = error.message;
    }
});

// Revoke the server-side session before returning to the login screen.
$("logoutButton").addEventListener("click", async () => {
    if (!confirm("Are you sure you want to logout?")) return;

    try {
        await apiRequest("/auth/logout", { method: "POST" });
    } catch (error) {
        alert(error.message);
        return;
    }

    currentUser = null;
    tickets = [];
    approvals = [];
    selectedTicketId = null;

    $("loginForm").reset();
    $("loginMessage").textContent = "";
    $("userInfo").textContent = "";
    $("userInfo").hidden = true;

    $("totalTickets").textContent = "0";
    $("highUrgency").textContent = "0";
    $("pendingApprovals").textContent = "0";

    $("ticketList").replaceChildren();
    $("approvalList").replaceChildren();
    $("ticketDetails").replaceChildren();

    $("dashboard").hidden = true;
    $("loginPanel").hidden = false;
    $("logoutButton").hidden = true;
    $("username").focus();
});

async function loadDashboard() {
    // Load ticket and approval information from existing FastAPI endpoints.
    const [ticketData, approvalData] = await Promise.all([
        apiRequest("/tickets"),
        apiRequest("/approvals")
    ]);

    tickets = ticketData;
    approvals = approvalData;

    renderTickets();
    renderApprovals();
    renderStatistics();
}

function renderStatistics() {
    $("totalTickets").textContent = tickets.length;

    $("highUrgency").textContent = tickets.filter(
        (ticket) => ticket.urgency === "high"
    ).length;

    $("pendingApprovals").textContent = approvals.filter(
        (approval) => approval.approval_status === "pending"
    ).length;
}

function renderTickets() {
    const list = $("ticketList");
    list.replaceChildren();

    if (!tickets.length) {
        addText(list, "p", "No tickets are assigned to this account.", "muted");
        return;
    }

    tickets.forEach((ticket) => {
        const card = document.createElement("article");
        card.className = "ticket-card";

        if (ticket.ticket_id === selectedTicketId) {
            card.classList.add("selected");
        }

        addText(card, "h3", ticket.ticket_id);
        addText(card, "p", ticket.subject);

        addText(
            card,
            "p",
            `Queue: ${ticket.queue_name} | Status: ${ticket.ticket_status}`
        );

        const urgency = ticket.urgency || "not classified";

        const urgencyClass = ["high", "medium", "low"].includes(urgency)
            ? urgency
            : "";

        addText(card, "span", `Urgency: ${urgency}`, `badge ${urgencyClass}`);

        card.addEventListener("click", () => {
            selectedTicketId = ticket.ticket_id;
            renderTickets();
            showTicketDetails(ticket);
        });

        list.appendChild(card);
    });
}

function showTicketDetails(ticket, processedResult = null) {
    const panel = $("ticketDetails");
    panel.replaceChildren();

    addText(panel, "h3", `${ticket.ticket_id} — ${ticket.subject}`);
    addText(panel, "p", `Queue: ${ticket.queue_name}`);
    addText(panel, "p", `Status: ${ticket.ticket_status}`);

    addText(panel, "h3", "Customer Message");
    addText(panel, "p", ticket.message || "No message available.");

    const classification = processedResult?.classification || {
        intent: ticket.intent,
        urgency: ticket.urgency,
        sentiment: ticket.sentiment,
        reason: ticket.triage_reason
    };

    if (classification.intent) {
        addText(panel, "h3", "Classification");
        addText(panel, "p", `Intent: ${classification.intent}`);
        addText(panel, "p", `Urgency: ${classification.urgency}`);
        addText(panel, "p", `Sentiment: ${classification.sentiment}`);

        addText(
            panel,
            "p",
            `Reason: ${classification.reason || "Not available"}`
        );
    }

    // Show order context only after the ticket has been processed.
    const isProcessed = Boolean(
        ticket.draft_reply || processedResult?.draft_reply
    );

    const order = !isProcessed
        ? null
        : processedResult?.order || (
            ticket.verified_order_id
                ? {
                    order_id: ticket.verified_order_id,
                    order_status: ticket.verified_order_status,
                    tracking_number: ticket.verified_tracking_number
                }
                : null
        );

    if (order) {
        addText(panel, "h3", "Verified Order Context");
        addText(panel, "p", `Order: ${order.order_id}`);
        addText(panel, "p", `Status: ${order.order_status}`);

        addText(
            panel,
            "p",
            `Tracking: ${order.tracking_number || "Not available"}`
        );
    }

    const refund = processedResult?.refund;

    if (refund) {
        addText(panel, "h3", "Refund Assessment");
        addText(panel, "p", `Eligible: ${refund.eligible ? "Yes" : "No"}`);
        addText(panel, "p", `Amount: ₹${refund.amount}`);
        addText(panel, "p", `Reason: ${refund.reason}`);

        addText(
            panel,
            "p",
            `Lead approval required: ${refund.requires_lead_approval ? "Yes" : "No"}`
        );
    }

    const draft = processedResult?.draft_reply || ticket.draft_reply;

    if (draft) {
        addText(panel, "h3", "Draft Reply");
        addText(panel, "div", draft, "draft");
    }

    // Display the knowledge-base sources used to prepare the draft.
    const citations =
        processedResult?.draft_citations || ticket.draft_citations || [];

    if (citations.length) {
        addText(panel, "h3", "Sources / Citations");

        citations.forEach((citation) => {
            const sourceCard = document.createElement("div");
            sourceCard.className = "citation-card";

            addText(
                sourceCard,
                "p",
                `${citation.article_id}: ${citation.title || "Untitled article"}`
            );

            addText(
                sourceCard,
                "p",
                `Section: ${citation.section_title || "Not available"}`
            );

            if (citation.source_name) {
                addText(sourceCard, "p", `Source: ${citation.source_name}`);
            }

            panel.appendChild(sourceCard);
        });
    } else if (draft) {
        addText(panel, "p", "No knowledge-base citations available.", "muted");
    }

    // Show approval decisions associated with this selected ticket.
    const ticketApprovals = approvals.filter(
        (approval) => approval.ticket_id === ticket.ticket_id
    );

    if (ticketApprovals.length) {
        addText(panel, "h3", "Approval Status");

        ticketApprovals.forEach((approval) => {
            addText(
                panel,
                "p",
                `${approval.action_type.replace("_", " ")}: ${approval.approval_status}`
            );

            addText(panel, "p", `Requested by: ${approval.requested_by}`);

            if (approval.decided_by) {
                addText(panel, "p", `Decision by: ${approval.decided_by}`);
            }

            if (approval.decision_reason) {
                addText(panel, "p", `Decision reason: ${approval.decision_reason}`);
            }
        });
    }

    if (!processedResult && !ticket.draft_reply) {
        const processButton = addText(panel, "button", "Process Ticket");

        processButton.addEventListener("click", () => {
            processSelectedTicket(ticket);
        });
    } else {
        addText(
            panel,
            "p",
            "Processing completed. Human approval is required before action."
        );
    }
}

async function processSelectedTicket(ticket) {
    const panel = $("ticketDetails");
    panel.replaceChildren();

    addText(panel, "p", "Processing ticket. Please wait...");

    try {
        const result = await apiRequest(
            `/tickets/${encodeURIComponent(ticket.ticket_id)}/process`,
            { method: "POST" }
        );

        // Refresh tickets so the dashboard receives saved citations.
        await loadDashboard();

        selectedTicketId = ticket.ticket_id;
        renderTickets();

        const refreshedTicket =
            tickets.find((item) => item.ticket_id === ticket.ticket_id) ||
            ticket;

        showTicketDetails(refreshedTicket, result);
    } catch (error) {
        panel.replaceChildren();
        addText(panel, "p", error.message, "message");
    }
}

function renderApprovals() {
    const list = $("approvalList");
    list.replaceChildren();

    if (!approvals.length) {
        addText(list, "p", "No approval requests found.", "muted");
        return;
    }

    approvals.forEach((approval) => {
        const card = document.createElement("article");
        card.className = "approval-card";

        addText(card, "h3", `Approval #${approval.approval_id}`);
        addText(card, "p", `Ticket: ${approval.ticket_id}`);
        addText(card, "p", `Action: ${approval.action_type}`);
        addText(card, "p", `Status: ${approval.approval_status}`);

        addText(
            card,
            "p",
            `Amount: ${approval.amount ? "₹" + approval.amount : "N/A"}`
        );

        addText(card, "p", `Requested by: ${approval.requested_by}`);

        if (approval.approval_status === "pending") {
            if (approval.can_decide) {
                // Only users authorized by the backend see decision buttons.
                const actions = document.createElement("div");
                actions.className = "approval-actions";

                const approveButton = addText(actions, "button", "Approve");
                const rejectButton = addText(actions, "button", "Reject", "danger");

                approveButton.addEventListener("click", () => {
                    decideApproval(approval, "approved");
                });

                rejectButton.addEventListener("click", () => {
                    decideApproval(approval, "rejected");
                });

                card.appendChild(actions);
            } else {
                // Explain why the current user cannot decide this request.
                addText(
                    card,
                    "p",
                    approval.decision_message || "You are not authorized to decide this request.",
                    "muted"
                );
            }
        }

        list.appendChild(card);
    });
}

async function decideApproval(approval, decision) {
    const reason = prompt(`Enter the reason for ${decision}:`);

    if (!reason || reason.trim().length < 5) {
        alert("Please enter a reason of at least 5 characters.");
        return;
    }

    try {
        await apiRequest(`/approvals/${approval.approval_id}/decide`, {
            method: "POST",
            body: JSON.stringify({
                decision,
                reason: reason.trim()
            })
        });

        alert(`Approval ${decision} successfully recorded.`);
        await loadDashboard();
    } catch (error) {
        alert(error.message);
    }
}

$("refreshButton").addEventListener("click", async () => {
    try {
        await loadDashboard();
    } catch (error) {
        alert(error.message);
    }
});
