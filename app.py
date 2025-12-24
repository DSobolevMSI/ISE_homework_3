import base64
import io
import json
import time
from dataclasses import dataclass
from typing import Dict, Generator, Optional, Tuple

import requests
import streamlit as st
from PIL import Image, ImageStat

# ----------------------------
# UI: Page config
# ----------------------------
st.set_page_config(
    page_title="Philosophy Vision (Streamlit)",
    page_icon="🟩",
    layout="wide",
)

# ----------------------------
# Matrix-style CSS + layout polish
# ----------------------------
st.markdown(
    """
    <style>
      :root { --pv-green:#00ff95; --pv-bg:#070b08; --pv-card:#0e1813cc; --pv-edge:#1b2a22; }
      .stApp { background: radial-gradient(1200px 1200px at 70% -20%, #10392222, transparent), var(--pv-bg); }
      h1, h2, h3, .stMarkdown { color: #d7ffe8; }
      .pv-card {
        background: var(--pv-card);
        border: 1px solid var(--pv-edge);
        border-radius: 16px;
        padding: 16px;
        box-shadow: 0 10px 30px #0008;
        backdrop-filter: blur(3px);
      }
      .pv-label { color: #6bd9b4; font-size: 0.92rem; letter-spacing: .04em; text-transform: uppercase; }
      .pv-hint { color: #8fe7c6; opacity: .9; font-size: 0.9rem; }
      .pv-small { color: #8fe7c6; opacity: .85; font-size: 0.85rem; }
      .pv-divider { height: 1px; background: #1b2a22; margin: 12px 0; }
      .pv-badge {
        display:inline-block; padding: 2px 10px; border: 1px solid #214235;
        border-radius: 999px; color:#00ff95; font-family: ui-monospace, Menlo, Monaco, Consolas, "Courier New", monospace;
        font-size: 0.85rem; margin-right: 8px;
      }
      /* Make buttons a bit more "Matrix" */
      div.stButton > button {
        border-radius: 12px !important;
        border: 1px solid #214235 !important;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

# ----------------------------
# Matrix rain background (HTML canvas injected)
# ----------------------------
# Streamlit doesn't have a "true" page background canvas, but we can inject fixed-position canvas.
# This creates the "Matrix rain" behind everything.
matrix_html = """
<div style="position:fixed; inset:0; z-index:0; pointer-events:none;">
  <canvas id="mx" style="width:100%; height:100%;"></canvas>
</div>
<script>
(function(){
  const canvas = document.getElementById('mx');
  const ctx = canvas.getContext('2d');

  const glyphs = 'アイウエオカキクケコABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789≠≤≥∧∨λπΣφΩ';
  let w, h, cols, drops;

  function resize(){
    w = canvas.width = window.innerWidth;
    h = canvas.height = window.innerHeight;
    cols = Math.floor(w/18);
    drops = Array(cols).fill(0);
  }
  window.addEventListener('resize', resize);
  resize();

  function draw(){
    ctx.fillStyle = 'rgba(0, 20, 12, 0.07)';
    ctx.fillRect(0,0,w,h);
    ctx.font = '16px monospace';
    ctx.fillStyle = 'rgba(0,255,149,0.9)';

    for(let i=0;i<cols;i++){
      const ch = glyphs[Math.floor(Math.random()*glyphs.length)];
      ctx.fillText(ch, i*18, drops[i]*18);

      // SLOW SPEED:
      drops[i] += 0.28;

      if(drops[i]*18 > h && Math.random() > 0.987) drops[i] = 0;
    }
    requestAnimationFrame(draw);
  }
  draw();
})();
</script>
"""
st.components.v1.html(matrix_html, height=0)

# ----------------------------
# App header
# ----------------------------
st.markdown(
    """
    <div style="position:relative; z-index:1;">
      <span class="pv-badge">PHILOSOPHY VISION</span>
      <span class="pv-small">Gemma3 via Ollama • Streamlit Edition</span>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div style="position:relative; z-index:1;" class="pv-hint">
      Upload an image and choose a philosophical lens. The model streams a structured interpretation in real time.
    </div>
    """,
    unsafe_allow_html=True,
)

st.write("")  # spacing


# ----------------------------
# Philosophy lenses (your required list)
# ----------------------------
@dataclass(frozen=True)
class Lens:
    label: str
    instruction: str

LENSES: Dict[str, Lens] = {
    "General philosophical analysis": Lens(
        "General philosophical analysis",
        "Analyze the image philosophically. Reference specific visual evidence. "
        "Organize into 3–5 thematic bullets and end with a 1-sentence thesis.",
    ),
    "Rationalism": Lens(
        "Rationalism",
        "Analyze this image from the perspective of Rationalism. Emphasize reason, logical structure, "
        "a priori insight, necessity, and how the scene can be interpreted through concepts rather than sensation. "
        "Conclude with a thesis.",
    ),
    "Empiricism": Lens(
        "Empiricism",
        "Analyze this image through Empiricism. Emphasize perception, sensory evidence, observation, "
        "induction, and what can be grounded in experience. Conclude with a thesis.",
    ),
    "Political philosophy": Lens(
        "Political philosophy",
        "Analyze this image through Political Philosophy. Discuss power, justice, authority, rights, inequality, "
        "collective life, and institutions (explicitly tie claims to visible evidence). Conclude with a thesis.",
    ),
    "Idealism": Lens(
        "Idealism",
        "Analyze this image through Idealism. Emphasize mind-dependence, conceptual mediation, "
        "the primacy of ideas, and how meaning arises through interpretation. Conclude with a thesis.",
    ),
    "Existentialism": Lens(
        "Existentialism",
        "Analyze this image via Existentialism. Emphasize freedom, anxiety, authenticity, alienation, "
        "meaning-making, responsibility, and finitude. Conclude with a thesis.",
    ),
    "Phenomenology": Lens(
        "Phenomenology",
        "Analyze this image through Phenomenology. Describe lived experience, intentionality, "
        "the structure of appearance, embodiment, and how the scene is given to consciousness. "
        "Conclude with a thesis.",
    ),
    "Pragmatism": Lens(
        "Pragmatism",
        "Analyze this image through Pragmatism. Emphasize practical consequences, usefulness, habits, "
        "problem-solving, and what interpretations enable action. Conclude with a thesis.",
    ),
    "Analytic philosophy": Lens(
        "Analytic philosophy",
        "Analyze this image in the style of Analytic Philosophy. Emphasize clarity, conceptual precision, "
        "definitions, distinctions, and avoid vague metaphors unless grounded in evidence. Conclude with a thesis.",
    ),
}


# ----------------------------
# Helpers: image preprocessing and small "demo mode" fallback (keeps public app usable)
# ----------------------------
def resize_image(img: Image.Image, max_dim: int = 1024) -> Image.Image:
    img = img.convert("RGB")
    w, h = img.size
    scale = min(1.0, max_dim / float(max(w, h)))
    if scale < 1.0:
        img = img.resize((int(w * scale), int(h * scale)))
    return img

def image_to_base64_jpeg(img: Image.Image, quality: int = 90) -> str:
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=quality)
    return base64.b64encode(buf.getvalue()).decode("utf-8")

def quick_image_stats(img: Image.Image) -> Tuple[float, float]:
    # Simple, explainable "evidence" for demo mode: brightness + contrast
    stat = ImageStat.Stat(img.convert("L"))
    brightness = float(stat.mean[0]) / 255.0
    contrast = float(stat.stddev[0]) / 255.0
    return brightness, contrast

def demo_fallback_analysis(lens_name: str, user_prompt: str, img: Image.Image) -> str:
    # A fun fallback so the Streamlit Cloud page still "does something" if Ollama isn't reachable.
    brightness, contrast = quick_image_stats(img)
    mood = "contemplative" if brightness < 0.45 else "open"
    tension = "high" if contrast > 0.25 else "subtle"

    lens = LENSES[lens_name].label
    prompt_part = f"\n\n**User prompt:** {user_prompt}" if user_prompt.strip() else ""
    return (
        f"**(Demo mode)** Ollama endpoint is not reachable, so this is a local heuristic interpretation.\n\n"
        f"### Lens: {lens}\n"
        f"- **Visual evidence (simple stats):** brightness={brightness:.2f}, contrast={contrast:.2f}\n"
        f"- **Atmosphere:** {mood}, tension={tension}\n"
        f"- **Themes (heuristic):** perception vs. meaning, structure vs. freedom, the ethics of interpretation\n"
        f"- **Thesis:** *This image invites a {lens.lower()} reading by turning visual atmosphere into a claim about meaning.*"
        f"{prompt_part}"
    )


# ----------------------------
# Ollama streaming call
# ----------------------------
def stream_ollama_chat(
    endpoint: str,
    model: str,
    prompt: str,
    image_b64: str,
    timeout_s: int = 120,
) -> Generator[str, None, None]:
    """
    Streams NDJSON from Ollama /api/chat and yields incremental text chunks.
    """
    payload = {
        "model": model,
        "stream": True,
        "messages": [
            {
                "role": "user",
                "content": prompt,
                "images": [image_b64],
            }
        ],
    }

    with requests.post(endpoint, json=payload, stream=True, timeout=timeout_s) as r:
        r.raise_for_status()
        for line in r.iter_lines(decode_unicode=True):
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError:
                continue

            if isinstance(obj, dict) and obj.get("error"):
                raise RuntimeError(obj["error"])

            msg = (obj.get("message") or {}).get("content")
            if msg:
                yield msg


# ----------------------------
# Session state
# ----------------------------
if "output" not in st.session_state:
    st.session_state.output = ""
if "last_lens" not in st.session_state:
    st.session_state.last_lens = "General philosophical analysis"


# ----------------------------
# Layout (2 columns)
# ----------------------------
left, right = st.columns([1, 1.6], gap="large")

with left:
    st.markdown('<div class="pv-card" style="position:relative; z-index:1;">', unsafe_allow_html=True)
    st.markdown('<div class="pv-label">Upload Image</div>', unsafe_allow_html=True)

    uploaded = st.file_uploader(" ", type=["png", "jpg", "jpeg", "webp"], label_visibility="collapsed")

    if uploaded:
        img = Image.open(uploaded)
        img = resize_image(img, 1024)
        st.image(img, caption="Input image (resized locally)", use_container_width=True)
    else:
        img = None
        st.markdown('<div class="pv-hint">Tip: Try a photo, artwork, screenshot, or poster.</div>', unsafe_allow_html=True)

    st.markdown('<div class="pv-divider"></div>', unsafe_allow_html=True)

    st.markdown('<div class="pv-label">Philosophical Lens</div>', unsafe_allow_html=True)
    lens_name = st.selectbox(
        " ",
        list(LENSES.keys()),
        index=list(LENSES.keys()).index(st.session_state.last_lens),
        label_visibility="collapsed",
    )
    st.session_state.last_lens = lens_name

    st.markdown('<div class="pv-label" style="margin-top:10px;">Optional Prompt</div>', unsafe_allow_html=True)
    user_prompt = st.text_area(
        " ",
        placeholder="e.g., Analyze this image through the lens of existentialism vs. pragmatism.",
        label_visibility="collapsed",
        height=110,
    )

    st.markdown('<div class="pv-divider"></div>', unsafe_allow_html=True)

    st.markdown('<div class="pv-label">Ollama Connection</div>', unsafe_allow_html=True)
    # For Streamlit Cloud, you must provide a reachable endpoint.
    endpoint = st.text_input("Ollama /api/chat endpoint", value=st.secrets.get("OLLAMA_ENDPOINT", "https://unspotlighted-tubercularly-shawnee.ngrok-free.dev/api/chat"))
    model = st.text_input("Model", value=st.secrets.get("OLLAMA_MODEL", "gemma3"))

    st.markdown(
        '<div class="pv-small">For Streamlit Cloud: set a public endpoint (VPS/tunnel) or run locally.</div>',
        unsafe_allow_html=True
    )

    # Buttons side-by-side
    c1, c2 = st.columns(2, gap="small")
    with c1:
        analyze_clicked = st.button("Analyze", use_container_width=True)
    with c2:
        clear_clicked = st.button("Clear Output", use_container_width=True)

    st.markdown("</div>", unsafe_allow_html=True)

with right:
    st.markdown('<div class="pv-card" style="position:relative; z-index:1;">', unsafe_allow_html=True)
    st.markdown('<div class="pv-label">Model Response</div>', unsafe_allow_html=True)

    out_box = st.empty()

    # Clear output
    if clear_clicked:
        st.session_state.output = ""
        out_box.markdown("*Output cleared. Ready.*")

    # Analyze
    if analyze_clicked:
        if img is None:
            out_box.markdown("**Please upload an image first.**")
        else:
            # Build final prompt
            lens = LENSES[lens_name]
            final_prompt = (
                f"{lens.instruction}\n\n"
                f"Add clear headings. Use **bold** for key claims and *italic* for the final thesis.\n"
            )
            if user_prompt.strip():
                final_prompt += f"\nUser question: {user_prompt.strip()}\n"

            # Convert image -> base64
            img_b64 = image_to_base64_jpeg(img)

            st.session_state.output = ""
            placeholder = st.empty()

            try:
                with st.spinner("Thinking… (streaming from Ollama)"):
                    for chunk in stream_ollama_chat(endpoint, model, final_prompt, img_b64):
                        st.session_state.output += chunk
                        # Streamlit Markdown: preserve newlines by converting to Markdown line breaks
                        placeholder.markdown(st.session_state.output.replace("\n", "  \n"))
                out_box = placeholder
            except Exception as e:
                # Fallback demo mode so public page still works even if Ollama is not reachable
                fallback = demo_fallback_analysis(lens_name, user_prompt, img)
                placeholder.markdown(fallback)
                st.info(
                    "Ollama endpoint not reachable from this environment. "
                    "The app displayed a local demo fallback. "
                    "To use real Gemma3 analysis, provide a reachable Ollama endpoint.",
                    icon="ℹ️",
                )

    # If nothing yet, show current session output
    if not analyze_clicked and not clear_clicked:
        if st.session_state.output.strip():
            out_box.markdown(st.session_state.output.replace("\n", "  \n"))
        else:
            out_box.markdown("*Awaiting image…*")

    st.markdown("</div>", unsafe_allow_html=True)

# ----------------------------
# Helpful deployment notes (in-app)
# ----------------------------
with st.expander("Deployment notes (Streamlit Cloud + Ollama)", expanded=False):
    st.markdown(
        """
**Streamlit Cloud cannot run `ollama serve` inside its container**, so you must:

- Run Ollama **somewhere reachable** (VPS or a tunnel to your local machine), then set:
  - `Ollama /api/chat endpoint` = `https://YOUR_HOST/api/chat`
  - `Model` = `gemma3`

**Local testing**:
1) `ollama serve`  
2) `ollama pull gemma3`  
3) `streamlit run app.py`  
4) Use endpoint `http://localhost:11434/api/chat`

**Tip:** On Streamlit Cloud, you can set secrets:
- `OLLAMA_ENDPOINT`
- `OLLAMA_MODEL`
in the app settings (Secrets).
        """
    )
