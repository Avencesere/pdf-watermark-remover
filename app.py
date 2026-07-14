import streamlit as st
import pikepdf
import re
import io
import zipfile

st.set_page_config(
    page_title="PDF Watermark Remover",
    page_icon="🧹",
    layout="centered"
)

st.markdown("""
<style>
    .stApp { background-color: #0e1117; }
    h1 { color: #7c6af7 !important; }
    .info-box {
        background: rgba(124,106,247,0.1);
        border: 1px solid #7c6af7;
        border-radius: 10px;
        padding: 16px;
        margin: 10px 0;
    }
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
    logs = []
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
                    to_remove.append(key)
                    removed += 1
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
        logs.append(f"✅ Watermarks removed: {removed} | Real images kept: {kept}")
        out = io.BytesIO(); pdf.save(out)
        return out.getvalue(), logs, True
    except Exception as e:
        logs.append(f"❌ Error: {e}"); return None, logs, False


def remove_aggressive(pdf_bytes):
    logs = []
    try:
        pdf = pikepdf.open(io.BytesIO(pdf_bytes))
        for i, page in enumerate(pdf.pages):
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
        logs.append(f"✅ All images removed from {len(pdf.pages)} pages")
        out = io.BytesIO(); pdf.save(out)
        return out.getvalue(), logs, True
    except Exception as e:
        logs.append(f"❌ {e}"); return None, logs, False


def remove_text(pdf_bytes, keywords):
    logs = []
    try:
        pdf = pikepdf.open(io.BytesIO(pdf_bytes))
        count = 0
        for i, page in enumerate(pdf.pages):
            try:
                c = page.get("/Contents")
                if not c: continue
                raw = c.read_bytes().decode('latin-1', errors='ignore')
                orig = raw
                for kw in keywords:
                    raw = re.sub(r'\(' + re.escape(kw) + r'[^)]*\)\s*Tj', '() Tj', raw, flags=re.IGNORECASE)
                if raw != orig:
                    page.Contents = pikepdf.Stream(pdf, raw.encode('latin-1', errors='ignore'))
                    count += 1
            except: pass
        logs.append(f"✅ {count} page(s) cleaned!")
        out = io.BytesIO(); pdf.save(out)
        return out.getvalue(), logs, True
    except Exception as e:
        logs.append(f"❌ {e}"); return None, logs, False


# ══════════════════════════════════════════════════════════════
#  UI
# ══════════════════════════════════════════════════════════════

st.title("🧹 PDF Watermark Remover")
st.markdown("**Multiple PDFs ek saath upload karo → Watermark hatao → ZIP download karo!**")
st.markdown("---")

# ── MULTIPLE FILE UPLOAD ──────────────────────────────────────
uploaded_files = st.file_uploader(
    "📄 PDF files upload karo (ek ya multiple)",
    type=["pdf"],
    accept_multiple_files=True  # ← YAHI HAI MAGIC LINE!
)

if uploaded_files:
    st.success(f"✅ **{len(uploaded_files)} file(s)** selected!")

    # File list dikhao
    with st.expander(f"📋 Files ({len(uploaded_files)})", expanded=True):
        for f in uploaded_files:
            st.text(f"  📄 {f.name}  ({f.size // 1024} KB)")

    st.markdown("---")

    # Mode
    st.subheader("⚙️ Mode Chuno")
    mode = st.radio(
        "Watermark type:",
        options=["🧠 Smart (Recommended)", "⚡ Aggressive (Saari images hatao)", "📝 Text Keyword"],
    )

    keywords = []
    if "Text" in mode:
        kw_input = st.text_input("Keywords (comma separated):", value="DRAFT,CONFIDENTIAL,SAMPLE,COPY")
        keywords = [k.strip() for k in kw_input.split(",") if k.strip()]

    if "Smart" in mode:
        st.info("🧠 Watermark hatata hai, real logos rakhta hai!")
    elif "Aggressive" in mode:
        st.warning("⚠️ Saari images hata deta hai — logo bhi jayega!")
    else:
        st.info("📝 Sirf text watermarks hatata hai.")

    st.markdown("---")

    # Process button
    if st.button("🚀 Watermark Hatao!", type="primary", use_container_width=True):

        results = []
        progress = st.progress(0)
        status = st.empty()

        for i, file in enumerate(uploaded_files):
            status.text(f"⏳ Processing: {file.name} ({i+1}/{len(uploaded_files)})")
            pdf_bytes = file.read()

            if "Smart" in mode:
                result, logs, ok = remove_smart(pdf_bytes)
            elif "Aggressive" in mode:
                result, logs, ok = remove_aggressive(pdf_bytes)
            else:
                result, logs, ok = remove_text(pdf_bytes, keywords)

            results.append({
                "name": file.name,
                "clean_name": file.name.replace(".pdf", "_clean.pdf"),
                "data": result,
                "ok": ok,
                "logs": logs
            })
            progress.progress((i + 1) / len(uploaded_files))

        status.text("✅ Sab ho gaya!")

        # Results dikhao
        st.markdown("---")
        st.subheader("📊 Results")

        success_count = sum(1 for r in results if r["ok"])
        st.success(f"🎉 **{success_count}/{len(results)} files** successfully processed!")

        # Individual downloads + status
        for r in results:
            col1, col2 = st.columns([3, 1])
            with col1:
                icon = "✅" if r["ok"] else "❌"
                st.text(f"{icon} {r['name']}")
            with col2:
                if r["ok"] and r["data"]:
                    st.download_button(
                        label="⬇️ Download",
                        data=r["data"],
                        file_name=r["clean_name"],
                        mime="application/pdf",
                        key=f"dl_{r['name']}"
                    )

        # ZIP download (agar multiple files hain)
        if len(uploaded_files) > 1:
            st.markdown("---")
            st.subheader("📦 Sabhi Files Ek Saath Download Karo")

            zip_buffer = io.BytesIO()
            with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
                for r in results:
                    if r["ok"] and r["data"]:
                        zf.writestr(r["clean_name"], r["data"])

            st.download_button(
                label="📦 Download All as ZIP",
                data=zip_buffer.getvalue(),
                file_name="cleaned_pdfs.zip",
                mime="application/zip",
                use_container_width=True,
                type="primary"
            )

else:
    st.markdown("""
    <div class="info-box">
    <h4>📌 Kaise Use Karein:</h4>
    <ol>
        <li>Upar <b>ek ya multiple PDF files</b> upload karo</li>
        <li>Mode chuno (Smart recommended)</li>
        <li>🚀 Button dabaao</li>
        <li>Individual ya ZIP mein sabhi download karo!</li>
    </ol>
    <br>
    <b>✅ Features:</b><br>
    • Multiple files ek saath process<br>
    • Smart mode — logo safe rehta hai<br>
    • ZIP mein sabhi files download<br>
    • lawyerpanel.org, DRAFT, CONFIDENTIAL etc. sab handle
    </div>
    """, unsafe_allow_html=True)

    st.caption("⚠️ Sirf apne documents ya jinke aap owner ho unpe use karein.")
