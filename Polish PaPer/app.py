import streamlit as st
import pandas as pd
from utils import extract_text_from_file, chunk_text_into_sections, analyze_completeness_and_flow, enhance_section, expert_technical_review
import os
from dotenv import load_dotenv

# Load env variables if they exist
load_dotenv(override=True)

st.set_page_config(page_title="AI Research Paper Enhancer", page_icon="📄", layout="wide")

# Custom CSS for aesthetics as per request
st.markdown("""
    <style>
    .stApp {
        background-color: #0d1117;
        color: #e6edf3;
    }
    .metric-card {
        background-color: #161b22;
        border: 1px solid #30363d;
        padding: 20px;
        border-radius: 10px;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.3);
        transition: transform 0.2s;
    }
    .metric-card:hover {
        transform: translateY(-5px);
    }
    .metric-title {
        font-size: 1.1rem;
        color: #8b949e;
        margin-bottom: 10px;
    }
    .metric-value {
        font-size: 2.5rem;
        font-weight: 700;
        color: #58a6ff;
    }
    .issue-card {
        background-color: #21262d;
        border-left: 4px solid #f85149;
        padding: 15px;
        margin-bottom: 15px;
        border-radius: 5px;
    }
    .suggestion-card {
        background-color: #21262d;
        border-left: 4px solid #3fb950;
        padding: 15px;
        margin-bottom: 15px;
        border-radius: 5px;
    }
    .draft-content {
        background: #0d1117;
        padding: 15px;
        border-radius: 5px;
        border: 1px solid #30363d;
        font-family: monospace;
        color: #a5d6ff;
    }
    h1, h2, h3 {
        color: #ffffff;
        font-family: 'Inter', sans-serif;
    }
    </style>
""", unsafe_allow_html=True)

st.title("📄 Peer Reviewer AI - Academic Paper Enhancer")
st.markdown("Upload your research paper to evaluate structure, identify missing content, and generate AI-driven improvements for enhanced rigor and flow.")

with st.sidebar:
    st.header("⚙️ Configuration")
    gemini_api_key = os.environ.get("GEMINI_API_KEY", "")
    if not gemini_api_key:
        st.warning("⚠️ No GEMINI_API_KEY found in environment or .env. Running in Mock Mode.")
        
    st.header("Upload Document")
    uploaded_file = st.file_uploader("Choose a PDF, DOCX, or TXT file", type=["pdf", "docx", "txt"])

if uploaded_file is not None:
    # 1. Parsing Document
    with st.spinner("Extracting and parsing docuemnt..."):
        raw_text = extract_text_from_file(uploaded_file)
        sections = chunk_text_into_sections(raw_text)
    
    st.success("Document structure parsed!")
    with st.expander("View Discovered Sections"):
        for sec, content in sections.items():
            st.markdown(f"**{sec}**: {len(content.split())} words")

    # 2. Analyzing Content
    with st.spinner("Running AI Evaluation Engine..."):
        analysis = analyze_completeness_and_flow(sections, gemini_api_key)
    
    st.markdown("---")
    st.header("📊 Quality Dashboard")
    
    # Render Scores
    scores = analysis.get("scores", {})
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Overall Quality</div><div class="metric-value">{scores.get("Overall", "--")}</div></div>', unsafe_allow_html=True)
    with col2:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Completeness</div><div class="metric-value" style="color: #3fb950;">{scores.get("Completeness", "--")}</div></div>', unsafe_allow_html=True)
    with col3:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Flow Score</div><div class="metric-value" style="color: #d2a8ff;">{scores.get("Flow", "--")}</div></div>', unsafe_allow_html=True)
    with col4:
        st.markdown(f'<div class="metric-card"><div class="metric-title">Rigor</div><div class="metric-value" style="color: #f85149;">{scores.get("Rigor", "--")}</div></div>', unsafe_allow_html=True)
        
    st.markdown("---")
    
    tab1, tab2, tab3, tab4 = st.tabs(["⚠️ Issues & Suggestions", "✍️ Smart Content Filler", "🪄 Content Enhancer", "🧠 Expert Review"])
    
    with tab1:
        st.subheader("Detected Opportunities for Improvement")
        issues = analysis.get("issues", [])
        if not issues:
            st.info("No major issues detected!")
        else:
            for issue in issues:
                st.markdown(f"""
                <div class="issue-card">
                    <h4>{issue.get('category')} Issue</h4>
                    <p><b>Detected:</b> {issue.get('description')}</p>
                    <p style="color: #3fb950;"><b>Suggestion:</b> {issue.get('suggestion')}</p>
                </div>
                """, unsafe_allow_html=True)
                
    with tab2:
        st.subheader("AI-Generated Drafts")
        drafts = analysis.get("generated_content_suggestions", [])
        if not drafts:
            st.info("No content suggestions needed at this time.")
        else:
            for draft in drafts:
                st.markdown(f"""
                <div class="suggestion-card">
                    <h4>Missing section or expansion identified: {draft.get('section')}</h4>
                    <p>Consider injecting the following draft:</p>
                    <div class="draft-content">{draft.get('draft')}</div>
                </div>
                """, unsafe_allow_html=True)
                
    with tab3:
        st.subheader("Enhance Paper Sections")
        st.markdown("Select a parsed section from your document to rewrite and elevate its academic tone.")
        
        if sections:
            section_to_enhance = st.selectbox("Select section to enhance", options=list(sections.keys()))
            if st.button("✨ Enhance Content"):
                with st.spinner("Generating improved content..."):
                    enhanced_text = enhance_section(sections[section_to_enhance], gemini_api_key)
                    
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown("### Original Text")
                    st.info(sections[section_to_enhance])
                with col2:
                    st.markdown("### ✨ Enhanced Text")
                    st.success(enhanced_text)

    with tab4:
        st.subheader("Deep Technical Expert Review")
        st.markdown("Run a rigorous, step-by-step peer review focusing on methodological flaws, technical effectiveness, and logical reasoning gaps using Gemini 2.5 Pro.")
        
        if st.button("🔍 Run Expert Review"):
            with st.spinner("Analyzing technical rigor and reasoning... this may take a moment."):
                review_report = expert_technical_review(raw_text, gemini_api_key)
                
            st.markdown("### Expert Review Report")
            st.markdown(review_report)

else:
    st.info("👈 Please upload a research paper from the sidebar to begin analysis.")
