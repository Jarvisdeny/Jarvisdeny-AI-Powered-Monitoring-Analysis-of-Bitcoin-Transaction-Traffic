import React from "react";

export default function StatCard({ title, value, subtitle, icon: Icon, accentColor = "#3B82F6" }) {
  return (
    <div className="stat-card">
      <div className="stat-top">
        <span>{title}</span>
        {Icon && (
          <span
            style={{
              width: 32,
              height: 32,
              borderRadius: 8,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              background: `${accentColor}20`,
              color: accentColor,
            }}
          >
            <Icon size={17} />
          </span>
        )}
      </div>
      <div className="stat-value" style={{ color: "#F8FAFC" }}>
        {value}
      </div>
      {subtitle && <div className="stat-sub">{subtitle}</div>}
    </div>
  );
}
