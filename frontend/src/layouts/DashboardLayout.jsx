import React, { useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import {
  Activity,
  ArrowLeftRight,
  Bell,
  Bitcoin,
  BrainCircuit,
  FileDown,
  LayoutDashboard,
  LogOut,
  Menu,
  Settings,
  Shield,
  Wallet,
  X,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { ConfirmDialog } from "../components/UIStates";

const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/transactions", label: "Bitcoin Transactions", icon: ArrowLeftRight },
  { to: "/ai-analysis", label: "AI Analysis", icon: BrainCircuit },
  { to: "/wallet-analysis", label: "Wallet Analysis", icon: Wallet },
  { to: "/alerts", label: "Alerts", icon: Bell },
  { to: "/reports", label: "Reports", icon: FileDown },
  { to: "/settings", label: "Settings", icon: Settings },
];

export default function DashboardLayout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [confirmLogout, setConfirmLogout] = useState(false);

  const currentNav = NAV_ITEMS.find((item) => location.pathname.startsWith(item.to));
  const pageTitle = currentNav ? currentNav.label : "Transaction Details";

  const handleLogout = () => {
    setConfirmLogout(false);
    logout();
    navigate("/login");
  };

  return (
    <div className="app-shell">
      <aside className={`sidebar ${sidebarOpen ? "open" : ""}`}>
        <div className="sidebar-brand">
          <div className="brand-icon">
            <Bitcoin size={22} />
          </div>
          <div style={{ flex: 1 }}>
            <div className="brand-title">BitGuard AI</div>
            <div className="brand-sub">BTC Traffic Monitor</div>
          </div>
          <button
            className="mobile-menu-btn"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close sidebar"
          >
            <X size={18} />
          </button>
        </div>

        <nav className="sidebar-nav">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) => `nav-link ${isActive ? "active" : ""}`}
              >
                <Icon size={18} />
                <span>{item.label}</span>
              </NavLink>
            );
          })}
        </nav>

        <div className="sidebar-footer">
          <div className="user-chip">
            <div className="user-meta">
              <div className="user-name">{user?.full_name || user?.username || "Analyst"}</div>
              <div className="user-email">{user?.email || ""}</div>
            </div>
            <span className="badge badge-info">
              <Shield size={11} />
              {user?.role || "admin"}
            </span>
          </div>
          <button
            className="btn btn-secondary btn-sm"
            style={{ width: "100%" }}
            onClick={() => setConfirmLogout(true)}
          >
            <LogOut size={15} />
            Sign Out
          </button>
        </div>
      </aside>

      <div className="main-area">
        <header className="topbar">
          <div className="topbar-left">
            <button
              className="mobile-menu-btn"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open menu"
            >
              <Menu size={20} />
            </button>
            <h1 style={{ fontSize: "1.1rem", fontWeight: 600 }}>{pageTitle}</h1>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            <span className="badge badge-btc">
              <Activity size={13} />
              Bitcoin Mainnet (Public API)
            </span>
          </div>
        </header>

        <main className="page-content">
          <Outlet />
        </main>
      </div>

      <ConfirmDialog
        open={confirmLogout}
        title="Sign out of BitGuard AI?"
        message="Your current session token will be cleared from this browser."
        confirmLabel="Sign Out"
        onConfirm={handleLogout}
        onCancel={() => setConfirmLogout(false)}
      />
    </div>
  );
}
