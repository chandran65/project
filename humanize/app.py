import streamlit as st
import PyPDF2
import docx
import io
import os
import difflib
from dotenv import load_dotenv
import google.generativeai as genai
import tempfile

# Load environment variables
load_dotenv()

# Function to extract text from PDF
def extract_text_from_pdf(file):
    reader = PyPDF2.PdfReader(file)
    text = ""
    for page in reader.pages:
        if page.extract_text():
            text += page.extract_text() + "\n"
    return text

# Function to extract text from DOCX
def extract_text_from_docx(file):
    doc = docx.Document(file)
    text = ""
    for para in doc.paragraphs:
        text += para.text + "\n"
    return text

# Function to generate html diff
def get_diff_html(old_text, new_text):
    old_words = old_text.split()
    new_words = new_text.split()
    matcher = difflib.SequenceMatcher(None, old_words, new_words)
    output = []
    
    # We will use simple CSS classes
    for opcode, a0, a1, b0, b1 in matcher.get_opcodes():
        if opcode == 'equal':
            output.append(' '.join(old_words[a0:a1]))
        elif opcode == 'insert':
            output.append(f'<span class="diff-add">{" ".join(new_words[b0:b1])}</span>')
        elif opcode == 'delete':
            output.append(f'<span class="diff-del">{" ".join(old_words[a0:a1])}</span>')
        elif opcode == 'replace':
            output.append(f'<span class="diff-del">{" ".join(old_words[a0:a1])}</span> <span class="diff-add">{" ".join(new_words[b0:b1])}</span>')
    return ' '.join(output)

