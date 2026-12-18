import html
import os
import tempfile

import streamlit as st

from database import (
    create_database,
    get_memory_stats,
    get_recent_memories,
    search_memory,
)
from detector import process_video

st.set_page_config(
    page_title="Where Did I Keep It? — AI Visual Memory Assistant",
    page_icon=":material/visibility:",
    layout="wide",
)

create_database()

st.session_state.setdefault("search_query_input", "")
st.session_state.setdefault("active_search_query", "")
st.session_state.setdefault("latest_video", None)
st.session_state.setdefault("scroll_target", None)

st.html(
    """
    <style>
    :root {
        --bg-lavender: #F7F5FF;
        --primary-violet: #8064D8;
        --primary-violet-dark: #684BC4;
        --secondary-purple: #E8DFFF;
        --card-white: #FFFFFF;
        --ink-dark: #1F1B2E;
        --ink-muted: #5E5873;
        --shadow-soft: 0 12px 32px rgba(128, 100, 216, 0.09);
        --shadow-hover: 0 18px 40px rgba(128, 100, 216, 0.16);
    }

    html {
        scroll-behavior: smooth;
    }

    [data-testid="stAppViewContainer"] {
        background:
            radial-gradient(circle at 12% 8%, rgba(232, 223, 255, 0.75) 0%, rgba(247, 245, 255, 0) 42%),
            radial-gradient(circle at 88% 14%, rgba(128, 100, 216, 0.10) 0%, rgba(247, 245, 255, 0) 38%),
            #F7F5FF;
    }

    [data-testid="stHeader"] {
        background: rgba(247, 245, 255, 0.75);
        backdrop-filter: blur(10px);
    }

    .main .block-container {
        max-width: 1180px;
        padding-top: 1.25rem;
        padding-bottom: 3.5rem;
    }

    @keyframes fadeInUp {
        from {
            opacity: 0;
            transform: translateY(14px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }

    @keyframes floatSlow {
        0%, 100% {
            transform: translateY(0px);
        }
        50% {
            transform: translateY(-7px);
        }
    }

    @keyframes pulseGlow {
        0%, 100% {
            box-shadow: 0 0 0 0 rgba(128, 100, 216, 0.28);
        }
        50% {
            box-shadow: 0 0 0 10px rgba(128, 100, 216, 0);
        }
    }

    .saas-nav {
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0.75rem 1.25rem;
        background: rgba(255, 255, 255, 0.85);
        backdrop-filter: blur(12px);
        border: 1px solid #E8DFFF;
        border-radius: 999px;
        box-shadow: 0 6px 20px rgba(128, 100, 216, 0.06);
        margin-bottom: 2rem;
        animation: fadeInUp 0.5s ease-out;
    }

    .saas-brand {
        display: flex;
        align-items: center;
        gap: 0.65rem;
        font-weight: 800;
        font-size: 1.05rem;
        color: #1F1B2E;
        letter-spacing: -0.02em;
    }

    .saas-brand-icon {
        width: 34px;
        height: 34px;
        border-radius: 10px;
        background: linear-gradient(135deg, #8064D8 0%, #A48CEB 100%);
        color: #FFFFFF;
        display: inline-flex;
        align-items: center;
        justify-content: center;
        font-size: 1rem;
        box-shadow: 0 6px 14px rgba(128, 100, 216, 0.28);
    }

    .saas-nav-links {
        display: flex;
        align-items: center;
        gap: 1.25rem;
        font-size: 0.9rem;
        font-weight: 600;
    }

    .saas-nav-links a {
        color: #5E5873;
        text-decoration: none;
        transition: color 0.2s ease;
    }

    .saas-nav-links a:hover {
        color: #8064D8;
    }

    .saas-pill {
        background: #E8DFFF;
        color: #5B3FC2;
        padding: 0.35rem 0.85rem;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 700;
        letter-spacing: 0.02em;
    }

    .hero-badge {
        display: inline-flex;
        align-items: center;
        gap: 0.45rem;
        background: #E8DFFF;
        color: #5B3FC2;
        padding: 0.4rem 0.9rem;
        border-radius: 999px;
        font-size: 0.82rem;
        font-weight: 700;
        margin-bottom: 1rem;
        animation: fadeInUp 0.55s ease-out;
    }

    .hero-title {
        font-size: clamp(2.1rem, 4vw, 3.25rem);
        font-weight: 800;
        line-height: 1.12;
        letter-spacing: -0.03em;
        color: #1F1B2E;
        margin: 0 0 1rem 0;
        animation: fadeInUp 0.65s ease-out;
    }

    .hero-title span {
        background: linear-gradient(135deg, #8064D8 0%, #5B3FC2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    .hero-subtitle {
        font-size: 1.08rem;
        line-height: 1.65;
        color: #5E5873;
        margin: 0 0 1.5rem 0;
        max-width: 540px;
        animation: fadeInUp 0.75s ease-out;
    }

    .hero-visual {
        position: relative;
        background: linear-gradient(145deg, #FFFFFF 0%, #EFEAFF 100%);
        border: 1px solid #E8DFFF;
        border-radius: 26px;
        padding: 2rem 1.5rem;
        min-height: 340px;
        box-shadow: var(--shadow-soft);
        display: flex;
        align-items: center;
        justify-content: center;
        overflow: hidden;
        animation: fadeInUp 0.75s ease-out;
    }

    .hero-core {
        width: 128px;
        height: 128px;
        border-radius: 32px;
        background: linear-gradient(135deg, #8064D8 0%, #9E85EA 100%);
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        color: #FFFFFF;
        box-shadow: 0 18px 36px rgba(128, 100, 216, 0.30);
        animation: pulseGlow 3s infinite;
        z-index: 2;
        text-align: center;
    }

    .hero-core-label {
        font-size: 0.75rem;
        font-weight: 700;
        opacity: 0.92;
        margin-top: 0.35rem;
        letter-spacing: 0.03em;
    }

    .float-card {
        position: absolute;
        background: rgba(255, 255, 255, 0.96);
        border: 1px solid #E8DFFF;
        border-radius: 16px;
        padding: 0.65rem 0.9rem;
        box-shadow: 0 10px 24px rgba(31, 27, 46, 0.08);
        display: flex;
        align-items: center;
        gap: 0.6rem;
        z-index: 3;
        transition: transform 0.25s ease, box-shadow 0.25s ease;
        animation: floatSlow 4.5s ease-in-out infinite;
    }

    .float-card:hover {
        transform: translateY(-4px) scale(1.02);
        box-shadow: var(--shadow-hover);
    }

    .float-card.laptop { top: 22px; left: 22px; animation-delay: 0s; }
    .float-card.phone { top: 28px; right: 22px; animation-delay: 0.8s; }
    .float-card.bottle { bottom: 24px; left: 26px; animation-delay: 1.4s; }
    .float-card.keys { bottom: 22px; right: 24px; animation-delay: 2.1s; }

    .float-icon {
        width: 34px;
        height: 34px;
        border-radius: 10px;
        background: #F7F5FF;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 1.1rem;
    }

    .float-name {
        font-weight: 700;
        font-size: 0.86rem;
        color: #1F1B2E;
        line-height: 1.2;
    }

    .float-meta {
        font-size: 0.74rem;
        color: #8064D8;
        font-weight: 600;
    }

    .section-header {
        margin-top: 2.75rem;
        margin-bottom: 1.25rem;
        animation: fadeInUp 0.6s ease-out;
    }

    .section-eyebrow {
        display: inline-block;
        font-size: 0.78rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        color: #8064D8;
        margin-bottom: 0.3rem;
    }

    .section-title {
        font-size: 1.75rem;
        font-weight: 800;
        color: #1F1B2E;
        letter-spacing: -0.02em;
        margin: 0 0 0.35rem 0;
    }

    .section-desc {
        color: #5E5873;
        font-size: 0.98rem;
        margin: 0;
    }

    .steps-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 1.25rem;
        margin-bottom: 1rem;
    }

    .saas-card {
        background: #FFFFFF;
        border: 1px solid #E8DFFF;
        border-radius: 20px;
        padding: 1.5rem;
        box-shadow: var(--shadow-soft);
        transition: transform 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease;
        animation: fadeInUp 0.65s ease-out;
    }

    .saas-card:hover {
        transform: translateY(-4px);
        box-shadow: var(--shadow-hover);
        border-color: #CBB7FF;
    }

    .step-num {
        display: inline-block;
        background: #E8DFFF;
        color: #5B3FC2;
        font-weight: 800;
        font-size: 0.78rem;
        padding: 0.3rem 0.7rem;
        border-radius: 999px;
        margin-bottom: 0.85rem;
        letter-spacing: 0.04em;
    }

    .step-title {
        font-size: 1.15rem;
        font-weight: 700;
        color: #1F1B2E;
        margin: 0 0 0.45rem 0;
    }

    .step-body {
        font-size: 0.93rem;
        line-height: 1.55;
        color: #5E5873;
        margin: 0;
    }

    .kpi-grid {
        display: grid;
        grid-template-columns: repeat(3, minmax(0, 1fr));
        gap: 1.25rem;
        margin-bottom: 1.25rem;
    }

    .kpi-label {
        font-size: 0.82rem;
        font-weight: 700;
        color: #5E5873;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 0.4rem;
    }

    .kpi-value {
        font-size: 1.95rem;
        font-weight: 800;
        color: #1F1B2E;
        letter-spacing: -0.02em;
        margin-bottom: 0.25rem;
    }

    .kpi-sub {
        font-size: 0.86rem;
        color: #8064D8;
        font-weight: 600;
    }

    .tag-row {
        display: flex;
        flex-wrap: wrap;
        gap: 0.45rem;
        margin-top: 0.5rem;
    }

    .object-tag {
        background: #F7F5FF;
        border: 1px solid #E8DFFF;
        color: #5B3FC2;
        padding: 0.28rem 0.7rem;
        border-radius: 999px;
        font-size: 0.8rem;
        font-weight: 600;
    }

    .timeline-list {
        display: flex;
        flex-direction: column;
        gap: 0.85rem;
    }

    .timeline-item {
        display: flex;
        align-items: center;
        justify-content: space-between;
        gap: 1rem;
        background: #FFFFFF;
        border: 1px solid #E8DFFF;
        border-radius: 16px;
        padding: 0.95rem 1.25rem;
        box-shadow: 0 6px 18px rgba(128, 100, 216, 0.05);
        transition: transform 0.2s ease, border-color 0.2s ease;
    }

    .timeline-item:hover {
        transform: translateX(4px);
        border-color: #CBB7FF;
    }

    .timeline-left {
        display: flex;
        align-items: center;
        gap: 0.9rem;
    }

    .timeline-dot {
        width: 11px;
        height: 11px;
        border-radius: 999px;
        background: #8064D8;
        box-shadow: 0 0 0 4px #E8DFFF;
        flex-shrink: 0;
    }

    .timeline-title {
        font-weight: 700;
        color: #1F1B2E;
        font-size: 0.96rem;
    }

    .timeline-meta {
        font-size: 0.83rem;
        color: #5E5873;
    }

    .timeline-conf {
        background: #E8DFFF;
        color: #5B3FC2;
        font-weight: 700;
        font-size: 0.78rem;
        padding: 0.28rem 0.65rem;
        border-radius: 999px;
        white-space: nowrap;
    }

    .result-meta-grid {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        gap: 0.85rem;
        margin-top: 0.5rem;
    }

    .result-stat {
        background: #F7F5FF;
        border: 1px solid #E8DFFF;
        border-radius: 14px;
        padding: 0.85rem 1rem;
    }

    .result-stat-label {
        font-size: 0.75rem;
        font-weight: 700;
        color: #5E5873;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 0.25rem;
    }

    .result-stat-val {
        font-size: 1rem;
        font-weight: 700;
        color: #1F1B2E;
    }

    /* Streamlit widget polish */
    .stButton > button {
        border-radius: 12px;
        font-weight: 600;
        transition: transform 0.18s ease, box-shadow 0.18s ease, background-color 0.18s ease;
    }

    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 8px 20px rgba(128, 100, 216, 0.20);
    }

    [data-testid="stFileUploaderDropzone"] {
        background: #FFFFFF;
        border: 2px dashed #CBB7FF;
        border-radius: 18px;
        padding: 1.25rem;
        transition: border-color 0.2s ease, background-color 0.2s ease;
    }

    [data-testid="stFileUploaderDropzone"]:hover {
        border-color: #8064D8;
        background: #FAF8FF;
    }

    .saas-footer {
        margin-top: 3rem;
        padding-top: 1.25rem;
        border-top: 1px solid #E8DFFF;
        text-align: center;
        color: #5E5873;
        font-size: 0.85rem;
    }

    @media (max-width: 860px) {
        .steps-grid, .kpi-grid, .result-meta-grid {
            grid-template-columns: 1fr;
        }
        .saas-nav-links {
            display: none;
        }
        .hero-visual {
            min-height: 300px;
            margin-top: 1rem;
        }
    }
    </style>
    """
)

