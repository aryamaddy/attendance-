"use client";

import React, { useEffect, useState } from "react";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";

const SIDEBAR_ITEMS = [
  "Overview",
  "Students",
  "Teachers",
  "Parents",
  "Courses",
  "Departments",
  "Branches",
  "Semesters",
  "Sections",
  "Subjects",
  "Academic Years",
  "Timetable",
  "Teacher Assignments",
  "Student Registrations",
  "Attendance Sessions",
  "Attendance Reports",
  "Notifications",
  "Registration Documents",
  "Audit Logs",
  "Settings",
];

export default function AdminDashboardPage() {
  const [activeTab, setActiveTab] = useState("Overview");
  const [apiStatus, setApiStatus] = useState<"checking" | "online" | "offline">("checking");

  useEffect(() => {
    fetch(`${API_URL.replace("/api/v1", "")}/health`)
      .then((res) => (res.ok ? setApiStatus("online") : setApiStatus("offline")))
      .catch(() => setApiStatus("offline"));
  }, []);

  return (
    <div style={{ display: "flex", minHeight: "100vh" }}>
      <aside style={{ width: 250, backgroundColor: "#0F172A", color: "#F8FAFC", padding: "20px 12px", overflowY: "auto" }}>
        <div style={{ fontSize: 20, fontWeight: 700, padding: "0 12px 20px", borderBottom: "1px solid #1E293B" }}>
          SmartAttend
          <div style={{ fontSize: 11, fontWeight: 400, color: "#94A3B8", marginTop: 4 }}>College ERP & Attendance</div>
        </div>
        <nav style={{ marginTop: 12, display: "flex", flexDirection: "column", gap: 4 }}>
          {SIDEBAR_ITEMS.map((item) => (
            <button
              key={item}
              onClick={() => setActiveTab(item)}
              style={{
                textAlign: "left",
                padding: "9px 12px",
                borderRadius: 8,
                border: "none",
                cursor: "pointer",
                fontSize: 13,
                backgroundColor: activeTab === item ? "#1E40AF" : "transparent",
                color: activeTab === item ? "#FFFFFF" : "#CBD5E1",
                fontWeight: activeTab === item ? 600 : 400,
              }}
            >
              {item}
            </button>
          ))}
        </nav>
      </aside>

      <main style={{ flex: 1, padding: 28 }}>
        <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 24 }}>
          <div>
            <h1 style={{ margin: 0, fontSize: 24 }}>{activeTab}</h1>
            <p style={{ margin: "4px 0 0", color: "#64748B", fontSize: 14 }}>
              Centralized College Attendance Management
            </p>
          </div>
          <div
            style={{
              padding: "6px 12px",
              borderRadius: 999,
              fontSize: 12,
              fontWeight: 600,
              backgroundColor: apiStatus === "online" ? "#DCFCE7" : "#FEE2E2",
              color: apiStatus === "online" ? "#166534" : "#991B1B",
            }}
          >
            Backend: {apiStatus.toUpperCase()}
          </div>
        </header>

        <section style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))", gap: 16 }}>
          {[
            { label: "Total Students", value: "—", color: "#1E40AF" },
            { label: "Total Teachers", value: "—", color: "#0D9488" },
            { label: "Today's Attendance", value: "—", color: "#16A34A" },
            { label: "Below 65% (Critical)", value: "—", color: "#DC2626" },
          ].map((card) => (
            <div
              key={card.label}
              style={{
                backgroundColor: "#FFFFFF",
                borderRadius: 12,
                padding: 20,
                boxShadow: "0 1px 3px rgba(0,0,0,0.08)",
                borderTop: `4px solid ${card.color}`,
              }}
            >
              <div style={{ fontSize: 13, color: "#64748B" }}>{card.label}</div>
              <div style={{ fontSize: 28, fontWeight: 700, marginTop: 8 }}>{card.value}</div>
            </div>
          ))}
        </section>
      </main>
    </div>
  );
}
