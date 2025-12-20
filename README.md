# Philosophy Vision

**Philosophy Vision** is a minimalist web application that connects a **local multimodal LLM** (**Gemma3 via Ollama**) to image analysis. Upload any image and receive a **real-time philosophical interpretation** (streamed text) from selectable schools of thought — **fully local**, with a **Matrix-inspired** UI.

---

## What it does

* Upload an image (drag & drop or click to select).
* The browser converts the image to Base64 and sends it to your **local** Ollama API.
* Gemma3 returns a **streamed** response describing philosophical themes with evidence from the image.
* You can select a **philosophical perspective** to shape the interpretation.

---

## Features

* 🧠 Local multimodal model: **Gemma3** running via **Ollama**
* 🏛️ Philosophy perspective selector:
  * General philosophical analysis (default)
  * Rationalism
  * Empiricism
  * Political philosophy
  * Idealism
  * Existentialism
  * Phenomenology
  * Pragmatism
  * Analytic philosophy
* ⚡ Streaming output (updates in real time)
* 🖼️ Reliable first-try image upload (cross-browser safe)
* ✨ Matrix-style animated background
* 🧹 Clear Output button
* Markdown formatting in output (supports **bold** and *italic*)

---

## How it works (internal flow)

1. The browser reads the selected image using **FileReader**.
2. The image is resized in a hidden canvas for performance.
3. The app sends a request to `http://localhost:11434/api/chat`:
   * `model: gemma3`
   * `messages: [{ role: "user", content: prompt, images: [base64] }]`
   * `stream: true`
4. Ollama streams NDJSON; the page parses it line-by-line and renders output live.

Everything runs on your machine; nothing is uploaded to external servers.

---

## Requirements

* Windows / macOS / Linux
* Python 3.x (only for running a tiny local web server)
* Ollama installed: [https://ollama.com](https://ollama.com)
* A modern browser (Chrome / Firefox / Safari / Edge)

---

## Setup & Run (Any PC)

### 1) Install Ollama

Download and install from: [https://ollama.com](https://ollama.com)

Verify:
* `ollama --version`

### 2) Pull the model
* `ollama pull gemma3`

### 3) Start Ollama server
* `ollama serve`

Default endpoint:
* `http://localhost:11434`

If you get:
`Error: listen tcp 127.0.0.1:11434: bind: address already in use`

It means something is already using the port (often another Ollama instance). Find and kill it:

**macOS/Linux**
* `lsof -i :11434`
* `kill -9 <PID>`

Or kill all Ollama processes:
* `killall ollama`

Then start again:
* `ollama serve`

### 4) Run a local web server (important)

Browsers block local API calls when opening HTML via `file://`. Serve it over HTTP.

From the folder containing `philosophy_vision.html`:
* `python3 -m http.server 8000`

### 5) Open in browser
* `http://localhost:8000/philosophy_vision.html`

---

## Usage

1. Upload an image (drag & drop or click).
2. Choose a philosophical perspective (or keep **General**).
3. Optionally type your own question/prompt.
4. Click **Analyze** to stream the response.
5. Click **Clear Output** to reset the response box and start again.

---

## Test cases (examples)

### Test Case 1 — Landscape
* **Input:** mountain/lake/forest photo
* **Expected output themes:** sublimity, nature vs. human perspective, phenomenological presence
* **Typical thesis:** "The scene frames human finitude against the vastness of nature."

### Test Case 2 — City street
* **Input:** crowded urban street image
* **Expected output themes:** anonymity, social order, alienation, power relations
* **Typical thesis:** "The city reveals shared proximity without shared meaning."

### Test Case 3 — Abstract art
* **Input:** symbolic/abstract painting
* **Expected output themes:** meaning construction, form vs. perception, conceptual structure
* **Typical thesis:** "Abstraction externalizes the logic of interpretation itself."

---

## Privacy

* Images never leave your computer
* All inference runs locally via Ollama
* Works offline after the model download

---

## Known limitations

* Requires hardware capable of running Gemma3 locally (performance varies by machine)
* Interpretations are philosophical/creative, not guaranteed factual
* Not designed for OCR/object detection accuracy tasks

---

## Future outlook

* Export results to Markdown/PDF
* History of analyses (session log)
* Multi-image comparison (contrast two images through one philosophical lens)
* Additional schools (Stoicism, Structuralism, Taoism, Deconstruction)
* More UI customization (Matrix rain speed, themes)

---

## Author

**Daniil Sobolev**
PhD Student, University of Chinese Academy of Sciences (UCAS)