# TOP NAVIGATION BAR
st.html(
    """
    <nav class="saas-nav" aria-label="Primary navigation">
        <div class="saas-brand">
            <span class="saas-brand-icon">✦</span>
            <span>Where Did I Keep It?</span>
        </div>
        <div class="saas-nav-links">
            <a href="#how-it-works">How it works</a>
            <a href="#upload-section">Upload video</a>
            <a href="#search-section">Search memory</a>
            <a href="#dashboard-section">Dashboard</a>
        </div>
        <span class="saas-pill">YOLOv8s AI Memory</span>
    </nav>
    """
)

# 2. LANDING PAGE HERO SECTION
hero_left, hero_right = st.columns([1.15, 0.95], gap="large", vertical_alignment="center")

with hero_left:
    st.html(
        """
        <div class="hero-badge">✦ Personal AI Visual Memory Assistant</div>
        <h1 class="hero-title">Never Lose Track of <span>Your Things</span> Again.</h1>
        <p class="hero-subtitle">
            Your personal AI memory assistant remembers where you last saw your everyday
            essentials. Just ask, and find them.
        </p>
        """
    )

    with st.container(horizontal=True):
        if st.button(
            "Upload a Video",
            key="hero_upload_btn",
            type="primary",
            icon=":material/upload:",
        ):
            st.session_state["scroll_target"] = "upload-section"

        if st.button(
            "Explore My Memories",
            key="hero_explore_btn",
            type="secondary",
            icon=":material/search:",
        ):
            st.session_state["scroll_target"] = "search-section"

