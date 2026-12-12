
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../../context/AuthContext";
import CareerCopilotDrawer from "../ai/CareerCopilotDrawer";

const navigation = [
    { name: "Dashboard", path: "/dashboard", icon: "⌂" },
    { name: "Applications", path: "/applications", icon: "▣" },
    { name: "Resume", path: "/resume", icon: "▤" },
    { name: "Analytics", path: "/analytics", icon: "◔" },
];

function MainLayout() {
    const { logout } = useAuth();
    const navigate = useNavigate();

    const handleLogout = () => {
        logout();
        navigate("/login", { replace: true });
    };

    return (
        <div className="min-h-screen bg-[#F5F3EE] text-[#17243A] md:flex">
            <aside className="w-full border-b border-[#DCDDD7] bg-[#F5F3EE] md:flex md:min-h-screen md:w-64 md:flex-col md:border-b-0 md:border-r">
                <div className="flex items-center justify-between px-6 py-5 md:block md:px-6 md:py-8">
                    <div>
                        <h1 className="text-xl font-bold tracking-[-0.04em]">
                            CareerLens
                        </h1>
                        <p className="mt-1 text-xs text-[#9A9F97]">
                            Career intelligence
                        </p>
                    </div>
                </div>

                <nav className="flex gap-2 overflow-x-auto px-4 pb-4 md:block md:flex-1 md:px-4">
                    {navigation.map((item) => (
                        <NavLink
                            key={item.path}
                            to={item.path}
                            className={({ isActive }) =>
                                `flex shrink-0 items-center gap-3 rounded-2xl px-4 py-3 text-sm font-semibold transition ${
                                    isActive
                                        ? "bg-[#17243A] text-white"
                                        : "text-[#667085] hover:bg-white hover:text-[#17243A]"
                                }`
                            }
                        >
                            <span>{item.icon}</span>
                            {item.name}
                        </NavLink>
                    ))}
                </nav>

                {/* Logout */}
                <div className="border-t border-[#DCDDD7] p-4 md:mt-auto">
                    <button
                        onClick={handleLogout}
                        className="flex w-full items-center gap-3 rounded-2xl px-4 py-3 text-sm font-semibold text-[#A52B2D] transition hover:bg-white"
                    >
                        <svg
                            xmlns="http://www.w3.org/2000/svg"
                            width="18"
                            height="18"
                            viewBox="0 0 24 24"
                            fill="none"
                            stroke="currentColor"
                            strokeWidth="2"
                            strokeLinecap="round"
                            strokeLinejoin="round"
                        >
                            <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
                            <polyline points="16 17 21 12 16 7" />
                            <line x1="21" y1="12" x2="9" y2="12" />
                        </svg>
                        Logout
                    </button>
                </div>
            </aside>

            <main className="min-w-0 flex-1">
                <Outlet />
            </main>
            <CareerCopilotDrawer/>
        </div>
    );
}

export default MainLayout;
