import PyPDF2
import docx
import re
import json

def extract_text_from_file(uploaded_file):
    if uploaded_file.name.endswith('.pdf'):
        return _extract_from_pdf(uploaded_file)
    elif uploaded_file.name.endswith('.docx'):
        return _extract_from_docx(uploaded_file)
    elif uploaded_file.name.endswith('.txt'):
        return str(uploaded_file.read(), 'utf-8')
    return ""

def _extract_from_pdf(uploaded_file):
    text = ""
    reader = PyPDF2.PdfReader(uploaded_file)
    for page in reader.pages:
        if page.extract_text():
            text += page.extract_text() + "\n"
    return text

def _extract_from_docx(uploaded_file):
    doc = docx.Document(uploaded_file)
    return "\n".join([para.text for para in doc.paragraphs])

def chunk_text_into_sections(text):
    # A simple heuristics-based parser to mimic GROBID for MVP.
    # We look for common academic headers.
    headers = ["abstract", "introduction", "background", "related work", 
               "methodology", "methods", "materials and methods", 
               "results", "discussion", "conclusion", "references", "limitations"]
    
    lines = text.split('\n')
    sections = {}
    current_section = "Uncategorized"
    
    for line in lines:
        cleaned_line = line.strip().lower()
        # Remove numbering like "1. Introduction" -> "introduction"
        cleaned_line = re.sub(r'^[\d\.]+\s*', '', cleaned_line)
        
        if cleaned_line in headers and len(line.split()) < 5:
            current_section = cleaned_line.title()
            if current_section not in sections:
                sections[current_section] = []
        else:
            if current_section not in sections:
                sections[current_section] = []
            sections[current_section].append(line)
            
    # Join the lines back up
    return {k: "\n".join(v).strip() for k, v in sections.items() if "\n".join(v).strip()}

def analyze_completeness_and_flow(sections, api_key):
    """
    Simulates the AI Engine's connection to an LLM provider to evaluate the paper.
    If no API key is passed/invalid, provide mock feedback to demonstrate UI functionality.
    """
    if not api_key:
        return _get_mock_analysis()
        
    try:
        from google import genai
        from google.genai import types
        
        client = genai.Client(api_key=api_key)
        
        prompt = f"""
        You are an elite academic editor and researcher. Review the following academic paper sections.
        Evaluate it based on:
        1. Content Completeness: Are any standard sections missing? Are there gaps?
        2. Paper Flow: How well do the sections connect?
        3. Result Verification: Do the results seem supported?
        
        Provide your response as a valid JSON object with the following structure:
        {{
            "scores": {{
                "Overall": 0-100,
                "Completeness": 0-100,
                "Flow": 0-100,
                "Rigor": 0-100
            }},
            "issues": [
                {{"category": "Completeness", "description": "Issue description", "suggestion": "Suggestion to fix"}}
            ],
            "generated_content_suggestions": [
                {{"section": "Section Name", "draft": "Draft text you suggest adding"}}
            ]
        }}
        
        Paper Data:
        {json.dumps(sections)}
        """
        
        response = client.models.generate_content(
            model='gemini-2.5-flash-lite',
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
            ),
        )
        return json.loads(response.text)
        
    except Exception as e:
        print(f"Error calling LLM: {e}")
        # Fallback to mock on error
        return _get_mock_analysis()

def _get_mock_analysis():
    return {
        "scores": {
            "Overall": 74,
            "Completeness": 65,
            "Flow": 82,
            "Rigor": 76
        },
        "issues": [
            {
                "category": "Completeness", 
                "description": "Discussion section lacks comparison with prior work and relevant baselines.",
                "suggestion": "Add comparison with methods from 2022–2024 studies."
            },
            {
                "category": "Flow", 
                "description": "Weak transition from Introduction to Methodology.",
                "suggestion": "Add a roadmap paragraph at the end of the Introduction."
            },
               {
                "category": "Completeness", 
                "description": "No 'Limitations' section found.",
                "suggestion": "Explicitly state the boundary conditions and dataset biases."
            }
        ],
        "generated_content_suggestions": [
            {
                "section": "Discussion", 
                "draft": "While our approach demonstrates a 15% improvement in accuracy over the baseline model proposed by Smith et al. (2022), it is important to contextualize this within recent advancements. Compared directly to the transformer-based architecture introduced in late 2023..."
            },
            {
                "section": "Limitations",
                "draft": "One fundamental limitation of this study is the reliance on a single, homogenous dataset. The models have not been evaluated for cross-domain generalization, meaning the performance metrics may degrade when applied to out-of-distribution inputs."
            }
        ]
    }

