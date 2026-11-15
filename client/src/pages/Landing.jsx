
import { Link } from "react-router-dom";
import PageContainer from "../components/common/PageContainer";
import Card from "../components/common/Card";

function Landing() {
    const features = [
        {
            number: "01",
            title: "Understand the Job",
            description:
                "Break down job descriptions into essential skills, requirements and expectations.",
            icon: "⌕",
        },
        {
            number: "02",
            title: "Measure Your Fit",
            description:
                "Compare your resume against the role and understand your compatibility.",
            icon: "◈",
        },
        {
            number: "03",
            title: "Find Skill Gaps",
            description:
                "Identify missing and partially matched skills that need improvement.",
            icon: "◎",
        },
        {
            number: "04",
            title: "Prepare Strategically",
            description:
                "Turn skill gaps into a focused study plan and interview preparation.",
            icon: "↗",
        },
    ];

    return (
        <PageContainer>
            <div className="min-h-screen py-6 md:py-10">

                {/* Navigation */}
                <nav className="flex items-center justify-between gap-4">
                    <Link to="/" className="shrink-0">
                        <h1 className="text-xl font-bold tracking-[-0.05em] text-[#17243A]">
                            Career<span className="text-[#8BAE42]">Lens</span>
                        </h1>
                        <p className="text-xs text-[#9A9F97]">
                            Career intelligence
                        </p>
                    </Link>

                    <div className="flex items-center gap-2 sm:gap-3">
                        <Link
                            to="/how-it-works"
                            className="hidden rounded-full px-4 py-2 text-sm font-semibold text-[#667085] transition hover:bg-white hover:text-[#17243A] md:block"
                        >
                            How It Works
                        </Link>

                        <Link
                            to="/demo"
                            className="hidden rounded-full px-4 py-2 text-sm font-semibold text-[#667085] transition hover:bg-white hover:text-[#17243A] sm:block"
                        >
                            Demo
                        </Link>

                        <Link
                            to="/login"
                            className="rounded-full border border-[#DCDDD7] bg-white px-4 py-2.5 text-sm font-semibold text-[#667085] transition hover:border-[#8BAE42] hover:text-[#17243A]"
                        >
                            Login
                        </Link>

                        <Link
                            to="/signup"
                            className="rounded-full bg-[#17243A] px-4 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:-translate-y-0.5 hover:bg-[#263851] sm:px-5"
                        >
                            Get Started
                        </Link>
                    </div>
                </nav>

                {/* Hero */}
                <section className="relative mx-auto max-w-6xl overflow-hidden py-20 md:py-28">
                    {/* Decorative elements */}
                    <div className="pointer-events-none absolute -right-16 top-10 hidden h-72 w-72 rounded-full bg-[#DCE8B9]/50 blur-3xl md:block" />
                    <div className="pointer-events-none absolute -left-20 bottom-0 hidden h-64 w-64 rounded-full bg-[#E4A23A]/10 blur-3xl md:block" />

                    <div className="relative mx-auto max-w-4xl text-center">
                        <div className="mx-auto mb-7 inline-flex items-center gap-2 rounded-full border border-[#DCDDD7] bg-white px-4 py-2 text-xs font-semibold text-[#667085] shadow-sm">
                            <span className="h-2 w-2 rounded-full bg-[#8BAE42]" />
                            AI-POWERED JOB APPLICATION INTELLIGENCE
                        </div>

                        <h2 className="text-5xl font-bold leading-[1.08] tracking-[-0.055em] text-[#17243A] sm:text-6xl md:text-7xl">
                            Turn every job application into a{" "}
                            <span className="text-[#8BAE42]">
                                smarter career strategy.
                            </span>
                        </h2>

                        <p className="mx-auto mt-7 max-w-2xl text-base leading-8 text-[#667085] md:text-lg">
                            CareerLens helps you understand job requirements,
                            measure your fit, identify skill gaps, and prepare
                            strategically for interviews — all in one place.
                        </p>

                        <div className="mt-9 flex flex-col items-center justify-center gap-3 sm:flex-row">
                            <Link
                                to="/signup"
                                className="group flex w-full items-center justify-center gap-3 rounded-full bg-[#17243A] px-7 py-4 text-sm font-semibold text-white shadow-lg shadow-[#17243A]/10 transition hover:-translate-y-1 hover:bg-[#263851] sm:w-auto"
                            >
                                Get Started
                                <span className="transition-transform group-hover:translate-x-1">
                                    →
                                </span>
                            </Link>

                            <Link
                                to="/demo"
                                className="flex w-full items-center justify-center gap-2 rounded-full border border-[#DCDDD7] bg-white px-7 py-4 text-sm font-semibold text-[#17243A] transition hover:-translate-y-1 hover:border-[#8BAE42] sm:w-auto"
                            >
                                Explore Demo
                                <span>↗</span>
                            </Link>
                        </div>

                        <p className="mt-5 text-xs text-[#9A9F97]">
                            Start organizing your job search with clarity.
                        </p>
                    </div>

                    {/* Product preview */}
                    <div className="relative mx-auto mt-16 max-w-4xl">
                        <div className="absolute inset-0 translate-y-4 rounded-[32px] bg-[#17243A]/5 blur-xl" />

                        <div className="relative overflow-hidden rounded-[26px] border border-[#DCDDD7] bg-white p-5 shadow-[0_24px_80px_rgba(23,36,58,0.09)] sm:p-8">
                            <div className="flex items-center justify-between border-b border-[#ECEDE8] pb-5">
                                <div>
                                    <p className="text-xs font-semibold uppercase tracking-widest text-[#9A9F97]">
                                        Career overview
                                    </p>
                                    <h3 className="mt-1 text-lg font-bold text-[#17243A]">
                                        Your job search, at a glance.
                                    </h3>
                                </div>

                                <span className="rounded-full bg-[#F0F2E9] px-3 py-1.5 text-xs font-semibold text-[#667085]">
                                    Preview
                                </span>
                            </div>

                            <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
                                {[
                                    ["Applications", "12"],
                                    ["Active", "08"],
                                    ["Average Match", "84%"],
                                    ["Interviews", "04"],
                                ].map(([label, value]) => (
                                    <div
                                        key={label}
                                        className="rounded-2xl bg-[#F8F7F3] p-4"
                                    >
                                        <p className="text-[10px] font-semibold uppercase tracking-wider text-[#9A9F97] sm:text-xs">
                                            {label}
                                        </p>
                                        <p className="mt-3 text-2xl font-bold tracking-tight text-[#17243A] sm:text-3xl">
                                            {value}
                                        </p>
                                    </div>
                                ))}
                            </div>

                            <div className="mt-5 grid gap-4 sm:grid-cols-[1.2fr_0.8fr]">
                                <div className="rounded-2xl border border-[#ECEDE8] p-5">
                                    <p className="text-sm font-bold text-[#17243A]">
                                        Application progress
                                    </p>

                                    <div className="mt-5 space-y-4">
                                        {[
                                            ["Applied", "75%", "#315B64"],
                                            ["Assessment", "55%", "#E4A23A"],
                                            ["Interview", "35%", "#8BAE42"],
                                        ].map(([label, width, color]) => (
                                            <div key={label}>
                                                <div className="mb-2 flex justify-between text-xs">
                                                    <span className="font-medium text-[#667085]">
                                                        {label}
                                                    </span>
                                                    <span className="text-[#9A9F97]">
                                                        {width}
                                                    </span>
                                                </div>
                                                <div className="h-2 overflow-hidden rounded-full bg-[#F0F0EA]">
                                                    <div
                                                        className="h-full rounded-full"
                                                        style={{
                                                            width,
                                                            backgroundColor: color,
                                                        }}
                                                    />
                                                </div>
                                            </div>
                                        ))}
                                    </div>
                                </div>

                                <div className="flex flex-col justify-between rounded-2xl bg-[#17243A] p-5 text-white">
                                    <div>
                                        <p className="text-xs font-semibold uppercase tracking-wider text-[#B7D86A]">
                                            CareerLens insight
                                        </p>
                                        <h4 className="mt-3 text-xl font-bold">
                                            Know what to improve next.
                                        </h4>
                                        <p className="mt-3 text-xs leading-6 text-white/60">
                                            Understand your skill gaps and focus
                                            on what matters for your target role.
                                        </p>
                                    </div>

                                    <div className="mt-6 flex items-center justify-between border-t border-white/10 pt-4">
                                        <span className="text-xs text-white/50">
                                            Personalized insights
                                        </span>
                                        <span className="text-xl text-[#B7D86A]">
                                            ↗
                                        </span>
                                    </div>
                                </div>
                            </div>

                            <p className="mt-4 text-center text-[10px] text-[#9A9F97]">
                                Illustrative product preview · Sample figures
                            </p>
                        </div>
                    </div>
                </section>

                {/* Workflow */}
                <section className="mx-auto max-w-6xl py-12 md:py-16">
                    <div className="mb-9 max-w-2xl">
                        <p className="text-sm font-semibold tracking-wide text-[#8BAE42]">
                            ONE CONNECTED WORKFLOW
                        </p>

                        <h3 className="mt-3 text-3xl font-bold tracking-[-0.04em] text-[#17243A] md:text-4xl">
                            From job description to interview strategy.
                        </h3>

                        <p className="mt-4 text-sm leading-7 text-[#667085] md:text-base">
                            CareerLens connects the different parts of your
                            job search instead of treating every application
                            as a separate task.
                        </p>
                    </div>

                    <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
                        {features.map((feature) => (
                            <Card key={feature.number}>
                                <div className="flex items-center justify-between">
                                    <p className="text-sm font-bold text-[#8BAE42]">
                                        {feature.number}
                                    </p>

                                    <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#F0F2E9] text-xl text-[#315B64]">
                                        {feature.icon}
                                    </span>
                                </div>

                                <h4 className="mt-6 text-lg font-bold text-[#17243A]">
                                    {feature.title}
                                </h4>

                                <p className="mt-3 text-sm leading-6 text-[#667085]">
                                    {feature.description}
                                </p>
                            </Card>
                        ))}
                    </div>
                </section>

                {/* Demo section */}
                <section className="mx-auto mt-12 max-w-6xl md:mt-16">
                    <div className="overflow-hidden rounded-[28px] border border-[#DCDDD7] bg-white">
                        <div className="grid items-center gap-8 p-7 sm:p-10 md:grid-cols-2 md:p-12">
                            <div>
                                <p className="text-sm font-semibold tracking-wide text-[#8BAE42]">
                                    SEE IT IN ACTION
                                </p>

                                <h3 className="mt-3 text-3xl font-bold tracking-[-0.04em] text-[#17243A]">
                                    Explore a complete application journey.
                                </h3>

                                <p className="mt-4 text-sm leading-7 text-[#667085]">
                                    Explore a sample candidate profile,
                                    applications, match analysis, skill gaps,
                                    study plans, and interview questions.
                                </p>

                                <Link
                                    to="/demo"
                                    className="mt-7 inline-flex items-center gap-2 rounded-full bg-[#17243A] px-6 py-3.5 text-sm font-semibold text-white transition hover:-translate-y-0.5 hover:bg-[#263851]"
                                >
                                    Explore the Demo
                                    <span>→</span>
                                </Link>
                            </div>

                            <div className="rounded-2xl bg-[#F5F3EE] p-6 sm:p-8">
                                <div className="flex items-center justify-between">
                                    <p className="text-sm font-bold text-[#17243A]">
                                        Application insight
                                    </p>
                                    <span className="rounded-full bg-[#DCE8B9] px-3 py-1 text-[10px] font-bold text-[#315B64]">
                                        SAMPLE
                                    </span>
                                </div>

                                <div className="mt-7 flex items-center gap-5">
                                    <div className="flex h-20 w-20 shrink-0 items-center justify-center rounded-full border-[7px] border-[#DCE8B9] text-xl font-bold text-[#315B64]">
                                        84%
                                    </div>
                                    <div>
                                        <h4 className="font-bold text-[#17243A]">
                                            Strong compatibility
                                        </h4>
                                        <p className="mt-1 text-xs leading-5 text-[#667085]">
                                            Understand matched skills and
                                            areas that need improvement.
                                        </p>
                                    </div>
                                </div>

                                <div className="mt-7 border-t border-[#DCDDD7] pt-5">
                                    <div className="flex flex-wrap gap-2">
                                        {["React", "JavaScript", "SQL", "Node.js"].map(
                                            (skill) => (
                                                <span
                                                    key={skill}
                                                    className="rounded-full border border-[#DCDDD7] bg-white px-3 py-1.5 text-xs font-medium text-[#667085]"
                                                >
                                                    {skill}
                                                </span>
                                            )
                                        )}
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </section>

                {/* Final CTA */}
                <section className="mx-auto max-w-3xl py-20 text-center md:py-28">
                    <div className="mx-auto mb-5 flex h-12 w-12 items-center justify-center rounded-2xl bg-[#DCE8B9] text-xl text-[#315B64]">
                        ✦
                    </div>

                    <h3 className="text-3xl font-bold tracking-[-0.04em] text-[#17243A] md:text-5xl">
                        Make every application more intentional.
                    </h3>

                    <p className="mx-auto mt-5 max-w-xl text-sm leading-7 text-[#667085] md:text-base">
                        Stop guessing what to improve. Turn job requirements
                        into a clear preparation strategy with CareerLens.
                    </p>

                    <Link
                        to="/signup"
                        className="mt-8 inline-flex items-center gap-3 rounded-full bg-[#17243A] px-7 py-4 text-sm font-semibold text-white shadow-lg shadow-[#17243A]/10 transition hover:-translate-y-1 hover:bg-[#263851]"
                    >
                        Create Your CareerLens Account
                        <span>→</span>
                    </Link>
                </section>

                {/* Footer */}
                <footer className="flex flex-col justify-between gap-4 border-t border-[#DCDDD7] py-7 text-xs text-[#9A9F97] sm:flex-row sm:items-center">
                    <p>
                        © {new Date().getFullYear()} CareerLens. All rights
                        reserved.
                    </p>

                    <div className="flex flex-wrap gap-5">
                        <Link to="/how-it-works" className="transition hover:text-[#17243A]">
                            How It Works
                        </Link>
                        <Link to="/demo" className="transition hover:text-[#17243A]">
                            Demo
                        </Link>
                        <Link to="/login" className="transition hover:text-[#17243A]">
                            Login
                        </Link>
                    </div>
                </footer>
            </div>
        </PageContainer>
    );
}

export default Landing;
