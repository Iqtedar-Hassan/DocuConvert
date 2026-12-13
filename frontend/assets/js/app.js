import { createJob, downloadJob } from "./api.js";
import { renderFormats } from "./formats.js";
import { pollJob } from "./progress.js";
import { initializeUpload } from "./upload.js";
import { clearMessage, showPanel } from "./ui.js";

const state = { file: null, fileInfo: null, route: null, target: null, job: null, result: null };
const convertButton = document.getElementById("convert-button");

initializeUpload(state, async uploaded => {
  state.target = null;
  state.route = null;
  convertButton.disabled = true;
  await renderFormats(uploaded.format, state);
  showPanel("format-panel");
});

document.getElementById("menu-toggle").addEventListener("click", event => {
  const nav = document.getElementById("primary-navigation");
  const expanded = event.currentTarget.getAttribute("aria-expanded") === "true";
  event.currentTarget.setAttribute("aria-expanded", String(!expanded));
  nav.classList.toggle("is-open", !expanded);
});

convertButton.addEventListener("click", async () => {
  if (!state.fileInfo || !state.target || convertButton.disabled) return;
  convertButton.disabled = true;
  clearMessage("format-error");
  try {
    const settings = {};
    const dpi = document.querySelector('[name="dpi"]');
    if (dpi) settings.dpi = Number(dpi.value);
    state.job = await createJob({
      file_id: state.fileInfo.file_id,
      file_token: state.fileInfo.file_token,
      target: state.target,
      settings
    });
    document.getElementById("progress-title").textContent = `Converting to ${state.target.toUpperCase()}`;
    document.getElementById("progress-bar").classList.remove("is-complete");
    document.getElementById("retry-button").hidden = true;
    clearMessage("conversion-error");
    showPanel("progress-panel");
    await pollJob(state.job, showResult, () => { convertButton.disabled = false; });
  } catch (error) {
    document.getElementById("format-error").textContent = error.message;
    document.getElementById("format-error").hidden = false;
    convertButton.disabled = false;
  }
});

async function showResult(result) {
  state.result = result;
  document.getElementById("result-title").textContent = result.output_name;
  document.getElementById("result-description").textContent = result.message || "Your converted file is ready for download.";
  showPanel("result-panel");
}

document.getElementById("download-button").addEventListener("click", async event => {
  event.currentTarget.disabled = true;
  clearMessage("download-error");
  try {
    await downloadJob(state.job.job_id, state.job.job_token, state.result.output_name);
  } catch (error) {
    document.getElementById("download-error").textContent = error.message;
    document.getElementById("download-error").hidden = false;
  } finally {
    event.currentTarget.disabled = false;
  }
});

document.getElementById("another-button").addEventListener("click", reset);
document.getElementById("retry-button").addEventListener("click", async () => {
  if (!state.fileInfo || !state.target) return;
  clearMessage("conversion-error");
  document.getElementById("retry-button").hidden = true;
  convertButton.disabled = true;
  try {
    const settings = {};
    const dpi = document.querySelector('[name="dpi"]');
    if (dpi) settings.dpi = Number(dpi.value);
    state.job = await createJob({
      file_id: state.fileInfo.file_id,
      file_token: state.fileInfo.file_token,
      target: state.target,
      settings
    });
  } catch (error) {
    document.getElementById("conversion-error").textContent = error.message;
    document.getElementById("conversion-error").hidden = false;
    document.getElementById("retry-button").hidden = false;
    convertButton.disabled = false;
    return;
  }
  await pollJob(state.job, showResult, () => { convertButton.disabled = false; });
});

function reset() {
  state.file = null;
  state.fileInfo = null;
  state.route = null;
  state.target = null;
  state.job = null;
  state.result = null;
  document.getElementById("file-card").hidden = true;
  document.getElementById("format-list").replaceChildren();
  document.getElementById("settings-panel").hidden = true;
  document.getElementById("progress-bar").classList.remove("is-complete");
  document.getElementById("convert-button").disabled = true;
  for (const id of ["upload-error", "format-error", "conversion-error", "download-error"]) clearMessage(id);
  showPanel("upload-panel");
  document.getElementById("converter").scrollIntoView({ behavior: "smooth", block: "center" });
}
