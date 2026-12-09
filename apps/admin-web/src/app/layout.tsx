import type { Metadata } from "next";
import React from "react";

export const metadata: Metadata = {
  title: "SmartAttend — Admin & HOD Dashboard",
  description: "College Attendance Management Ecosystem",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body style={{ margin: 0, fontFamily: "system-ui, -apple-system, sans-serif", backgroundColor: "#F8FAFC", color: "#0F172A" }}>
        {children}
      </body>
    </html>
  );
}
