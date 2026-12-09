import { useEffect } from "react";

// Give the existing paired field labels and controls a programmatic association.
// IDs are stable for a rendered form layout and preserve any explicit IDs.
export function useAccessibleFieldLabels() {
  useEffect(() => {
    const associateLabels = () => {
      document.querySelectorAll(".field").forEach((field, index) => {
        const label = Array.from(field.children).find((child) => child.tagName === "LABEL");
        const control = field.querySelector("input, select, textarea");
        if (!label || !control || label.contains(control)) return;
        const id = control.id || `kk-field-${index}`;
        control.id = id;
        label.htmlFor = id;
      });
    };
    associateLabels();
    const observer = new MutationObserver(associateLabels);
    observer.observe(document.body, { childList: true, subtree: true });
    return () => observer.disconnect();
  }, []);
}