with hero_right:
    st.html(
        """
        <div class="hero-visual" role="img" aria-label="AI memory assistant illustration with floating laptop, phone, bottle, and keys cards">
            <div class="float-card laptop">
                <div class="float-icon">💻</div>
                <div>
                    <div class="float-name">Laptop</div>
                    <div class="float-meta">Centre of desk</div>
                </div>
            </div>
            <div class="float-card phone">
                <div class="float-icon">📱</div>
                <div>
                    <div class="float-name">Phone</div>
                    <div class="float-meta">Right side</div>
                </div>
            </div>
            <div class="hero-core">
                <svg width="42" height="42" viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
                    <path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z"/>
                    <circle cx="12" cy="12" r="3"/>
                </svg>
                <div class="hero-core-label">AI MEMORY</div>
            </div>
            <div class="float-card bottle">
                <div class="float-icon">🧴</div>
                <div>
                    <div class="float-name">Bottle</div>
                    <div class="float-meta">Left side</div>
                </div>
            </div>
            <div class="float-card keys">
                <div class="float-icon">🔑</div>
                <div>
                    <div class="float-name">Keys</div>
                    <div class="float-meta">Remembered</div>
                </div>
            </div>
        </div>
        """
    )

# 3. HOW IT WORKS SECTION
st.html(
    """
    <div id="how-it-works" class="section-header">
        <div class="section-eyebrow">How it works</div>
        <h2 class="section-title">Three steps to effortless recall</h2>
        <p class="section-desc">Powered by Ultralytics YOLOv8s, multi-frame confirmation, and local SQLite memory.</p>
    </div>
    <div class="steps-grid">
        <div class="saas-card">
            <span class="step-num">01 — Capture</span>
            <h3 class="step-title">Record your space</h3>
            <p class="step-body">Upload a video of your surroundings or record using your webcam.</p>
        </div>
        <div class="saas-card">
            <span class="step-num">02 — Remember</span>
            <h3 class="step-title">Confirm &amp; store</h3>
            <p class="step-body">AI detects everyday objects and remembers their last-seen locations.</p>
        </div>
        <div class="saas-card">
            <span class="step-num">03 — Find</span>
            <h3 class="step-title">Search anytime</h3>
            <p class="step-body">Search for an object and retrieve its last-seen location, timestamp and screenshot.</p>
        </div>
    </div>
    """
)

