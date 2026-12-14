import Application from "../../models/Application.js";
import Resume from "../../models/Resume.js";
import JobAnalysis from "../../models/JobAnalysis.js";
import MatchAnalysis from "../../models/MatchAnalysis.js";
import SkillGapAnalysis from "../../models/SkillGapAnalysis.js";
import InterviewQuestion from "../../models/InterviewQuestion.js";
import { callAiService } from "../aiSyncService.js";

const generateInterviewQuestions = async (applicationId, userId) => {
  const application = await Application.findOne({ _id: applicationId, userId });
  if (!application) throw new Error("Application not found.");

  const resume = await Resume.findOne({ userId });
  if (!resume) throw new Error("Resume not found.");

  const jobAnalysis = await JobAnalysis.findOne({ applicationId });
  if (!jobAnalysis) throw new Error("Job analysis not found. Analyze the job description first.");

  const matchAnalysis = await MatchAnalysis.findOne({ applicationId });
  if (!matchAnalysis) throw new Error("Match analysis not found. Analyze the application match first.");

  const skillGapAnalysis = await SkillGapAnalysis.findOne({ applicationId });
  if (!skillGapAnalysis) throw new Error("Skill-gap analysis not found. Generate skill-gap recommendations first.");

  const { result: questions } = await callAiService("/ai/parse/interview-questions", {
    data: {
      resumeProfile: resume.parsedProfile || {},
      requiredSkills: jobAnalysis.requiredSkills || [],
      preferredSkills: jobAnalysis.preferredSkills || [],
      responsibilities: jobAnalysis.responsibilities || [],
      roleCategory: jobAnalysis.roleCategory || "",
      matchedSkills: matchAnalysis.matchedSkills || [],
      partialSkills: matchAnalysis.partialSkills || [],
      missingSkills: matchAnalysis.missingSkills || [],
      skillGapRecommendations: skillGapAnalysis.recommendations || [],
    },
  });

  return await InterviewQuestion.findOneAndUpdate({ applicationId }, questions, {
    returnDocument: "after",
    upsert: true,
    runValidators: true,
  });
};

const getInterviewQuestions = async (applicationId, userId) => {
  const application = await Application.findOne({ _id: applicationId, userId });
  if (!application) throw new Error("Application not found.");
  return await InterviewQuestion.findOne({ applicationId });
};

export { generateInterviewQuestions, getInterviewQuestions };