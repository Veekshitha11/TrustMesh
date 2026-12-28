// ============================================================
// TRUSTMESH - SIDEBAR NAVIGATION
// ============================================================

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


// ============================================================
// NAVIGATION ITEMS
// ============================================================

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


// ============================================================
// SIDEBAR COMPONENT
// ============================================================

export default function Sidebar({
  open,
  close,
  demo,
  authorized,
}) {

  // Hide administrative controls during demo sessions
  const visibleLinks = links.filter((item) => {

    if (demo && item.path === "/control") {
      return false;
    }

    return true;
  });


  // Determine the current access mode
  const accessMode = demo
    ? "Demo Mode"
    : authorized
      ? "Operator Mode"
      : "Public View";


  return (
    <aside
      className={`sidebar ${open ? "open" : ""}`}
    >

      {/* ================================================
          APPLICATION BRANDING
      ================================================ */}

      <div className="brand">

        <div className="logo">
          <Network size={25} />
        </div>

        <span>
          Trust
          <span className="accent">
            Mesh
          </span>
        </span>

        {/* Close the sidebar on mobile devices */}
        <button
          className="icon-btn mobile"
          onClick={close}
          aria-label="Close sidebar"
        >
          <X size={20} />
        </button>

      </div>


      {/* ================================================
          NAVIGATION
      ================================================ */}

      <p className="nav-heading">
        WORKSPACE
      </p>

      <nav>

        {/* Generate navigation links dynamically */}
        {visibleLinks.map(
          ({
            name,
            path,
            icon: Icon,
          }) => (

            <NavLink
              key={path}
              end={path === "/"}
              to={path}
              onClick={close}

              // Highlight the currently selected page
              className={({ isActive }) =>
                isActive
                  ? "nav-link active"
                  : "nav-link"
              }
            >

              <Icon size={19} />

              {name}

            </NavLink>
          )
        )}

      </nav>


      {/* ================================================
          CURRENT ACCESS MODE
      ================================================ */}

      <div className="sidebar-footer">

        <div className="environment">

          <span
            className="dot"
            style={{
              backgroundColor: demo
                ? "#818cf8"
                : authorized
                  ? "#22c55e"
                  : "#94a3b8",
            }}
          />

          {accessMode}

        </div>

        <p>
          TrustMesh v1.0
        </p>

        <p>
          Agent collaboration platform
        </p>

      </div>

    </aside>
  );
}