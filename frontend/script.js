const languageSelect = document.getElementById("language-select");
const sampleBtn = document.getElementById("sample-btn");
const codeInput = document.getElementById("code-input");
const lineCounter = document.getElementById("line-counter");
const reviewBtn = document.getElementById("review-btn");
const reviewBtnText = document.getElementById("review-btn-text");
const spinner = document.getElementById("spinner");
const errorBanner = document.getElementById("error-banner");
const resultsSection = document.getElementById("results-section");
const summaryText = document.getElementById("summary-text");
const severityCounts = document.getElementById("severity-counts");
const issuesList = document.getElementById("issues-list");

const MAX_LINES = 500;

// Update live line count and turn counter red above 500 lines
function updateLineCount() {
  const text = codeInput.value;
  const count = text.length === 0 ? 0 : text.split("\n").length;
  lineCounter.textContent = count + " / " + MAX_LINES + " lines";
  lineCounter.classList.toggle("over-limit", count > MAX_LINES);
  return count;
}

// Fill textarea with a short buggy Python sample
sampleBtn.addEventListener("click", () => {
  languageSelect.value = "python";
  codeInput.value = [
    "def calculate_average(numbers):",
    "    total = 0",
    "    for n in numbers:",
    "        total += n",
    "    return total / len(numbers)  # Crashes on empty list",
    "",
    "def check_password(user_input):",
    "    if user_input == 'admin123':  # Hardcoded secret",
    "        return True",
    "    return False"
  ].join("\n");
  updateLineCount();
  hideError();
});

codeInput.addEventListener("input", updateLineCount);

function showError(message) {
  errorBanner.textContent = message;
  errorBanner.classList.remove("hidden");
}

function hideError() {
  errorBanner.textContent = "";
  errorBanner.classList.add("hidden");
}

function setLoading(isLoading) {
  reviewBtn.disabled = isLoading;
  spinner.classList.toggle("hidden", !isLoading);
  reviewBtnText.textContent = isLoading ? "Reviewing..." : "Review Code";
}

// Render review summary and issue cards safely using textContent
function renderResults(data) {
  resultsSection.classList.remove("hidden");
  summaryText.textContent = data.summary || "Review complete.";

  const issues = Array.isArray(data.issues) ? data.issues : [];
  const counts = { high: 0, medium: 0, low: 0 };

  issues.forEach((issue) => {
    const sev = (issue.severity || "low").toLowerCase();
    if (counts[sev] !== undefined) counts[sev] += 1;
  });

  severityCounts.replaceChildren();
  ["high", "medium", "low"].forEach((level) => {
    const pill = document.createElement("span");
    pill.className = "count-pill";
    pill.textContent = level.toUpperCase() + ": " + counts[level];
    severityCounts.appendChild(pill);
  });

  issuesList.replaceChildren();
  if (issues.length === 0) {
    const emptyMsg = document.createElement("div");
    emptyMsg.className = "issue-card low";
    emptyMsg.textContent = "No issues found! Your code looks clean.";
    issuesList.appendChild(emptyMsg);
    return;
  }

  issues.forEach((issue) => {
    const sev = (issue.severity || "low").toLowerCase();
    const card = document.createElement("article");
    card.className = "issue-card " + sev;

    const header = document.createElement("div");
    header.className = "issue-header";

    const lineTag = document.createElement("span");
    lineTag.textContent = "Line " + (issue.line ?? "?");

    const sevBadge = document.createElement("span");
    sevBadge.className = "badge";
    sevBadge.textContent = sev;

    const catBadge = document.createElement("span");
    catBadge.className = "badge";
    catBadge.textContent = issue.category || "general";

    header.append(lineTag, sevBadge, catBadge);

    const problem = document.createElement("p");
    problem.className = "issue-problem";
    problem.textContent = "Problem: " + (issue.problem || "");

    const fix = document.createElement("p");
    fix.className = "issue-fix";
    fix.textContent = "Suggested fix: " + (issue.fix || "");

    card.append(header, problem, fix);
    issuesList.appendChild(card);
  });
}

// Validate input and send POST request to /review
reviewBtn.addEventListener("click", async () => {
  hideError();
  resultsSection.classList.add("hidden");

  const code = codeInput.value;
  const lineCount = updateLineCount();

  if (!code.trim()) {
    showError("Please paste some code before clicking Review Code.");
    return;
  }

  if (lineCount > MAX_LINES) {
    showError("Code is " + lineCount + " lines long. Please reduce it to " + MAX_LINES + " lines or fewer.");
    return;
  }

  setLoading(true);

  try {
    const response = await fetch("/review", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        code: code,
        language: languageSelect.value
      })
    });

    const data = await response.json().catch(() => ({}));

    if (!response.ok) {
      const detail = data.detail || ("Server error (" + response.status + ")");
      showError(typeof detail === "string" ? detail : JSON.stringify(detail));
      return;
    }

    renderResults(data);
  } catch (err) {
    showError("Network error: Unable to reach the server. Check that uvicorn is running.");
  } finally {
    setLoading(false);
  }
});
