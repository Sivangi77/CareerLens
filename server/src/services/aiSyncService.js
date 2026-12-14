const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

export const callAiService = async (path, payload, retries = 2) => {
  const aiServiceUrl = process.env.AI_SERVICE_URL || "http://localhost:8000";
  const internalSecret = process.env.INTERNAL_SERVICE_SECRET || "";

  for (let attempt = 0; attempt <= retries; attempt++) {
    try {
      const res = await fetch(`${aiServiceUrl}${path}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "x-internal-secret": internalSecret,
        },
        body: JSON.stringify(payload),
      });

      if (!res.ok) {
        const text = await res.text();
        if ((res.status === 502 || res.status === 503) && attempt < retries) {
          await sleep(2000 * 2 ** attempt);
          continue;
        }
        throw new Error(`AI service ${path} failed (${res.status}): ${text}`);
      }

      return await res.json();
    } catch (err) {
      if (attempt < retries) {
        await sleep(2000 * 2 ** attempt);
        continue;
      }
      throw err;
    }
  }
};

const postToAiService = async (path, payload) => {
  try {
    await callAiService(path, payload, 2);
  } catch (err) {
    console.warn(`[AI Sync] Failed calling ${path}:`, err.message);
  }
};

export const syncResumeToQdrant = (userId, resumeDoc) => {
  if (!resumeDoc?.parsedProfile) return;
  postToAiService("/ai/ingest/resume", {
    user_id: String(userId),
    file_name: resumeDoc.fileName || "Resume",
    parsed_profile: resumeDoc.parsedProfile,
  });
};

export const syncApplicationJdToQdrant = (userId, appDoc) => {
  if (!appDoc?._id || !appDoc?.jobDescription) return;
  postToAiService("/ai/ingest/jd", {
    user_id: String(userId),
    application_id: String(appDoc._id),
    company: appDoc.company || "",
    role: appDoc.role || "",
    job_description: appDoc.jobDescription || "",
    notes: appDoc.notes || "",
  });
};