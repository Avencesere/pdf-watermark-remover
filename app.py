import streamlit as st
import pikepdf
import re
import io
import zipfile

st.set_page_config(
    page_title="ClearMark — PDF Watermark Remover",
    page_icon="✨",
    layout="centered"
)

# ── Theme Toggle ──────────────────────────────────────────────
if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = True

dark = st.session_state.dark_mode

# ── CSS ───────────────────────────────────────────────────────
if dark:
    BG       = "#0a0a0f"
    SURFACE  = "#111118"
    CARD     = "#16161f"
    BORDER   = "#2a2a3a"
    TEXT     = "#e8e8f0"
    MUTED    = "#666680"
    ACCENT   = "#7c6af7"
    ACCENT2  = "#00f5a0"
    SUCCESS  = "#4caf50"
    WARNING  = "#ff9800"
    DANGER   = "#ff4757"
else:
    BG       = "#f5f5fa"
    SURFACE  = "#ffffff"
    CARD     = "#f0f0f8"
    BORDER   = "#d0d0e0"
    TEXT     = "#1a1a2e"
    MUTED    = "#888899"
    ACCENT   = "#5b4de0"
    ACCENT2  = "#00a870"
    SUCCESS  = "#2e7d32"
    WARNING  = "#e65100"
    DANGER   = "#c62828"

