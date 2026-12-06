import React, { useState } from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import "./styles/app.css";

let initialState = null;
try {
  const raw = document.getElementById("initial-state")?.textContent;
  if (raw) {
    initialState = JSON.parse(raw);
  }
} catch {
  initialState = null;
}

createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App initialState={initialState} />
  </React.StrictMode>
);