def enhance_section(section_text, api_key):
    """
    Rewrites a specific section of the paper to improve academic tone, flow, and quality.
    """
    if not api_key:
        return "This is a mock enhanced version of the section. Please provide an API key for actual content generation. The text has been improved for better academic tone, clarity, and flow. Original meaning remains intact while the vocabulary and cohesiveness are elevated."
        
    try:
        from google import genai
        
        client = genai.Client(api_key=api_key)
        
        prompt = f"""
        You are an expert academic editor and researcher. Rewrite and enhance the following section of a research paper.
        Improve the academic tone, clarity, flow, and vocabulary. Ensure the core meaning remains intact but the text reads more professionally and cohesively.
        
        Original Text:
        {section_text}
        
        Provide only the improved text as your response. Do not include any conversational filler, just block text.
        """
        
        response = client.models.generate_content(
            model='gemini-2.5-flash-lite',
            contents=prompt,
        )
        return response.text.strip()
        
    except Exception as e:
        print(f"Error calling LLM for enhancement: {e}")
        return f"An error occurred while generating the enhanced content: {str(e)}"

def expert_technical_review(paper_text, api_key):
    """
    Performs a deep technical review of the entire paper, focusing on methodology, validity, and reasoning.
    """
    if not api_key:
        return "This is a mock expert review.\n\n### 🔬 Technical Assessment\nThe methodology lacks a comparative baseline. The leap from correlation to causation in the findings is logically unsupported. \n\n### 💡 Expert Suggestion\nInclude ablation studies to isolate the impact of the proposed changes."
        
    try:
        from google import genai
        
        client = genai.Client(api_key=api_key)
        
        prompt = f"""
        You are a senior academic peer reviewer and domain expert. Perform a deep, rigorous technical review of the following research paper using reasoning to evaluate its technical effectiveness.
        
        In your output, you MUST adhere strictly to the following framework:
        
        **1. Basic Contribution**
        Describe the basic contribution of the paper. This should be a few sentences on the topic of the paper. Begin with:
        - "This paper discusses _______________."
        - "The main contribution of the paper is ____________."
        
        **2. Recommendation**
        Give your recommendation. You MUST use exactly one of the following sentences:
        - I recommend that this paper be accepted.
        - I recommend that this paper be accepted after minor revision.
        - I recommend that this paper not be accepted without major revision.
        - I recommend that this paper be rejected.
        
        **3. Major comments**
        Give your reasons for your recommendation. Label this section exactly as "Major comments:". Structure your points similar to:
        1. The statistical analysis in this paper is suitable/unsuitable for [reason]...
        2. In terms of experimental technique, this paper is conventional/novel, and so [reason]...
        3. The Methods section does not clearly explain...
        4. The results obtained will be useful in...
        5. Some of the fundamental/recent papers in the field are not cited, among these...
        6. I would like to see some discussion of the findings of the papers in relation to recent findings and developments in [area]...
        
        **4. Minor comments**
        Finally, give some additional comments about the paper noting problems with spelling/grammar, suggestions for figures, and other specific details. Label this section exactly as "Minor comments:". Use this style:
        1. In several places, you’ve used the term [term], but it seems you mean [term]...
        2. In some of the figures, the legends are too small to be legible.
        3. On page [X], it is stated that [Y], but the paper by [Author] states that [Z]. Can you comment on this disparity?
        4. Have you thought about testing this with [Alternative]?
        
        Paper Text:
        {paper_text}
        """
        
        # Using Pro model for deep reasoning tasks
        response = client.models.generate_content(
            model='gemini-2.5-pro',
            contents=prompt,
        )
        return response.text.strip()
        
    except Exception as e:
        print(f"Error calling LLM for expert review: {e}")
        return f"An error occurred while generating the expert review: {str(e)}"