st.markdown(f"""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Space+Mono:wght@400;700&display=swap');

  html, body, [class*="css"] {{
    font-family: 'Inter', sans-serif !important;
  }}

  .stApp {{
    background: {BG} !important;
  }}

  /* Hide streamlit branding */
  #MainMenu, footer, header {{ visibility: hidden; }}
  .block-container {{ padding-top: 2rem !important; max-width: 760px; }}

  /* Cards */
  .pro-card {{
    background: {CARD};
    border: 1px solid {BORDER};
    border-radius: 16px;
    padding: 24px;
    margin-bottom: 16px;
  }}

  /* Hero */
  .hero {{
    text-align: center;
    padding: 40px 20px 32px;
  }}
  .hero-badge {{
    display: inline-block;
    background: linear-gradient(135deg, {ACCENT}22, {ACCENT2}22);
    border: 1px solid {ACCENT}44;
    border-radius: 99px;
    padding: 4px 14px;
    font-size: 12px;
    font-weight: 600;
    color: {ACCENT};
    letter-spacing: 1px;
    text-transform: uppercase;
    margin-bottom: 16px;
    font-family: 'Space Mono', monospace;
  }}
  .hero-title {{
    font-size: 42px;
    font-weight: 800;
    color: {TEXT};
    margin: 0 0 10px;
    line-height: 1.15;
  }}
  .hero-title span {{
    background: linear-gradient(135deg, {ACCENT}, {ACCENT2});
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
  }}
  .hero-sub {{
    color: {MUTED};
    font-size: 16px;
    margin: 0;
  }}

  /* Stats bar */
  .stats-bar {{
    display: flex;
    justify-content: center;
    gap: 32px;
    padding: 16px;
    margin: 16px 0;
  }}
  .stat {{
    text-align: center;
  }}
  .stat-num {{
    font-size: 22px;
    font-weight: 800;
    color: {ACCENT};
    font-family: 'Space Mono', monospace;
  }}
  .stat-label {{
    font-size: 11px;
    color: {MUTED};
    text-transform: uppercase;
    letter-spacing: 1px;
  }}

  /* Section label */
  .section-label {{
    font-size: 11px;
    font-weight: 700;
    color: {MUTED};
    text-transform: uppercase;
    letter-spacing: 2px;
    margin-bottom: 10px;
    font-family: 'Space Mono', monospace;
  }}

  /* Mode cards */
  .mode-grid {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 10px;
    margin-bottom: 16px;
  }}
  .mode-card {{
    background: {SURFACE};
    border: 1.5px solid {BORDER};
    border-radius: 12px;
    padding: 14px 12px;
    text-align: center;
    cursor: pointer;
  }}
  .mode-card.active {{
    border-color: {ACCENT};
    background: {ACCENT}11;
  }}
  .mode-icon {{ font-size: 24px; margin-bottom: 6px; }}
  .mode-name {{ font-size: 13px; font-weight: 700; color: {TEXT}; }}
  .mode-desc {{ font-size: 11px; color: {MUTED}; margin-top: 2px; }}

  /* File item */
  .file-item {{
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 10px 14px;
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 10px;
    margin-bottom: 8px;
  }}
  .file-dot {{
    width: 8px; height: 8px;
    background: {ACCENT2};
    border-radius: 50%;
    flex-shrink: 0;
  }}
  .file-name {{ font-size: 13px; font-weight: 600; color: {TEXT}; flex: 1; }}
  .file-size {{ font-size: 11px; color: {MUTED}; font-family: 'Space Mono', monospace; }}

  /* Result row */
  .result-row {{
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 14px;
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 10px;
    margin-bottom: 8px;
  }}
  .result-ok {{ color: {SUCCESS}; font-size: 16px; }}
  .result-fail {{ color: {DANGER}; font-size: 16px; }}
  .result-name {{ font-size: 13px; font-weight: 600; color: {TEXT}; flex: 1; }}

  /* Divider */
  .divider {{
    height: 1px;
    background: {BORDER};
    margin: 20px 0;
  }}

  /* Theme toggle */
  .theme-btn {{
    position: fixed;
    top: 16px;
    right: 16px;
    z-index: 999;
  }}

  /* Upload area override */
  [data-testid="stFileUploader"] {{
    background: {CARD} !important;
    border: 2px dashed {BORDER} !important;
    border-radius: 16px !important;
    padding: 8px !important;
  }}

  /* Buttons */
  .stButton > button {{
    background: linear-gradient(135deg, {ACCENT}, #6a5acd) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    font-weight: 700 !important;
    font-size: 15px !important;
    padding: 12px 24px !important;
    font-family: 'Inter', sans-serif !important;
    transition: all 0.2s !important;
  }}
  .stButton > button:hover {{
    transform: translateY(-1px) !important;
    box-shadow: 0 8px 24px {ACCENT}44 !important;
  }}

  /* Download button */
  .stDownloadButton > button {{
    background: {SURFACE} !important;
    color: {ACCENT} !important;
    border: 1.5px solid {ACCENT} !important;
    border-radius: 8px !important;
    font-size: 12px !important;
    font-weight: 700 !important;
    padding: 6px 14px !important;
  }}

  /* Radio */
  .stRadio > div {{ gap: 8px !important; }}
  .stRadio label {{ color: {TEXT} !important; }}

  /* Progress */
  .stProgress > div > div {{
    background: linear-gradient(90deg, {ACCENT}, {ACCENT2}) !important;
    border-radius: 99px !important;
  }}

  /* Info/warning */
  .stInfo {{ background: {ACCENT}11 !important; border-color: {ACCENT}44 !important; color: {TEXT} !important; }}
  .stWarning {{ background: {WARNING}11 !important; border-color: {WARNING}44 !important; }}
  .stSuccess {{ background: {SUCCESS}11 !important; border-color: {SUCCESS}44 !important; }}
</style>
""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════
#  SMART DETECTOR
# ══════════════════════════════════════════════════════════════

class SmartDetector:
    @staticmethod
    def is_watermark(xobj, page, page_idx, all_pages):
        try:
            if "/Image" not in str(xobj.get("/Subtype", "")):
                return False
            s = (SmartDetector._coverage(xobj, page) +
                 SmartDetector._transparency(xobj) +
                 SmartDetector._repeat(xobj, page_idx, all_pages) +
                 SmartDetector._opacity(page))
            return s >= 4
        except:
            return False

    @staticmethod
    def _coverage(xobj, page):
        try:
            w = int(xobj.get("/Width", 0))
            h = int(xobj.get("/Height", 0))
            if not w or not h: return 0
            mb = page.get("/MediaBox", [0, 0, 595, 842])
            pw = float(mb[2]) - float(mb[0])
            ph = float(mb[3]) - float(mb[1])
            if not pw or not ph: return 0
            match = abs((w/h) - (pw/ph)) < 0.35
            if w > 1000 and h > 1000 and match: return 4
            if w > 500  and h > 500  and match: return 2
            if match: return 1
            return 0
        except: return 0

    @staticmethod
    def _transparency(xobj):
        try:
            s = 3 if "/SMask" in xobj else 0
            if "Gray" in str(xobj.get("/ColorSpace", "")): s += 1
            return min(s, 3)
        except: return 0

    @staticmethod
    def _repeat(xobj, page_idx, all_pages):
        try:
            if len(all_pages) <= 1: return 0
            cur = len(xobj.read_bytes())
            matches = 0
            for i, pg in enumerate(all_pages[:4]):
                if i == page_idx: continue
                if "/Resources" not in pg: continue
                res = pg.Resources
                if "/XObject" not in res: continue
                for k in res.XObject.keys():
                    try:
                        if abs(cur - len(res.XObject[k].read_bytes())) < 100:
                            matches += 1; break
                    except: pass
            return 2 if matches >= 2 else (1 if matches else 0)
        except: return 0

    @staticmethod
    def _opacity(page):
        try:
            c = page.get("/Contents")
            if not c: return 0
            raw = c.read_bytes().decode('latin-1', errors='ignore')
            for op in re.findall(r'([\d.]+)\s+ca\b', raw):
                if float(op) < 0.5: return 1
            return 0
        except: return 0


# ══════════════════════════════════════════════════════════════
#  REMOVER FUNCTIONS
# ══════════════════════════════════════════════════════════════

def remove_smart(pdf_bytes):
    try:
        pdf = pikepdf.open(io.BytesIO(pdf_bytes))
        pages = list(pdf.pages)
        removed = kept = 0
        for idx, page in enumerate(pages):
            if "/Resources" not in page: continue
            res = page.Resources
            if "/XObject" not in res: continue
            to_remove = []
            for key in list(res.XObject.keys()):
                if SmartDetector.is_watermark(res.XObject[key], page, idx, pages):
                    to_remove.append(key); removed += 1
                else:
                    kept += 1
            for key in to_remove:
                try: del res.XObject[key]
                except: pass
            if to_remove:
                try:
                    c = page.get("/Contents")
                    if c:
                        raw = c.read_bytes().decode('latin-1', errors='ignore')
                        orig = raw
                        for key in to_remove:
                            kn = str(key).lstrip('/')
                            raw = re.sub(r'q\s*[\d\s.\-]+cm\s*/' + re.escape(kn) + r'\s+Do\s*Q\s*', '', raw)
                            raw = re.sub(r'/' + re.escape(kn) + r'\s+Do\b', '', raw)
                        if raw != orig:
                            page.Contents = pikepdf.Stream(pdf, raw.encode('latin-1', errors='ignore'))
                except: pass
        out = io.BytesIO(); pdf.save(out)
        return out.getvalue(), removed, kept, True
    except Exception as e:
        return None, 0, 0, False


def remove_aggressive(pdf_bytes):
    try:
        pdf = pikepdf.open(io.BytesIO(pdf_bytes))
        for page in pdf.pages:
            if "/Resources" in page:
                res = page.Resources
                if "/XObject" in res:
                    for k in list(res.XObject.keys()):
                        try: del res.XObject[k]
                        except: pass
            try:
                c = page.get("/Contents")
                if c:
                    raw = c.read_bytes().decode('latin-1', errors='ignore')
                    raw = re.sub(r'q\s*[\d\s.\-]+cm\s*/\w+\s+Do\s*Q\s*', '', raw)
                    page.Contents = pikepdf.Stream(pdf, raw.encode('latin-1', errors='ignore'))
            except: pass
        out = io.BytesIO(); pdf.save(out)
        return out.getvalue(), True
    except:
        return None, False


def remove_text(pdf_bytes, keywords):
    try:
        pdf = pikepdf.open(io.BytesIO(pdf_bytes))
        for page in pdf.pages:
            try:
                c = page.get("/Contents")
                if not c: continue
                raw = c.read_bytes().decode('latin-1', errors='ignore')
                orig = raw
                for kw in keywords:
                    raw = re.sub(r'\(' + re.escape(kw) + r'[^)]*\)\s*Tj', '() Tj', raw, flags=re.IGNORECASE)
                if raw != orig:
                    page.Contents = pikepdf.Stream(pdf, raw.encode('latin-1', errors='ignore'))
            except: pass
        out = io.BytesIO(); pdf.save(out)
        return out.getvalue(), True
    except:
        return None, False


# ══════════════════════════════════════════════════════════════
#  UI
# ══════════════════════════════════════════════════════════════

# Theme toggle
col_t1, col_t2 = st.columns([6, 1])
with col_t2:
    theme_icon = "☀️" if dark else "🌙"
    if st.button(theme_icon, help="Toggle theme"):
        st.session_state.dark_mode = not st.session_state.dark_mode
        st.rerun()

# Hero
st.markdown(f"""
<div class="hero">
  <div class="hero-badge">✨ AI Powered</div>
  <h1 class="hero-title">Remove <span>Watermarks</span><br>Instantly</h1>
  <p class="hero-sub">Upload your PDFs — clean versions ready in seconds.</p>
</div>
""", unsafe_allow_html=True)

# Stats
st.markdown(f"""
<div class="stats-bar">
  <div class="stat"><div class="stat-num">200MB</div><div class="stat-label">Max file size</div></div>
  <div class="stat"><div class="stat-num">∞</div><div class="stat-label">Files at once</div></div>
  <div class="stat"><div class="stat-num">100%</div><div class="stat-label">Free</div></div>
</div>
<div class="divider"></div>
""", unsafe_allow_html=True)

# Upload
st.markdown('<div class="section-label">Upload Files</div>', unsafe_allow_html=True)
uploaded_files = st.file_uploader(
    "Drop PDFs here or click to browse",
    type=["pdf"],
    accept_multiple_files=True,
    label_visibility="collapsed"
)

if uploaded_files:
    # File list
    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
    st.markdown(f'<div class="section-label">{len(uploaded_files)} File{"s" if len(uploaded_files)>1 else ""} Selected</div>', unsafe_allow_html=True)

    for f in uploaded_files:
        size = f"{f.size // 1024} KB" if f.size < 1024*1024 else f"{f.size // (1024*1024):.1f} MB"
        st.markdown(f"""
        <div class="file-item">
          <div class="file-dot"></div>
          <span class="file-name">{f.name}</span>
          <span class="file-size">{size}</span>
        </div>
        """, unsafe_allow_html=True)

    # Mode
    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
    st.markdown('<div class="section-label">Removal Mode</div>', unsafe_allow_html=True)

    mode = st.radio(
        "mode",
        options=["🧠  Smart — Keeps logos & real images", "⚡  Aggressive — Removes all images", "📝  Text Only — Removes text watermarks"],
        label_visibility="collapsed"
    )

    if "Text" in mode:
        kw_input = st.text_input(
            "Keywords to remove (comma separated)",
            value="DRAFT, CONFIDENTIAL, SAMPLE, COPY",
            placeholder="DRAFT, CONFIDENTIAL, SAMPLE..."
        )
        keywords = [k.strip() for k in kw_input.split(",") if k.strip()]
    else:
        keywords = []

    # Mode info
    if "Smart" in mode:
        st.info("**Smart mode** detects watermarks using AI scoring — page-covering, transparent, and repeated images are removed. Logos and real content stay intact.")
    elif "Aggressive" in mode:
        st.warning("**Aggressive mode** removes ALL image objects from the PDF. Use only if Smart mode doesn't work.")
    else:
        st.info("**Text mode** scans content streams for matching keywords and blanks them out.")

    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)

    # Process
    if st.button("✨  Remove Watermarks", use_container_width=True):
        results = []
        prog = st.progress(0)
        status = st.empty()

        for i, file in enumerate(uploaded_files):
            status.markdown(f'<p style="color:{MUTED}; font-size:13px;">Processing {file.name}... ({i+1}/{len(uploaded_files)})</p>', unsafe_allow_html=True)
            pdf_bytes = file.read()

            if "Smart" in mode:
                data, removed, kept, ok = remove_smart(pdf_bytes)
                note = f"{removed} watermark(s) removed, {kept} image(s) kept"
            elif "Aggressive" in mode:
                data, ok = remove_aggressive(pdf_bytes)
                note = "All images removed"
                removed = 0
            else:
                data, ok = remove_text(pdf_bytes, keywords)
                note = "Text watermarks processed"
                removed = 0

            results.append({
                "name": file.name,
                "clean": file.name.replace(".pdf", "_clean.pdf"),
                "data": data,
                "ok": ok,
                "note": note
            })
            prog.progress((i+1) / len(uploaded_files))

        status.empty()
        prog.empty()

        # Results
        st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
        ok_count = sum(1 for r in results if r["ok"])
        st.success(f"**{ok_count} of {len(results)} file{'s' if len(results)>1 else ''} processed successfully**")

        for r in results:
            c1, c2 = st.columns([4, 1])
            with c1:
                icon = "✅" if r["ok"] else "❌"
                st.markdown(f"""
                <div class="result-row">
                  <span>{"✅" if r["ok"] else "❌"}</span>
                  <span class="result-name">{r["name"]}</span>
                  <span style="font-size:11px;color:{MUTED};">{r["note"]}</span>
                </div>
                """, unsafe_allow_html=True)
            with c2:
                if r["ok"] and r["data"]:
                    st.download_button(
                        "⬇ Download",
                        data=r["data"],
                        file_name=r["clean"],
                        mime="application/pdf",
                        key=f"dl_{r['name']}"
                    )

        # ZIP
        if len(uploaded_files) > 1 and ok_count > 0:
            st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
            st.markdown('<div class="section-label">Bulk Download</div>', unsafe_allow_html=True)
            zip_buf = io.BytesIO()
            with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
                for r in results:
                    if r["ok"] and r["data"]:
                        zf.writestr(r["clean"], r["data"])
            st.download_button(
                "📦  Download All as ZIP",
                data=zip_buf.getvalue(),
                file_name="cleaned_pdfs.zip",
                mime="application/zip",
                use_container_width=True
            )

else:
    # Empty state features grid
    st.markdown('<div class="divider"></div>', unsafe_allow_html=True)
    st.markdown('<div class="section-label">Features</div>', unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(f"""<div class="pro-card" style="text-align:center;">
          <div style="font-size:28px;margin-bottom:8px;">🧠</div>
          <div style="font-weight:700;color:{TEXT};margin-bottom:4px;">Smart Detection</div>
          <div style="font-size:12px;color:{MUTED};">AI distinguishes watermarks from real content</div>
        </div>""", unsafe_allow_html=True)
    with c2:
        st.markdown(f"""<div class="pro-card" style="text-align:center;">
          <div style="font-size:28px;margin-bottom:8px;">📦</div>
          <div style="font-weight:700;color:{TEXT};margin-bottom:4px;">Bulk Processing</div>
          <div style="font-size:12px;color:{MUTED};">Process unlimited PDFs at once, download as ZIP</div>
        </div>""", unsafe_allow_html=True)
    with c3:
        st.markdown(f"""<div class="pro-card" style="text-align:center;">
          <div style="font-size:28px;margin-bottom:8px;">🔒</div>
          <div style="font-weight:700;color:{TEXT};margin-bottom:4px;">Private & Secure</div>
          <div style="font-size:12px;color:{MUTED};">Files processed in memory, never stored</div>
        </div>""", unsafe_allow_html=True)

st.markdown(f'<p style="text-align:center;color:{MUTED};font-size:11px;margin-top:40px;">ClearMark • Use only on documents you own</p>', unsafe_allow_html=True)
