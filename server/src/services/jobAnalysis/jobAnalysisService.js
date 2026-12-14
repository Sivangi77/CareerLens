import Application from "../../models/Application.js";
import JobAnalysis from "../../models/JobAnalysis.js";
import { callAiService } from "../aiSyncService.js";

const analyzeJobDescription = async (applicationId, userId) => {
  const application = await Application.findOne({ _id: applicationId, userId });
  if (!application) throw new Error("Application not found.");
  if (!application.jobDescription?.trim()) {
    throw new Error("Job description is required for analysis.");
  }

  const { analysis } = await callAiService("/ai/parse/jd", {
    job_description: application.jobDescription,
  });

  return await JobAnalysis.findOneAndUpdate({ applicationId }, analysis, {
    returnDocument: "after",
    upsert: true,
    runValidators: true,
  });
};

const getJobAnalysis = async (applicationId, userId) => {
  const application = await Application.findOne({ _id: applicationId, userId });
  if (!application) throw new Error("Application not found.");
  return await JobAnalysis.findOne({ applicationId });
};

export { analyzeJobDescription, getJobAnalysis };