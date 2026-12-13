const postToAiService = async (path, payload) => {
    const aiServiceUrl = process.env.AI_SERVICE_URL || "http://localhost:8000";
    const internalSecret = process.env.INTERNAL_SERVICE_SECRET || "";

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
            console.warn(`[AI Sync] ${path} returned ${res.status}: ${text}`);
        }
    } catch (err) {
        console.warn(`[AI Sync] Failed calling ${path}:`, err.message);
    }
};

export const syncResumeToQdrant = (userId, resumeDoc) => {
    if (!resumeDoc?.parsedProfile) return;
    // Fire-and-forget async sync so HTTP response stays fast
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