# 4. VIDEO UPLOAD SECTION
st.html(
    """
    <div id="upload-section" class="section-header">
        <div class="section-eyebrow">Capture &amp; Analyse</div>
        <h2 class="section-title">Upload a video of your surroundings</h2>
        <p class="section-desc">Drag and drop a clip or browse files. Supported formats: MP4, MOV, and AVI.</p>
    </div>
    """
)

with st.container(border=True):
    uploaded_video = st.file_uploader(
        "Drag and drop a video of your room, desk, or surroundings",
        type=["mp4", "mov", "avi"],
        key="video_uploader",
        help="Supported formats: MP4, MOV, and AVI",
    )

    if uploaded_video is not None:
        preview_col, action_col = st.columns([1.35, 1], gap="large", vertical_alignment="top")

        with preview_col:
            st.video(uploaded_video)

        with action_col:
            st.markdown(f"**Selected file:** `{uploaded_video.name}`")
            st.caption("AI analyses ~3 frames per second and confirms objects across multiple frames before saving.")

            if st.button(
                "Analyse Video",
                key="analyse_video_btn",
                type="primary",
                icon=":material/psychology:",
                width="stretch",
            ):
                video_extension = os.path.splitext(uploaded_video.name)[1]
                temp_path = None

                try:
                    with tempfile.NamedTemporaryFile(
                        delete=False,
                        suffix=video_extension,
                    ) as temp_file:
                        temp_file.write(uploaded_video.getbuffer())
                        temp_path = temp_file.name

                    with st.status(
                        "AI is analysing your video and confirming objects...",
                        expanded=True,
                    ) as status:
                        st.write("Sampling frames (~3 FPS) and running YOLOv8s detection...")
                        result = process_video(temp_path)
                        if isinstance(result, str):
                            status.update(label="Analysis failed", state="error")
                        else:
                            status.update(label="Video analysis completed!", state="complete")

                    if isinstance(result, str):
                        st.error(result)
                    else:
                        st.session_state["latest_video"] = {
                            "name": uploaded_video.name,
                            "duration": result["duration"],
                            "objects": result["objects"],
                        }
                        st.success(
                            f"Analysis complete ({result['duration']}s). "
                            f"Remembered {len(result['objects'])} object(s)."
                        )

                        if result["objects"]:
                            tags_html = "".join(
                                f'<span class="object-tag">{html.escape(obj)}</span>'
                                for obj in result["objects"]
                            )
                            st.html(
                                f"""
                                <div style="margin-top:0.5rem;">
                                    <div class="kpi-label">Objects remembered</div>
                                    <div class="tag-row">{tags_html}</div>
                                </div>
                                """
                            )
                        else:
                            st.warning("No recognizable objects were confirmed above the 60% confidence threshold.")

                except Exception as error:
                    st.error(f"Something went wrong: {error}")

                finally:
                    if temp_path and os.path.exists(temp_path):
                        os.remove(temp_path)

