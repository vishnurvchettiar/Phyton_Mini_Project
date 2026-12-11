import React, { useEffect, useState } from "react";

export default function ReportChart({ src, alt, title }) {
  const [isOpen, setIsOpen] = useState(false);

  useEffect(() => {
    if (!isOpen) return undefined;
    const closeOnEscape = (event) => {
      if (event.key === "Escape") setIsOpen(false);
    };
    window.addEventListener("keydown", closeOnEscape);
    return () => window.removeEventListener("keydown", closeOnEscape);
  }, [isOpen]);

  return (
    <>
      <button
        className="report-chart-trigger"
        type="button"
        onClick={() => setIsOpen(true)}
        aria-label={`Open ${title} chart`}
      >
        <img className="chart-img" src={src} alt={alt} />
        <span className="report-chart-hint">Click to enlarge</span>
      </button>
      {isOpen && (
        <div
          className="report-chart-overlay"
          role="presentation"
          onClick={() => setIsOpen(false)}
        >
          <section
            className="report-chart-dialog"
            role="dialog"
            aria-modal="true"
            aria-label={title}
            onClick={(event) => event.stopPropagation()}
          >
            <header className="report-chart-dialog-header">
              <h2>{title}</h2>
              <button
                className="report-chart-close"
                type="button"
                onClick={() => setIsOpen(false)}
                aria-label="Close chart"
                autoFocus
              >
                ×
              </button>
            </header>
            <img className="report-chart-expanded" src={src} alt={alt} />
          </section>
        </div>
      )}
    </>
  );
}
