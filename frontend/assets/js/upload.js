import { uploadFile } from "./api.js";
import { clearMessage, formatSize, showMessage, showPanel } from "./ui.js";

const MAX_FILE_BYTES = 20 * 1024 * 1024;
const ALLOWED_EXTENSIONS = new Set(["pdf", "doc", "docx", "ppt", "pptx", "xls", "xlsx", "txt", "jpg", "jpeg", "png"]);

function extensionOf(name) {
  return name.includes(".") ? name.split(".").pop().toLowerCase() : "";
}

export function initializeUpload(state, onUploaded) {
  const input = document.getElementById("file-input");
  const zone = document.getElementById("drop-zone");
  const browse = document.getElementById("browse-button");
  const remove = document.getElementById("remove-file");
  const replace = document.getElementById("replace-file");
  const removeSelected = document.getElementById("remove-selected");

  browse.addEventListener("click", () => input.click());
  replace.addEventListener("click", () => input.click());
  zone.addEventListener("click", event => {
    if (event.target.closest("button")) return;
    input.click();
  });
  input.addEventListener("change", () => {
    const [file] = input.files || [];
    if (file) void selectFile(file, state, onUploaded);
    input.value = "";
  });
  const clearSelectedFile = () => {
    state.file = null;
    state.fileInfo = null;
    document.getElementById("file-card").hidden = true;
    clearMessage("upload-error");
    showPanel("upload-panel");
  };
  remove.addEventListener("click", clearSelectedFile);
  removeSelected.addEventListener("click", clearSelectedFile);
  for (const eventName of ["dragenter", "dragover"]) {
    zone.addEventListener(eventName, event => {
      event.preventDefault();
      zone.classList.add("is-dragging");
    });
  }
  for (const eventName of ["dragleave", "drop"]) {
    zone.addEventListener(eventName, event => {
      event.preventDefault();
      zone.classList.remove("is-dragging");
    });
  }
  zone.addEventListener("drop", event => {
    const [file] = event.dataTransfer?.files || [];
    if (file) void selectFile(file, state, onUploaded);
  });
}

async function selectFile(file, state, onUploaded) {
  clearMessage("upload-error");
  clearMessage("format-error");
  const errorElement = document.getElementById("format-panel").hidden
    ? "upload-error"
    : "format-error";
  const extension = extensionOf(file.name);
  if (!ALLOWED_EXTENSIONS.has(extension)) {
    showMessage(errorElement, "That file extension is not supported.");
    return;
  }
  if (file.size <= 0 || file.size > MAX_FILE_BYTES) {
    showMessage(errorElement, "Choose a non-empty file no larger than 20 MB.");
    return;
  }
  const convertButton = document.getElementById("convert-button");
  const wasConversionAvailable = !convertButton.disabled;
  convertButton.disabled = true;
  document.getElementById("file-input").disabled = true;
  const card = document.getElementById("file-card");
  const name = document.getElementById("file-name");
  const meta = document.getElementById("file-meta");
  name.textContent = file.name;
  meta.textContent = `${extension.toUpperCase()} · ${formatSize(file.size)} · Uploading 0%…`;
  document.getElementById("file-icon").textContent = extension.toUpperCase().slice(0, 4);
  card.hidden = false;
  let uploaded;
  try {
    uploaded = await uploadFile(file, percent => {
      meta.textContent = `${extension.toUpperCase()} · ${formatSize(file.size)} · Uploading ${percent}%…`;
    });
  } catch (error) {
    meta.textContent = `${extension.toUpperCase()} · ${formatSize(file.size)}`;
    if (!state.fileInfo) card.hidden = true;
    showMessage(errorElement, error.message);
    convertButton.disabled = wasConversionAvailable ? false : !state.target;
    document.getElementById("file-input").disabled = false;
    return;
  }
  state.file = file;
  state.fileInfo = uploaded;
  meta.textContent = `${uploaded.format.toUpperCase()} · ${formatSize(uploaded.size)} · Uploaded`;
  try {
    await onUploaded(uploaded);
  } catch (error) {
    showPanel("format-panel");
    showMessage("format-error", `The file was uploaded, but its output options could not be loaded: ${error.message}`);
    convertButton.disabled = true;
  } finally {
    document.getElementById("file-input").disabled = false;
  }
}