# 5. AI MEMORY SEARCH SECTION
st.html(
    """
    <div id="search-section" class="section-header">
        <div class="section-eyebrow">AI Memory Search</div>
        <h2 class="section-title">Where did you last see it?</h2>
        <p class="section-desc">Type an object name or ask a natural question, or try one of the quick suggestions below.</p>
    </div>
    """
)

with st.container(border=True):
    search_col1, search_col2 = st.columns([4, 1], vertical_alignment="bottom")
    with search_col1:
        query_input = st.text_input(
            "Ask about your belongings",
            key="search_query_input",
            placeholder="Ask me about your belongings...",
            label_visibility="collapsed",
        )
    with search_col2:
        search_clicked = st.button(
            "Find Object",
            key="search_submit_btn",
            type="primary",
            icon=":material/search:",
            width="stretch",
        )

    suggestions = [
        "Where is my laptop?",
        "Find my phone.",
        "Where did I last see my bottle?",
    ]
    st.caption("Try an example:")
    with st.container(horizontal=True):
        for idx, suggestion in enumerate(suggestions):
            if st.button(suggestion, key=f"suggestion_{idx}", type="secondary"):
                st.session_state["active_search_query"] = suggestion

    if search_clicked:
        st.session_state["active_search_query"] = query_input.strip()

    active_query = st.session_state.get("active_search_query", "").strip()

    if search_clicked and not active_query:
        st.warning("Please enter an object name or question.")
    elif active_query:
        match = search_memory(active_query)

        if match:
            name, location, timestamp, image_path, confidence = match
            conf_text = f"{confidence:.0%}" if confidence is not None else "Not recorded"

            st.success(f"Found your {name}!")

            res_col1, res_col2 = st.columns([1, 1.15], gap="large", vertical_alignment="top")

            with res_col1:
                st.html(
                    f"""
                    <div class="saas-card" style="padding:1.25rem;">
                        <div class="step-num">Detected Object</div>
                        <h3 class="step-title" style="font-size:1.35rem; text-transform:capitalize; margin-bottom:0.85rem;">
                            {html.escape(str(name))}
                        </h3>
                        <div class="result-meta-grid">
                            <div class="result-stat">
                                <div class="result-stat-label">Last Known Location</div>
                                <div class="result-stat-val">{html.escape(str(location or "Unknown"))}</div>
                            </div>
                            <div class="result-stat">
                                <div class="result-stat-label">Video Timestamp</div>
                                <div class="result-stat-val">{html.escape(str(timestamp or "Unknown"))}</div>
                            </div>
                            <div class="result-stat" style="grid-column: span 2;">
                                <div class="result-stat-label">Detection Confidence</div>
                                <div class="result-stat-val">{html.escape(conf_text)}</div>
                            </div>
                        </div>
                    </div>
                    """
                )

            with res_col2:
                if image_path and os.path.exists(image_path):
                    st.image(
                        image_path,
                        caption=f"Last seen: {name} ({timestamp})",
                        alt=f"Memory screenshot showing {name} at {location}",
                        width="stretch",
                    )
                else:
                    st.warning("Screenshot file is no longer available on disk.")
        else:
            st.error(f"Sorry! I haven't seen anything matching '{active_query}' in your memory yet.")

