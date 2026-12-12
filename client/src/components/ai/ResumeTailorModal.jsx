import { useEffect, useState } from "react";
import {
  startResumeTailor,
  submitResumeTailorDecision,
} from "../../services/api/aiAgentApi";

function ResumeTailorModal({ applicationId, company, role, onClose, onSaved }) {
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [threadId, setThreadId] = useState("");
  const [gaps, setGaps] = useState([]);
  const [bullets, setBullets] = useState([]);
  const [coverLetter, setCoverLetter] = useState("");

  useEffect(() => {
    const runTailor = async () => {
      try {
        setLoading(true);
        const data = await startResumeTailor(applicationId);
        setThreadId(data.thread_id);
        setGaps(data.proposal?.identified_gaps || []);
        setBullets(data.proposal?.tailored_bullets || []);
        setCoverLetter(data.proposal?.cover_letter_paragraph || "");
      } catch (err) {
        setError(
          err.response?.data?.detail ||
            "Failed to generate resume tailoring proposal."
        );
      } finally {
        setLoading(false);
      }
    };
    runTailor();
  }, [applicationId]);

  const handleBulletEdit = (idx, value) => {
    setBullets((prev) =>
      prev.map((b, i) => (i === idx ? { ...b, tailored_bullet: value } : b))
    );
  };

  const handleDecision = async (approved) => {
    try {
      setSubmitting(true);
      const res = await submitResumeTailorDecision({
        threadId,
        approved,
        tailoredBullets: approved ? bullets : null,
        coverLetterParagraph: approved ? coverLetter : null,
      });
      if (approved && res.saved_record) {
        onSaved?.(res.saved_record);
      }
      onClose();
    } catch (err) {
      setError(err.response?.data?.detail || "Failed to submit decision.");
      setSubmitting(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-[#17243A]/40 p-4 backdrop-blur-[1px]">
      <div className="flex max-h-[90vh] w-full max-w-3xl flex-col overflow-hidden rounded-[28px] border border-[#DCDDD7] bg-[#F5F3EE] shadow-2xl">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-[#DCDDD7] bg-white px-7 py-5">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.12em] text-[#8BAE42]">
              Human-in-the-Loop Resume Agent
            </p>
            <h2 className="mt-1 text-xl font-bold text-[#17243A]">
              Tailor Resume for {company} — {role}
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
        <div className="flex-1 space-y-6 overflow-y-auto p-7">
          {loading ? (
            <div className="rounded-2xl bg-white p-8 text-center text-sm text-[#667085]">
              Analyzing JD skill gaps and drafting grounded bullet rewrites...
            </div>
          ) : error ? (
            <div className="rounded-2xl bg-red-50 p-4 text-sm text-red-600">
              {error}
            </div>
          ) : (
            <>
              {gaps.length > 0 && (
                <div className="rounded-2xl bg-white p-5">
                  <p className="text-xs font-semibold uppercase tracking-[0.12em] text-[#9A9F97]">
                    Target JD Competencies Highlighted
                  </p>
                  <div className="mt-3 flex flex-wrap gap-2">
                    {gaps.map((g, i) => (
                      <span
                        key={i}
                        className="rounded-full bg-[#8BAE42]/15 px-3 py-1 text-xs font-semibold text-[#4D6619]"
                      >
                        {g}
                      </span>
                    ))}
                  </div>
                </div>
              )}

              <div className="space-y-4">
                <p className="text-xs font-semibold uppercase tracking-[0.12em] text-[#9A9F97]">
                  Side-by-Side Bullet Diff (Editable Before Approval)
                </p>
                {bullets.map((item, idx) => (
                  <div
                    key={idx}
                    className="rounded-2xl border border-[#DCDDD7] bg-white p-5 space-y-3"
                  >
                    <p className="text-xs font-bold text-[#17243A]">
                      {item.section}
                    </p>
                    <div className="rounded-xl bg-red-50/60 p-3 text-xs leading-5 text-[#667085]">
                      <span className="font-semibold text-red-700">Original: </span>
                      {item.original_bullet}
                    </div>
                    <div>
                      <label className="text-xs font-semibold text-[#4D6619]">
                        Tailored (Grounded in your resume):
                      </label>
                      <textarea
                        rows={2}
                        value={item.tailored_bullet}
                        onChange={(e) => handleBulletEdit(idx, e.target.value)}
                        className="mt-1.5 w-full rounded-xl border border-[#8BAE42]/50 bg-[#F5F3EE]/50 p-3 text-xs leading-5 text-[#17243A] outline-none focus:border-[#8BAE42]"
                      />
                    </div>
                    <p className="text-[11px] text-[#9A9F97]">
                      Why: {item.rationale}
                    </p>
                  </div>
                ))}
              </div>

              <div className="rounded-2xl border border-[#DCDDD7] bg-white p-5">
                <label className="text-xs font-semibold uppercase tracking-[0.12em] text-[#9A9F97]">
                  Targeted Cover Letter Paragraph
                </label>
                <textarea
                  rows={4}
                  value={coverLetter}
                  onChange={(e) => setCoverLetter(e.target.value)}
                  className="mt-2 w-full rounded-xl border border-[#DCDDD7] p-3 text-sm leading-6 text-[#17243A] outline-none focus:border-[#8BAE42]"
                />
              </div>
            </>
          )}
        </div>

        {/* Footer Actions */}
        {!loading && !error && (
          <div className="flex items-center justify-end gap-3 border-t border-[#DCDDD7] bg-white px-7 py-4">
            <button
              onClick={() => handleDecision(false)}
              disabled={submitting}
              className="rounded-full border border-[#DCDDD7] px-5 py-2.5 text-sm font-semibold text-[#667085] hover:text-[#17243A] disabled:opacity-50"
            >
              Reject Proposal
            </button>
            <button
              onClick={() => handleDecision(true)}
              disabled={submitting}
              className="rounded-full bg-[#17243A] px-6 py-2.5 text-sm font-semibold text-white hover:opacity-90 disabled:opacity-50"
            >
              {submitting ? "Saving..." : "Approve & Save to Application"}
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

export default ResumeTailorModal;