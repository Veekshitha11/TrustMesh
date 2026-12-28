import { NavLink } from "react-router-dom";

import {
  Network,
  LayoutDashboard,
  Bot,
  PlayCircle,
  ShieldAlert,
  SlidersHorizontal,
  History,
  X,
} from "lucide-react";

// Define navigation items for the dashboard
const links = [
  {
    name: "Dashboard",
    path: "/",
    icon: LayoutDashboard,
  },
  {
    name: "Agent Network",
    path: "/agents",
    icon: Bot,
  },
  {
    name: "Playground",
    path: "/playground",
    icon: PlayCircle,
  },
  {
    name: "Attack Simulator",
    path: "/attacks",
    icon: ShieldAlert,
  },
  {
    name: "Control Center",
    path: "/control",
    icon: SlidersHorizontal,
  },
  {
    name: "Task History",
    path: "/history",
    icon: History,
  },
];

export default function Sidebar({ open, close }) {
  return (
    <aside className={`sidebar ${open ? "open" : ""}`}>
      {/* Project branding */}
      <div className="brand">
        <div className="logo">
          <Network size={25} />
        </div>

        <span>
          Trust<span className="accent">Mesh</span>
        </span>

        <button className="icon-btn mobile" onClick={close}>
          <X size={20} />
        </button>
      </div>

      <p className="nav-heading">WORKSPACE</p>

      {/* Generate navigation links dynamically */}
      <nav>
        {links.map(({ name, path, icon: Icon }) => (
          <NavLink
            key={path}
            end={path === "/"}
            to={path}
            onClick={close}
            className={({ isActive }) =>
              isActive ? "nav-link active" : "nav-link"
            }
          >
            <Icon size={19} />
            {name}
          </NavLink>
        ))}
      </nav>

      {/* Display environment information */}
      <div className="sidebar-footer">
        <div className="environment">
          <span className="dot" />
          Local environment
        </div>

        <p>TrustMesh v1.0</p>
        <p>Agent collaboration platform</p>
      </div>
    </aside>
  );
}