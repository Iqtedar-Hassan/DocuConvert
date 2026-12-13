const API_ROOT = "/api";

async function request(path, options = {}) {
  const response = await fetch(`${API_ROOT}/${path}`, options);
  const body = await response.json().catch(() => null);
  if (!response.ok || !body?.success) {
    throw new Error(body?.message || `Request failed (${response.status}).`);
  }
  return body.data;
}

export function uploadFile(file, onProgress = () => {}) {
  const form = new FormData();
  form.append("file", file);
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${API_ROOT}/upload.php`);
    xhr.responseType = "json";
    xhr.upload.addEventListener("progress", event => {
      if (event.lengthComputable) onProgress(Math.round(event.loaded / event.total * 100));
    });
    xhr.addEventListener("load", () => {
      const body = xhr.response;
      if (xhr.status >= 200 && xhr.status < 300 && body?.success) {
        resolve(body.data);
        return;
      }
      reject(new Error(body?.message || `Upload failed (${xhr.status}).`));
    });
    xhr.addEventListener("error", () => reject(new Error("The upload connection failed.")));
    xhr.addEventListener("abort", () => reject(new Error("The upload was cancelled.")));
    xhr.send(form);
  });
}

export function fetchFormats(source) {
  return request(`formats.php?source=${encodeURIComponent(source)}`);
}

export function createJob(payload) {
  return request("convert.php", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
}

export function getJob(jobId, token) {
  return request(`status.php?job_id=${encodeURIComponent(jobId)}`, {
    headers: { "X-Job-Token": token }
  });
}

export async function downloadJob(jobId, token, filename) {
  const response = await fetch(`${API_ROOT}/download.php?job_id=${encodeURIComponent(jobId)}`, {
    headers: { "X-Job-Token": token }
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.message || "The download is unavailable.");
  }
  const blob = await response.blob();
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.append(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 60_000);
}