# Setup app configuration
st.set_page_config(page_title="Forsic", page_icon="🕵️", layout="wide")

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap');
    
    html, body, [class*="css"]  {
        font-family: 'Outfit', sans-serif;
    }
    
    .title-text {
        font-size: 4rem;
        font-weight: 700;
        background: -webkit-linear-gradient(45deg, #FF6B6B, #4ECDC4);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0px;
        padding-bottom: 0px;
        line-height: 1.2;
    }
    
    .subtitle-text {
        font-size: 1.3rem;
        color: #666;
        font-weight: 300;
        margin-bottom: 2rem;
    }
    
    /* Diff highlighting styles */
    .diff-add {
        background-color: rgba(46, 204, 113, 0.2);
        color: #27ae60;
        border-radius: 3px;
        padding: 0 4px;
        font-weight: 500;
    }
    .diff-del {
        background-color: rgba(231, 76, 60, 0.2);
        color: #c0392b;
        text-decoration: line-through;
        border-radius: 3px;
        padding: 0 4px;
    }
    
    .diff-container {
        padding: 20px;
        background-color: #f8f9fa;
        border-radius: 10px;
        border: 1px solid #e9ecef;
        line-height: 1.8;
        font-size: 1.05rem;
        max-height: 500px;
        overflow-y: auto;
    }
    
    @media (prefers-color-scheme: dark) {
        .subtitle-text { color: #aaaaaa; }
        .diff-container {
            background-color: #1e1e24;
            border: 1px solid #2d303a;
            color: #e0e0e0;
        }
        .diff-add {
            background-color: rgba(46, 204, 113, 0.3);
            color: #2ecc71;
        }
        .diff-del {
            background-color: rgba(231, 76, 60, 0.3);
            color: #e74c3c;
        }
    }
    
    /* Hide Streamlit stuff */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

st.markdown('<h1 class="title-text">Forsic</h1>', unsafe_allow_html=True)
st.markdown('<p class="subtitle-text">Transform AI-generated research into authentic human writing.</p>', unsafe_allow_html=True)

# Sidebar for API Key
st.sidebar.header("⚙️ Configuration")
env_api_key = os.getenv("API_KEY") or os.getenv("GEMINI_API_KEY")
if env_api_key:
    api_key = env_api_key
    st.sidebar.success("✅ API Key loaded from .env file")
else:
    api_key = st.sidebar.text_input("Google Gemini API Key", type="password")
    st.sidebar.markdown("[Get an API key here](https://aistudio.google.com/app/apikey)")
    
model_choice = st.sidebar.selectbox("Select Model", ["gemini-2.5-flash-lite", "gemini-1.5-pro-latest", "gemini-1.0-pro"])

# Main content area
st.markdown("### 📄 Upload Document")
uploaded_file = st.file_uploader("Upload your LLM-written research paper", type=['txt', 'pdf', 'docx'], label_visibility="collapsed")

if uploaded_file is not None:
    # 1. Extract text
    with st.spinner("Extracting text from document..."):
        file_extension = uploaded_file.name.split('.')[-1].lower()
        original_text = ""
        
        try:
            if file_extension == 'txt':
                original_text = uploaded_file.getvalue().decode('utf-8')
            elif file_extension == 'pdf':
                original_text = extract_text_from_pdf(uploaded_file)
            elif file_extension == 'docx':
                original_text = extract_text_from_docx(uploaded_file)
            else:
                st.error("Unsupported file type!")
        except Exception as e:
            st.error(f"Error reading file: {e}")
    
    if original_text:
        with st.expander("Preview Original Text"):
            st.text_area("Original Content", original_text, height=200, disabled=True)
            
        st.caption(f"Word count: ~{len(original_text.split())} words")
        
        # 2. Process with LLM
        if st.button("✨ Humanize Text", type="primary", use_container_width=True):
            if not api_key:
                st.error("Please enter a Google Gemini API Key in the sidebar.")
            else:
                try:
                    # Configure API
                    genai.configure(api_key=api_key)
                    
                    # Extensive prompt for "humanizing"
                    system_prompt = """
You are an expert academic editor. Your task is to rewrite the provided research paper to sound completely human-written and pass AI detection tools.

CRITICAL INSTRUCTIONS:
1. REMOVE AI CLICHES: Do not use words or phrases commonly associated with AI, such as: "delve", "multifaceted", "a testament to", "in summary", "moreover", "crucial", "in a rapidly evolving landscape", "it is important to note that", "undeniable", "foster", "tapestry", "seamlessly", "vital", "underscore".
2. SENTENCE VARIANCE: Vary sentence lengths drastically. Mix very short, punchy sentences with longer, more complex ones. AI tends to write sentences of uniform length.
3. BURSTINESS: Introduce natural variance in paragraph length and complexity. Do not start multiple sequential sentences with similar patterns (e.g., avoid starting with "The...", "Furthermore...", "Additionally...").
4. VOICE: Use academic yet authentic human tone. Emphasize active voice. Avoid overly passive formulations.
5. PRESERVE MEANING: Do not change the core substance, data, citations, or scientific meaning of the text. Maintain proper academic structure (Abstract, Introduction, Methodology, Results, Conclusion).
6. IMPERFECTIONS: Occasional slightly informal transitions (like "But", "Yet", "Still") at the start of sentences are okay and natural.
7. Output ONLY the rewritten text, with no introductory or concluding chat.
"""
                    
                    with st.spinner("Rewriting document... this may take a moment depending on the length of the paper..."):
                        model = genai.GenerativeModel(model_choice)
                        
                        # Generate content
                        response = model.generate_content([system_prompt, original_text])
                        rewritten_text = response.text
                        
                        st.success("✅ Successfully humanized! Here is your result.")
                        
                        # Tabs for comparing
                        tab1, tab2 = st.tabs(["Side-by-Side View", "Highlight Changes"])
                        
                        with tab1:
                            col1, col2 = st.columns(2)
                            with col1:
                                st.markdown("##### 📝 Original Paper")
                                st.text_area("Original Text", original_text, height=500, disabled=True, key="orig_side", label_visibility="collapsed")
                            with col2:
                                st.markdown("##### ✨ Humanized Paper")
                                st.text_area("Rewritten Text", rewritten_text, height=500, key="res_side", label_visibility="collapsed")
                        
                        with tab2:
                            st.markdown("##### 🔍 Change Analysis")
                            st.markdown("<p style='font-size: 0.9em; color: #666;'>Words highlighted in <span class='diff-del'>red</span> were removed. Words highlighted in <span class='diff-add'>green</span> were added.</p>", unsafe_allow_html=True)
                            
                            # Generate diff html
                            diff_html = get_diff_html(original_text, rewritten_text)
                            st.markdown(f"<div class='diff-container'>{diff_html}</div>", unsafe_allow_html=True)
                        
                        st.markdown("<br>", unsafe_allow_html=True)
                        # Provide download link
                        st.download_button(
                            label="📥 Download Rewritten Text",
                            data=rewritten_text,
                            file_name=f"humanized_{uploaded_file.name.split('.')[0]}.txt",
                            mime="text/plain",
                            use_container_width=True
                        )
                        
                except Exception as e:
                    st.error(f"An error occurred during generation: {str(e)}")
