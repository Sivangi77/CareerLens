import { useEffect, useRef, useState } from "react";
import { useParams } from "react-router-dom";
import {
  getCopilotHistory,
  streamCopilotMessage,
} from "../../services/api/aiAgentApi";

const STARTER_PROMPTS = [
  "Which applications have upcoming deadlines and low match scores?",
  "Summarize my strongest projects from my resume.",
  "What skills should I prioritize studying this week?",
];

function CareerCopilotDrawer() {
  const { id: applicationId } = useParams();
  const [open, setOpen] = useState(false);
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [statusStep, setStatusStep] = useState("");
  const [activeCitations, setActiveCitations] = useState([]);
  const [followUps, setFollowUps] = useState(STARTER_PROMPTS);
  const [historyLoaded, setHistoryLoaded] = useState(false);

  const bottomRef = useRef(null);
  const sessionId = "main_copilot";

  useEffect(() => {
    if (!open || historyLoaded) return;
    const loadHistory = async () => {
      try {
        const data = await getCopilotHistory(sessionId);
        if (data?.messages?.length) {
          setMessages(data.messages);
        }
      } catch {
        // Ignore if service is warming up
      } finally {
        setHistoryLoaded(true);
      }
    };
    loadHistory();
  }, [open, historyLoaded]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, statusStep, open]);

  const handleSend = async (promptText) => {
    const text = (promptText ?? input).trim();
    if (!text || streaming) return;

    setInput("");
    setStreaming(true);
    setStatusStep("Connecting to CareerLens Agent...");
    setActiveCitations([]);
    setFollowUps([]);

    setMessages((prev) => [
      ...prev,
      { role: "user", content: text },
      { role: "assistant", content: "", citations: [] },
    ]);

    try {
      await streamCopilotMessage(
        {
          message: text,
          sessionId,
          applicationId: applicationId || null,
        },
        {
          onStatus: (step) => setStatusStep(step),
          onCitations: (cites) => {
            setActiveCitations(cites);
            setMessages((prev) => {
              const updated = [...prev];
              updated[updated.length - 1] = {
                ...updated[updated.length - 1],
                citations: cites,
              };
              return updated;
            });
          },
          onToken: (chunk) => {
            setStatusStep("");
            setMessages((prev) => {
              const updated = [...prev];
              const last = updated[updated.length - 1];
              updated[updated.length - 1] = {
                ...last,
                content: last.content + chunk,
              };
              return updated;
            });
          },
          onFollowUps: (prompts) => {
            if (prompts?.length) setFollowUps(prompts);
          },
          onDone: () => {
            setStatusStep("");
          },
        }
      );
    } catch (err) {
      setMessages((prev) => {
        const updated = [...prev];
        updated[updated.length - 1] = {
          role: "assistant",
          content:
            "Unable to reach the AI Copilot right now. Make sure the Python AI microservice is running.",
        };
        return updated;
      });
    } finally {
      setStreaming(false);
      setStatusStep("");
    }
  };

  return (
    <>
      {/* Floating Trigger Button */}
      <button
        onClick={() => setOpen(true)}
        className="fixed bottom-6 right-6 z-40 flex items-center gap-2.5 rounded-full bg-[#17243A] px-5 py-3.5 text-sm font-semibold text-white shadow-[0_14px_34px_rgba(23,36,58,0.28)] transition hover:scale-[1.02] hover:opacity-95"
      >
        <span className="h-2.5 w-2.5 rounded-full bg-[#8BAE42]" />
        Career Copilot
      </button>

      {/* Slide-Over Drawer */}
      {open && (
        <div className="fixed inset-0 z-50 flex justify-end bg-[#17243A]/30 backdrop-blur-[1px]">
          <div className="flex h-full w-full max-w-md flex-col border-l border-[#DCDDD7] bg-[#F5F3EE] shadow-2xl">
            {/* Drawer Header */}
            <div className="flex items-center justify-between border-b border-[#DCDDD7] bg-white px-6 py-4">
              <div>
                <div className="flex items-center gap-2">
                  <span className="h-2 w-2 rounded-full bg-[#8BAE42]" />
                  <h2 className="text-base font-bold text-[#17243A]">
                    CareerLens Copilot
                  </h2>
                </div>
                <p className="mt-0.5 text-xs text-[#667085]">
                  Grounded in your resume, JDs & live pipeline
                </p>
              </div>
              <button
                onClick={() => setOpen(false)}
                className="rounded-full border border-[#DCDDD7] px-3 py-1 text-xs font-semibold text-[#667085] hover:text-[#17243A]"
              >
                Close
              </button>
            </div>

            {/* Messages Feed */}
            <div className="flex-1 space-y-4 overflow-y-auto p-5">
              {messages.length === 0 && (
                <div className="rounded-2xl border border-[#DCDDD7] bg-white p-4 text-sm leading-6 text-[#667085]">
                  Ask me about upcoming deadlines, skill gaps, interview prep,
                  or specific projects on your resume.
                </div>
              )}

              {messages.map((msg, idx) => (
                <div
                  key={idx}
                  className={`flex flex-col ${
                    msg.role === "user" ? "items-end" : "items-start"
                  }`}
                >
                  <div
                    className={`max-w-[88%] rounded-2xl px-4 py-3 text-sm leading-6 whitespace-pre-wrap ${
                      msg.role === "user"
                        ? "bg-[#17243A] text-white"
                        : "border border-[#DCDDD7] bg-white text-[#17243A]"
                    }`}
                  >
                    {msg.content || (streaming && idx === messages.length - 1 ? "..." : "")}
                  </div>

                  {msg.citations?.length > 0 && (
                    <div className="mt-1.5 flex flex-wrap gap-1.5">
                      {msg.citations.map((cite, cIdx) => (
                        <span
                          key={cIdx}
                          className="rounded-full bg-[#8BAE42]/15 px-2.5 py-0.5 text-[11px] font-semibold text-[#4D6619]"
                        >
                          {cite}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              ))}

              {statusStep && (
                <div className="inline-flex items-center gap-2 rounded-full border border-[#DCDDD7] bg-white px-3.5 py-1.5 text-xs font-medium text-[#667085]">
                  <span className="h-2 w-2 animate-pulse rounded-full bg-[#8BAE42]" />
                  {statusStep}
                </div>
              )}

              {activeCitations.length > 0 && streaming && (
                <div className="flex flex-wrap gap-1.5">
                  {activeCitations.map((c, i) => (
                    <span
                      key={i}
                      className="rounded-full bg-[#8BAE42]/15 px-2.5 py-0.5 text-[11px] font-semibold text-[#4D6619]"
                    >
                      {c}
                    </span>
                  ))}
                </div>
              )}

              <div ref={bottomRef} />
            </div>

            {/* Follow-up Suggestion Chips */}
            {followUps.length > 0 && !streaming && (
              <div className="border-t border-[#DCDDD7] bg-[#F5F3EE] px-4 py-2.5">
                <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#9A9F97]">
                  Suggested follow-ups
                </p>
                <div className="flex flex-wrap gap-1.5">
                  {followUps.map((q, idx) => (
                    <button
                      key={idx}
                      onClick={() => handleSend(q)}
                      className="rounded-full border border-[#DCDDD7] bg-white px-3 py-1 text-left text-xs font-medium text-[#17243A] transition hover:border-[#8BAE42]"
                    >
                      {q}
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* Input Form */}
            <form
              onSubmit={(e) => {
                e.preventDefault();
                handleSend();
              }}
              className="flex gap-2 border-t border-[#DCDDD7] bg-white p-4"
            >
              <input
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder="Ask your career copilot..."
                disabled={streaming}
                className="flex-1 rounded-full border border-[#DCDDD7] bg-[#F5F3EE] px-4 py-2.5 text-sm outline-none focus:border-[#8BAE42]"
              />
              <button
                type="submit"
                disabled={streaming || !input.trim()}
                className="rounded-full bg-[#17243A] px-5 py-2.5 text-sm font-semibold text-white disabled:opacity-50"
              >
                Send
              </button>
            </form>
          </div>
        </div>
      )}
    </>
  );
}

export default CareerCopilotDrawer;