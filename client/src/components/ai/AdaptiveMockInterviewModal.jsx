import { useEffect, useState } from "react";
import {
  startAdaptiveInterview,
  submitInterviewAnswer,
} from "../../services/api/aiAgentApi";

function AdaptiveMockInterviewModal({ applicationId, company, role, onClose }) {
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [threadId, setThreadId] = useState("");
  const [prompt, setPrompt] = useState(null);
  const [answer, setAnswer] = useState("");
  const [completedData, setCompletedData] = useState(null);

  useEffect(() => {
    const initInterview = async () => {
      try {
        setLoading(true);
        const data = await startAdaptiveInterview(applicationId);
        setThreadId(data.thread_id);
        setPrompt(data.prompt);
      } catch (err) {
        setError(
          err.response?.data?.detail || "Failed to start adaptive interview."
        );
      } finally {
        setLoading(false);
      }
    };
    initInterview();
  }, [applicationId]);

  const handleSubmitAnswer = async (e) => {
    e.preventDefault();
    if (!answer.trim() || submitting) return;

    try {
      setSubmitting(true);
      setError("");
      const res = await submitInterviewAnswer({
        threadId,
        answer: answer.trim(),
      });
      setAnswer("");

      if (res.status === "completed") {
        setCompletedData(res);
        setPrompt(null);
      } else {
        setPrompt(res.prompt);
      }
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to evaluate answer.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#17243A]/40 p-4 backdrop-blur-[1px]">
      <div className="flex max-h-[90vh] w-full max-w-2xl flex-col overflow-hidden rounded-[28px] border border-[#DCDDD7] bg-[#F5F3EE] shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-[#DCDDD7] bg-white px-7 py-5">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.12em] text-[#8BAE42]">
              Adaptive Mock Interview Agent
            </p>
            <h2 className="mt-1 text-xl font-bold text-[#17243A]">
              {company} — {role}
            </h2>
          </div>
          <button
            onClick={onClose}
            className="rounded-full border border-[#DCDDD7] px-4 py-1.5 text-xs font-semibold text-[#667085] hover:text-[#17243A]"
          >
            Close
          </button>
        </div>

        {/* Body */}
        <div className="flex-1 space-y-5 overflow-y-auto p-7">
          {loading ? (
            <div className="rounded-2xl bg-white p-8 text-center text-sm text-[#667085]">
              Generating tailored interview question from your skill gaps...
            </div>
          ) : error ? (
            <div className="rounded-2xl bg-red-50 p-4 text-sm text-red-600">
              {error}
            </div>
          ) : completedData ? (
            /* Final Scorecard View */
            <div className="space-y-5">
              <div className="rounded-2xl bg-[#17243A] p-6 text-white">
                <p className="text-xs font-semibold uppercase tracking-[0.12em] text-[#8BAE42]">
                  Interview Readiness Score
                </p>
                <p className="mt-2 text-4xl font-bold">
                  {completedData.scorecard?.readiness_score ?? 0} / 100
                </p>
                <p className="mt-3 text-sm leading-6 text-white/85">
                  {completedData.scorecard?.verdict_summary}
                </p>
              </div>

              {completedData.study_plan_steps_added > 0 && (
                <div className="rounded-2xl border border-[#8BAE42] bg-[#8BAE42]/15 p-4 text-sm font-medium text-[#17243A]">
                  Added {completedData.study_plan_steps_added} weak topic(s)
                  directly into your Study Plan for this role.
                </div>
              )}

              <div className="grid gap-4 sm:grid-cols-2">
                <div className="rounded-2xl bg-white p-5">
                  <p className="text-xs font-semibold uppercase tracking-[0.12em] text-[#4D6619]">
                    Strengths
                  </p>
                  <ul className="mt-2 list-disc space-y-1 pl-4 text-xs leading-5 text-[#17243A]">
                    {(completedData.scorecard?.strengths || []).map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                </div>

                <div className="rounded-2xl bg-white p-5">
                  <p className="text-xs font-semibold uppercase tracking-[0.12em] text-red-700">
                    Areas to Improve
                  </p>
                  <ul className="mt-2 list-disc space-y-1 pl-4 text-xs leading-5 text-[#17243A]">
                    {(completedData.scorecard?.weak_areas || []).map((w, i) => (
                      <li key={i}>{w}</li>
                    ))}
                  </ul>
                </div>
              </div>
            </div>
          ) : (
            prompt && (
              /* Active Question Loop */
              <form onSubmit={handleSubmitAnswer} className="space-y-5">
                {prompt.previous_feedback && (
                  <div className="rounded-2xl border border-[#DCDDD7] bg-white p-4 text-xs leading-5 text-[#667085]">
                    <span className="font-semibold text-[#17243A]">
                      Evaluator Feedback:{" "}
                    </span>
                    {prompt.previous_feedback}
                  </div>
                )}

                {prompt.hint && (
                  <div className="rounded-2xl border border-[#8BAE42] bg-[#8BAE42]/15 p-4 text-xs leading-5 text-[#17243A]">
                    <span className="font-bold">Socratic Hint: </span>
                    {prompt.hint}
                  </div>
                )}

                <div className="rounded-2xl border border-[#DCDDD7] bg-white p-6">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="text-xs font-semibold uppercase tracking-[0.12em] text-[#9A9F97]">
                      Question {prompt.question_number} of{" "}
                      {prompt.total_questions} • {prompt.topic}
                    </span>
                    <span className="rounded-full bg-[#17243A] px-3 py-0.5 text-[11px] font-semibold uppercase text-white">
                      {prompt.difficulty}
                    </span>
                  </div>

                  <p className="mt-4 text-base font-semibold leading-7 text-[#17243A]">
                    {prompt.question}
                  </p>
                </div>

                <div>
                  <label className="text-xs font-semibold uppercase tracking-[0.12em] text-[#9A9F97]">
                    Your Answer
                  </label>
                  <textarea
                    rows={5}
                    value={answer}
                    onChange={(e) => setAnswer(e.target.value)}
                    placeholder="Explain your architecture, trade-offs, and reasoning..."
                    disabled={submitting}
                    className="mt-2 w-full rounded-2xl border border-[#DCDDD7] bg-white p-4 text-sm leading-6 outline-none focus:border-[#8BAE42]"
                  />
                </div>

                <div className="flex justify-end">
                  <button
                    type="submit"
                    disabled={submitting || !answer.trim()}
                    className="rounded-full bg-[#17243A] px-6 py-3 text-sm font-semibold text-white hover:opacity-90 disabled:opacity-50"
                  >
                    {submitting ? "Evaluating Answer..." : "Submit Answer →"}
                  </button>
                </div>
              </form>
            )
          )}
        </div>
      </div>
    </div>
  );
}

export default AdaptiveMockInterviewModal;