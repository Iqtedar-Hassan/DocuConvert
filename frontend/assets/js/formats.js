import { fetchFormats } from "./api.js";

const details = {
  pdf: ["PDF", "Portable document"],
  docx: ["DOCX", "Editable document"],
  pptx: ["PPTX", "Presentation"],
  xlsx: ["XLSX", "Spreadsheet"],
  jpg: ["JPG", "Compressed image"],
  png: ["PNG", "Image"],
  txt: ["TXT", "Plain text"]
};

export async function renderFormats(source, state) {
  const payload = await fetchFormats(source);
  state.routes = payload.routes;
  const list = document.getElementById("format-list");
  list.replaceChildren();
  document.getElementById("format-error").hidden = true;
  for (const [format, [extension, label]] of Object.entries(details)) {
    const route = payload.routes.find(item => item.target === format);
    const button = document.createElement("button");
    button.type = "button";
    button.className = "format-option";
    button.disabled = !route;
    button.setAttribute("aria-pressed", "false");
    const outputLabel = route?.output_kind === "editable"
      ? "editable text output"
      : route?.output_kind === "text"
        ? "plain text output"
      : route?.output_kind === "image"
        ? "image-based output"
        : "document output";
    button.setAttribute("aria-label", route ? `${label}, ${outputLabel}` : `${label}, not available for this file in this installation`);
    const symbol = document.createElement("span");
    symbol.className = "format-symbol";
    symbol.textContent = extension;
    const copy = document.createElement("span");
    copy.className = "format-copy";
    const title = document.createElement("strong");
    title.textContent = label;
    const subtitle = document.createElement("small");
    subtitle.textContent = route
      ? route.output_kind === "editable"
        ? "Editable text"
        : route.output_kind === "text"
          ? "Plain text"
        : route.output_kind === "image"
          ? "Image-based output"
          : "Document output"
      : "Not available";
    copy.append(title, subtitle);
    button.append(symbol, copy);
    if (route) {
      button.addEventListener("click", () => {
        state.target = format;
        state.route = route;
        for (const other of list.querySelectorAll(".format-option")) other.setAttribute("aria-pressed", "false");
        button.setAttribute("aria-pressed", "true");
        renderSettings(route);
        document.getElementById("convert-button").disabled = false;
      });
    }
    list.append(button);
  }
  if (payload.routes.length === 0) {
    const error = document.getElementById("format-error");
    error.textContent = "No conversion for this file is currently available. Install the required Python packages or LibreOffice, then restart the conversion worker.";
    error.hidden = false;
  }
}

function renderSettings(route) {
  const panel = document.getElementById("settings-panel");
  panel.replaceChildren();
  const settings = route.settings || [];
  if (!settings.length) {
    panel.hidden = true;
    return;
  }
  const heading = document.createElement("h4");
  heading.textContent = "Conversion settings";
  const fields = document.createElement("div");
  fields.className = "setting-fields";
  if (settings.includes("dpi")) {
    fields.append(selectField("Resolution", "dpi", [
      ["96", "Standard (96 DPI)"], ["144", "High (144 DPI)"], ["200", "Print (200 DPI)"]
    ]));
  }
  panel.append(heading, fields);
  panel.hidden = false;
}

function selectField(labelText, name, choices) {
  const label = document.createElement("label");
  label.className = "setting-field";
  label.append(document.createTextNode(labelText));
  const select = document.createElement("select");
  select.name = name;
  for (const [value, text] of choices) {
    const option = document.createElement("option");
    option.value = value;
    option.textContent = text;
    select.append(option);
  }
  label.append(select);
  return label;
}
