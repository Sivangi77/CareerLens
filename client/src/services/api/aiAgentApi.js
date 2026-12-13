import axios from "axios";

const AI_BASE_URL =
  import.meta.env.VITE_AI_SERVICE_URL || "http://localhost:8000";

const aiClient = axios.create({
  baseURL: AI_BASE_URL,
});

aiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const getCopilotHistory = async (sessionId = "default") => {
  const res = await aiClient.get(`/ai/chat/history/${sessionId}`);
  return res.data;
};

/**
 * Streams SSE events from POST /ai/chat/stream using native fetch + ReadableStream
 * (needed because EventSource only supports GET requests).
 */
export const streamCopilotMessage = async (
  { message, sessionId = "default", applicationId = null },
  { onStatus, onCitations, onToken, onFollowUps, onDone, onError }
) => {
  const token = localStorage.getItem("token");
  const response = await fetch(`${AI_BASE_URL}/ai/chat/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: JSON.stringify({
      message,
      session_id: sessionId,
      application_id: applicationId,
    }),
  });

  if (!response.ok || !response.body) {
    throw new Error(`Copilot request failed (${response.status})`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");
  let buffer = "";
  let currentEvent = "message";

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;

    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop() || "";

    for (const rawLine of lines) {
      const line = rawLine.trim();
      if (!line) continue;

      if (line.startsWith("event:")) {
        currentEvent = line.slice(6).trim();
      } else if (line.startsWith("data:")) {
        const payload = JSON.parse(line.slice(5).trim());
        if (currentEvent === "status") onStatus?.(payload.step);
        else if (currentEvent === "citations") onCitations?.(payload.citations || []);
        else if (currentEvent === "token") onToken?.(payload.text || "");
        else if (currentEvent === "follow_ups") onFollowUps?.(payload.follow_ups || []);
        else if (currentEvent === "done") onDone?.(payload);
        else if (currentEvent === "error") onError?.(payload.detail);
      }
    }
  }
};

// HITL Resume & Cover Letter Tailor
export const startResumeTailor = async (applicationId) => {
  const res = await aiClient.post("/ai/tailor/start", {
    application_id: applicationId,
  });
  return res.data;
};

export const submitResumeTailorDecision = async ({
  threadId,
  approved,
  tailoredBullets = null,
  coverLetterParagraph = null,
}) => {
  const res = await aiClient.post("/ai/tailor/resume", {
    thread_id: threadId,
    approved,
    tailored_bullets: tailoredBullets,
    cover_letter_paragraph: coverLetterParagraph,
  });
  return res.data;
};

// Adaptive Mock Interviewer
export const startAdaptiveInterview = async (applicationId) => {
  const res = await aiClient.post("/ai/interview/start", {
    application_id: applicationId,
  });
  return res.data;
};

export const submitInterviewAnswer = async ({ threadId, answer }) => {
  const res = await aiClient.post("/ai/interview/answer", {
    thread_id: threadId,
    answer,
  });
  return res.data;
};

export const openGoogleCalendarEvent = (application) => {
  const company = application.company || "Company";
  const role = application.role || "Role";
  const title = encodeURIComponent(
    `CareerLens: ${company} (${role}) — Deadline`
  );
  const details = encodeURIComponent(
    `Status: ${application.status || "Applied"}\nJob URL: ${
      application.jobUrl || "N/A"
    }\nReminder from CareerLens AI.`
  );

  // Schedule a 1-hour block at 09:00 UTC on the deadline date (or tomorrow if no deadline is set)
  const baseDate = application.deadline
    ? new Date(application.deadline)
    : new Date(Date.now() + 24 * 60 * 60 * 1000);
  baseDate.setUTCHours(9, 0, 0, 0);
  const endDate = new Date(baseDate.getTime() + 60 * 60 * 1000);

  const fmt = (d) => d.toISOString().replace(/[-:]/g, "").split(".")[0] + "Z";
  const dates = `${fmt(baseDate)}/${fmt(endDate)}`;

  window.open(
    `https://calendar.google.com/calendar/render?action=TEMPLATE&text=${title}&dates=${dates}&details=${details}`,
    "_blank",
    "noopener,noreferrer"
  );
};