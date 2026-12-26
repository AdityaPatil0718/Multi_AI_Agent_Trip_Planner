let currentThreadId = null;
let latestAnswerMarkdown = "";
let waitingForApproval = false;

const AGENT_LABELS = {
    flight_agent: "✈️ Flight Agent",
    hotel_agent: "🏨 Hotel Agent",
    weather_agent: "🌦️ Weather Agent",
    budget_agent: "💰 Budget Agent",
    itinerary_agent: "🗓️ Itinerary Agent"
};

function setPrompt(text) {
    document.getElementById("userInput").value = text;
}

function setLoading(isLoading) {
    const sendBtn = document.getElementById("sendBtn");
    const btnText = document.getElementById("btnText");
    const btnLoader = document.getElementById("btnLoader");

    sendBtn.disabled = isLoading;

    if (isLoading) {
        btnText.classList.add("hidden");
        btnLoader.classList.remove("hidden");
    } else {
        btnText.classList.remove("hidden");
        btnLoader.classList.add("hidden");
    }
}

function showError(message) {
    const errorBox = document.getElementById("errorBox");

    errorBox.textContent = message;
    errorBox.classList.remove("hidden");
}

function hideError() {
    const errorBox = document.getElementById("errorBox");

    errorBox.classList.add("hidden");
    errorBox.textContent = "";
}

function showWorkflow(data) {
    const chips = document.getElementById("agentChips");
    const badge = document.getElementById("guardrailBadge");
    const blocked = data.guardrail_allowed === false;

    document.getElementById("supervisorReasoning").textContent =
        data.supervisor_reasoning || "Supervisor routing completed.";

    chips.replaceChildren(...(data.selected_agents || []).map((agent) => {
        const chip = document.createElement("span");
        chip.className = "agent-chip";
        chip.textContent = AGENT_LABELS[agent] || agent;
        return chip;
    }));

    badge.textContent = blocked ? "Guardrail blocked" : "Guardrail passed";
    badge.classList.toggle("blocked", blocked);
    document.getElementById("workflowSection").classList.remove("hidden");
}

function showResult(answer, threadId, isDraft = false) {
    latestAnswerMarkdown = answer;

    const resultSection = document.getElementById("resultSection");
    const resultBox = document.getElementById("resultBox");

    // The plan can contain text from web searches, so sanitize the HTML.
    if (typeof marked !== "undefined" && typeof DOMPurify !== "undefined") {
        resultBox.innerHTML = DOMPurify.sanitize(marked.parse(answer));
    } else {
        resultBox.innerText = answer;
    }

    document.getElementById("resultTitle").textContent =
        isDraft ? "Draft Travel Plan" : "Your AI Travel Plan";
    document.getElementById("threadInfo").textContent = `Thread ID: ${threadId}`;

    resultSection.classList.remove("hidden");
    resultSection.scrollIntoView({ behavior: "smooth", block: "start" });
}

function showApproval(data) {
    waitingForApproval = true;

    const left = data.revisions_left;
    document.getElementById("approvalRequest").textContent = data.approval_request;
    document.getElementById("approvalFeedback").value = "";
    document.getElementById("revisionsLeft").textContent =
        `${left} revision${left === 1 ? "" : "s"} left`;
    document.getElementById("approvalSection").classList.remove("hidden");
}

function hideApproval() {
    waitingForApproval = false;
    document.getElementById("approvalSection").classList.add("hidden");
}

function handleResponse(data) {
    currentThreadId = data.thread_id;
    showWorkflow(data);

    if (data.guardrail_allowed === false) {
        hideApproval();
        document.getElementById("resultSection").classList.add("hidden");
        showError(data.answer);
        return;
    }

    if (data.requires_approval) {
        showApproval(data);
        showResult(data.answer, data.thread_id, true);
    } else {
        hideApproval();
        showResult(data.answer, data.thread_id);
    }
}

async function postJSON(url, body) {
    const response = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body)
    });

    const data = await response.json();

    if (!response.ok || !data.success) {
        throw new Error(data.error || "Something went wrong.");
    }

    return data;
}

async function sendMessage() {
    hideError();

    if (waitingForApproval) {
        showError("Please approve or revise the current draft first.");
        return;
    }

    const message = document.getElementById("userInput").value.trim();

    if (!message) {
        showError("Please enter your travel request first.");
        return;
    }

    if (document.getElementById("sendBtn").disabled) {
        return;
    }

    setLoading(true);
    document.getElementById("workflowSection").classList.add("hidden");
    document.getElementById("resultSection").classList.add("hidden");

    try {
        handleResponse(await postJSON("/api/travel", { message }));
    } catch (error) {
        showError(error.message);
    } finally {
        setLoading(false);
    }
}

async function submitApproval(approved) {
    hideError();

    const feedbackInput = document.getElementById("approvalFeedback");
    const feedback = feedbackInput.value.trim();
    const buttons = [
        document.getElementById("approveBtn"),
        document.getElementById("reviseBtn")
    ];

    if (!waitingForApproval || buttons[0].disabled) {
        return;
    }

    if (!approved && !feedback) {
        showError("Please enter revision feedback before requesting changes.");
        feedbackInput.focus();
        return;
    }

    buttons.forEach((button) => (button.disabled = true));
    document.getElementById("sendBtn").disabled = true;

    try {
        handleResponse(await postJSON("/api/travel/approve", {
            thread_id: currentThreadId,
            approved,
            feedback
        }));
    } catch (error) {
        showError(error.message);
    } finally {
        buttons.forEach((button) => (button.disabled = false));
        document.getElementById("sendBtn").disabled = false;
    }
}

function copyResult() {
    const resultBox = document.getElementById("resultBox");
    const text = resultBox.innerText;

    if (!text) {
        return;
    }

    navigator.clipboard.writeText(text)
        .then(() => {
            const copyBtn = document.querySelector("#resultSection .copy-btn");
            const oldText = copyBtn.textContent;

            copyBtn.textContent = "Copied!";

            setTimeout(() => {
                copyBtn.textContent = oldText;
            }, 1400);
        })
        .catch(() => {
            showError("Could not copy result.");
        });
}

function downloadPDF() {
    const pdfContent = document.getElementById("pdfContent");

    if (!latestAnswerMarkdown || !pdfContent) {
        showError("No travel plan available to download.");
        return;
    }

    const downloadBtn = document.querySelector("#resultSection .download-btn");
    const oldText = downloadBtn.textContent;

    downloadBtn.textContent = "Preparing PDF...";
    downloadBtn.disabled = true;

    const options = {
        margin: 0.5,
        filename: "ai-travel-plan.pdf",
        image: {
            type: "jpeg",
            quality: 0.98
        },
        html2canvas: {
            scale: 2,
            useCORS: true,
            backgroundColor: "#ffffff"
        },
        jsPDF: {
            unit: "in",
            format: "a4",
            orientation: "portrait"
        },
        pagebreak: {
            mode: ["avoid-all", "css", "legacy"]
        }
    };

    html2pdf()
        .set(options)
        .from(pdfContent)
        .save()
        .then(() => {
            downloadBtn.textContent = oldText;
            downloadBtn.disabled = false;
        })
        .catch(() => {
            downloadBtn.textContent = oldText;
            downloadBtn.disabled = false;
            showError("Could not download PDF.");
        });
}

document.addEventListener("keydown", function(event) {
    if (event.ctrlKey && event.key === "Enter") {
        sendMessage();
    }
});