import Resume from "../../models/Resume.js";
import cloudinary from "../../config/cloudinary.js";

const parseResumeViaLangChain = async (fileBuffer, fileName) => {
  const aiServiceUrl = process.env.AI_SERVICE_URL || "http://localhost:8000";
  const internalSecret = process.env.INTERNAL_SERVICE_SECRET || "";

  const formData = new FormData();
  const blob = new Blob([fileBuffer], { type: "application/pdf" });
  formData.append("file", blob, fileName || "resume.pdf");

  const res = await fetch(`${aiServiceUrl}/ai/parse/resume`, {
    method: "POST",
    headers: { "x-internal-secret": internalSecret },
    body: formData,
  });

  if (!res.ok) {
    const errText = await res.text();
    throw new Error(`LangChain resume parser failed: ${errText}`);
  }

  const data = await res.json();
  return data.parsed_profile;
};

export const createResume = async (userId, file) => {
  const result = await new Promise((resolve, reject) => {
    const uploadStream = cloudinary.uploader.upload_stream(
      {
        folder: "careerlens/resumes",
        resource_type: "raw",
      },
      (error, result) => {
        if (error) reject(error);
        else resolve(result);
      }
    );
    uploadStream.end(file.buffer);
  });

  const parsedProfile = await parseResumeViaLangChain(
    file.buffer,
    file.originalname
  );

  const resume = await Resume.findOneAndUpdate(
    { userId },
    {
      userId,
      fileName: file.originalname,
      fileUrl: result.secure_url,
      parsedProfile,
    },
    {
      returnDocument: "after",
      upsert: true,
      runValidators: true,
    }
  );

  return resume;
};

export const getResume = async (userId) => {
  return await Resume.findOne({ userId }).sort({ createdAt: -1 });
};