# 6. MEMORY DASHBOARD (100% real SQLite + session data)
st.html(
    """
    <div id="dashboard-section" class="section-header">
        <div class="section-eyebrow">Live Memory Dashboard</div>
        <h2 class="section-title">Your visual memory at a glance</h2>
        <p class="section-desc">Real-time statistics and recent activity directly from your local SQLite database.</p>
    </div>
    """
)

stats = get_memory_stats()
recent_rows = get_recent_memories(limit=6)
latest_video = st.session_state.get("latest_video")

if stats["recent_objects"]:
    recent_tags_html = "".join(
        f'<span class="object-tag">{html.escape(obj)}</span>'
        for obj in stats["recent_objects"]
    )
else:
    recent_tags_html = '<span class="step-body">No objects recorded yet.</span>'

if latest_video:
    latest_video_title = html.escape(latest_video["name"])
    latest_video_sub = f"{latest_video['duration']}s • {len(latest_video['objects'])} object(s) confirmed"
else:
    latest_video_title = "None this session"
    latest_video_sub = "Upload a video above to analyse"

st.html(
    f"""
    <div class="kpi-grid">
        <div class="saas-card">
            <div class="kpi-label">Total Objects Remembered</div>
            <div class="kpi-value">{stats["total_memories"]}</div>
            <div class="kpi-sub">{stats["unique_objects"]} unique object type(s) stored</div>
        </div>
        <div class="saas-card">
            <div class="kpi-label">Recently Detected Objects</div>
            <div class="tag-row">{recent_tags_html}</div>
        </div>
        <div class="saas-card">
            <div class="kpi-label">Latest Uploaded Video</div>
            <div class="kpi-value" style="font-size:1.2rem; word-break:break-word;">{latest_video_title}</div>
            <div class="kpi-sub">{html.escape(latest_video_sub)}</div>
        </div>
    </div>
    """
)

st.markdown("#### Recent memory activity")

if recent_rows:
    timeline_items_html = []
    for _row_id, obj_name, loc, ts, _img_path, conf in recent_rows:
        conf_badge = f"{conf:.0%} confidence" if conf is not None else "Legacy capture"
        timeline_items_html.append(
            f"""
            <div class="timeline-item">
                <div class="timeline-left">
                    <span class="timeline-dot"></span>
                    <div>
                        <div class="timeline-title">{html.escape(str(obj_name))}</div>
                        <div class="timeline-meta">{html.escape(str(loc or "Unknown location"))} • {html.escape(str(ts or "Unknown time"))}</div>
                    </div>
                </div>
                <span class="timeline-conf">{html.escape(conf_badge)}</span>
            </div>
            """
        )
    st.html(f'<div class="timeline-list">{"".join(timeline_items_html)}</div>')
else:
    st.info("No memories saved yet. Upload a video or run webcam detection to start building your memory.")

st.html(
    """
    <footer class="saas-footer">
        Where Did I Keep It? • Powered by Python, Streamlit, OpenCV, Ultralytics YOLOv8s &amp; SQLite
    </footer>
    """
)

if st.session_state.get("scroll_target"):
    target_id = st.session_state.pop("scroll_target")
    st.html(
        f"""
        <script>
        const el = window.parent.document.getElementById("{target_id}");
        if (el) {{
            el.scrollIntoView({{ behavior: "smooth", block: "start" }});
        }}
        </script>
        """,
        unsafe_allow_javascript=True,
    )
