const panels = ["upload-panel", "format-panel", "progress-panel", "result-panel"];

export function showPanel(activeId) {
  for (const id of panels) document.getElementById(id).hidden = id !== activeId;
  const step = activeId === "upload-panel" ? "STEP 1 OF 3" : activeId === "format-panel" ? "STEP 2 OF 3" : "STEP 3 OF 3";
  document.getElementById("step-indicator").textContent = step;
}

export function showMessage(elementId, message) {
  const element = document.getElementById(elementId);
  element.textContent = message;
  element.hidden = false;
}

export function clearMessage(elementId) {
  const element = document.getElementById(elementId);
  element.textContent = "";
  element.hidden = true;
}

export function formatSize(bytes) {
  if (bytes < 1024) return `${bytes} bytes`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}
