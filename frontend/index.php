<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="Convert supported documents with clear results and private temporary processing.">
  <meta name="theme-color" content="#f4f8f7">
  <title>DocuConvert — Simple document conversion</title>
  <link rel="stylesheet" href="/assets/css/app.css">
</head>
<body>
<main class="page-shell">
  <header class="site-header">
    <a class="brand" href="/" aria-label="DocuConvert home">
      <span class="brand-mark" aria-hidden="true">D</span>
      <span>Docu<span class="brand-accent">Convert</span></span>
    </a>
    <button id="menu-toggle" class="menu-toggle" type="button" aria-expanded="false" aria-controls="primary-navigation">
      <span class="sr-only">Toggle navigation</span><span aria-hidden="true">☰</span>
    </button>
    <nav id="primary-navigation" class="site-nav" aria-label="Main navigation">
      <a href="#how-it-works">How it works</a>
      <a href="#formats">Formats</a>
      <a href="#about">About</a>
    </nav>
  </header>

  <section class="hero" aria-labelledby="hero-title">
    <p class="eyebrow"><span class="eyebrow-dot"></span> DOCUMENT CONVERSION, SIMPLIFIED</p>
    <h1 id="hero-title">Your files, ready for <span>what's next.</span></h1>
    <p class="hero-copy">Convert documents in a few simple steps. Your files stay private and are automatically removed after processing.</p>
    <a class="button button-primary hero-action" href="#converter">Start converting <span aria-hidden="true">↓</span></a>
    <div class="trust-row" aria-label="Service details">
      <span><span aria-hidden="true">✓</span> No account required</span>
      <span><span aria-hidden="true">⌁</span> Temporary private storage</span>
      <span><span aria-hidden="true">↗</span> Clear conversion limits</span>
    </div>
  </section>

  <section id="converter" class="converter-card" aria-labelledby="converter-title">
    <div class="section-heading">
      <div>
        <p class="eyebrow">YOUR WORKFLOW</p>
        <h2 id="converter-title">Convert a document</h2>
      </div>
      <span class="step-indicator" id="step-indicator">STEP 1 OF 3</span>
    </div>

    <div id="upload-panel" class="workflow-panel">
      <div id="drop-zone" class="drop-zone" role="group" aria-labelledby="drop-zone-title" aria-describedby="upload-help">
        <input id="file-input" class="sr-only" type="file" aria-label="Select a document to convert" accept=".pdf,.doc,.docx,.ppt,.pptx,.xls,.xlsx,.txt,.jpg,.jpeg,.png">
        <span class="upload-icon" aria-hidden="true">↑</span>
        <h3 id="drop-zone-title">Drop your file here</h3>
        <p>or <button id="browse-button" class="text-button" type="button">browse files</button></p>
        <p id="upload-help" class="muted small">PDF, DOC/DOCX, PPT/PPTX, XLS/XLSX, TXT, JPEG or PNG · Up to 20 MB</p>
      </div>
      <p id="upload-error" class="message message-error" role="alert" hidden></p>
      <div id="file-card" class="file-card" hidden>
        <span id="file-icon" class="file-icon" aria-hidden="true">DOC</span>
        <div class="file-details">
          <strong id="file-name"></strong>
          <span id="file-meta" class="muted small"></span>
        </div>
        <button id="remove-file" class="icon-button" type="button" aria-label="Remove selected file">×</button>
      </div>
    </div>

    <div id="format-panel" class="workflow-panel" hidden>
      <div class="subsection-heading">
        <div><h3 id="format-heading">Choose an output format</h3><p class="muted small">Only verified, available conversions can be selected.</p></div>
        <div class="file-actions"><button id="replace-file" class="text-button" type="button">Replace file</button><button id="remove-selected" class="text-button" type="button">Remove</button></div>
      </div>
      <div id="format-list" class="format-grid" role="group" aria-labelledby="format-heading"></div>
      <div id="settings-panel" class="settings-panel" hidden></div>
      <p id="format-error" class="message message-error" role="alert" hidden></p>
      <button id="convert-button" class="button button-primary button-wide" type="button" disabled>Convert document <span aria-hidden="true">→</span></button>
    </div>

    <div id="progress-panel" class="workflow-panel" hidden aria-live="polite">
      <div class="progress-heading">
        <span class="progress-spinner" aria-hidden="true"></span>
        <div><h3 id="progress-title">Preparing your conversion</h3><p id="progress-description" class="muted">Your file is processed in a private temporary workspace.</p></div>
      </div>
      <div class="progress-track" role="progressbar" aria-label="Conversion status" aria-valuetext="Conversion queued or in progress"><span id="progress-bar"></span></div>
      <p id="progress-stage" class="muted small">Waiting for the conversion worker…</p>
      <p id="conversion-error" class="message message-error" role="alert" hidden></p>
      <button id="retry-button" class="button button-secondary" type="button" hidden>Try again</button>
    </div>

    <div id="result-panel" class="workflow-panel result-panel" hidden>
      <span class="success-icon" aria-hidden="true">✓</span>
      <p class="eyebrow">CONVERSION COMPLETE</p>
      <h3 id="result-title">Your file is ready</h3>
      <p id="result-description" class="muted"></p>
      <div class="result-actions">
        <button id="download-button" class="button button-primary" type="button">Download file <span aria-hidden="true">↓</span></button>
        <button id="another-button" class="button button-secondary" type="button">Convert another</button>
      </div>
        <p id="download-error" class="message message-error" role="alert" hidden></p>
    </div>
    <p class="privacy-note"><span aria-hidden="true">◈</span> Files are held temporarily for up to 2 hours and then removed.</p>
  </section>

  <section id="how-it-works" class="info-section">
    <p class="eyebrow">SIMPLE BY DESIGN</p><h2>Three steps. That's it.</h2>
    <div class="steps-grid">
      <article><span class="step-number">01</span><h3>Choose a file</h3><p>Upload one supported document from your device.</p></article>
      <article><span class="step-number">02</span><h3>Pick a format</h3><p>Available conversions depend on your file and installed tools.</p></article>
      <article><span class="step-number">03</span><h3>Download securely</h3><p>Get your result using a private, expiring download token.</p></article>
    </div>
  </section>

  <section id="formats" class="formats-note">
    <div><p class="eyebrow">SUPPORTED INPUTS</p><h2>Useful formats, honest results.</h2></div>
    <p>PDF · DOC/DOCX · PPT/PPTX · XLS/XLSX · TXT · JPG · PNG<br><span class="muted small">Some conversion routes require LibreOffice. Unsupported routes remain unavailable rather than generating misleading output.</span></p>
  </section>
</main>
<footer id="about" class="site-footer"><a class="brand" href="/"><span class="brand-mark" aria-hidden="true">D</span><span>Docu<span class="brand-accent">Convert</span></span></a><p>Simple conversions. Clear limitations. Private temporary processing.</p></footer>
<script type="module" src="/assets/js/app.js"></script>
</body>
</html>
