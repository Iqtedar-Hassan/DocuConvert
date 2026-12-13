import { getJob } from "./api.js";
import { showMessage } from "./ui.js";

const STAGES = {
  pending: "Waiting for worker",
  processing: "Converting your document",
  completed: "Preparing download"
};

export async function pollJob(job, onComplete, onFailure) {
  let delay = 800;
  const deadline = Date.now() + 10 * 60 * 1000;
  while (Date.now() < deadline) {
    try {
      const current = await getJob(job.job_id, job.job_token);
      const label = STAGES[current.status] || "Converting your document";
      document.getElementById("progress-stage").textContent = current.stage || label;
      const progressTrack = document.querySelector('[role="progressbar"]');
      progressTrack.setAttribute("aria-valuetext", current.stage || label);
      document.getElementById("progress-bar").classList.toggle("is-complete", current.status === "completed");
      if (current.status === "completed") {
        await onComplete(current);
        return;
      }
      if (current.status === "failed" || current.status === "expired") {
        throw new Error(current.message || "The conversion could not be completed.");
      }
    } catch (error) {
      if (error.message.includes("worker is not running")) {
        showMessage("conversion-error", error.message);
        document.getElementById("retry-button").hidden = false;
        onFailure(error);
        return;
      }
      if (error.message !== "Failed to fetch") {
        showMessage("conversion-error", error.message);
        document.getElementById("retry-button").hidden = false;
        onFailure(error);
        return;
      }
    }
    await new Promise(resolve => setTimeout(resolve, delay));
    delay = Math.min(Math.round(delay * 1.4), 5000);
  }
  const error = new Error("This conversion is taking longer than expected. You can retry it.");
  showMessage("conversion-error", error.message);
  document.getElementById("retry-button").hidden = false;
  onFailure(error);
}
