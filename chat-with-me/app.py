"""
Chat With Me - Document QA Chatbot (NotebookLM Clone)
A Streamlit app for chatting with your documents using Google's Gemini API.
"""

import os
import re
import io
import time
from typing import Dict, List, Tuple, Optional
from datetime import datetime

import streamlit as st
import google.generativeai as genai
from PyPDF2 import PdfReader
from docx import Document as DocxDocument
import pandas as pd
from dotenv import load_dotenv

# Load environment variables (for local development)
load_dotenv()

# =============================================================================
# CONFIGURATION
# =============================================================================

# Page config
st.set_page_config(
    page_title="Chat With Me — Document QA",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="expanded"
)

# =============================================================================
# HELPER FUNCTION FOR BUTTON CENTERING
# =============================================================================

def get_delete_button_html(button_key: str) -> str:
    """Generate HTML for a centered delete button."""
    return f"""
    <style>
        div[data-testid="stVerticalBlock"] > div:has(> button[key="{button_key}"]) {{
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
        }}
        button[key="{button_key}"] {{
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            padding: 0.375rem !important;
            min-width: 2.5rem !important;
            height: 2.5rem !important;
        }}
    </style>
    """

# Gemini model configuration
# Available models: gemini-2.5-flash, gemini-2.5-pro, gemini-2.0-flash, gemini-2.0-flash-lite
# The app will auto-detect available models if these don't work
GEMINI_MODEL = "gemini-2.5-flash"  # Latest fast model
FALLBACK_MODELS = ["gemini-2.5-pro", "gemini-2.0-flash", "gemini-2.0-flash-lite", "gemini-1.5-flash", "gemini-pro"]  # Fallback models
MAX_FILE_SIZE_MB = 50
MAX_CONTEXT_LENGTH = 1000000  # 1M tokens

# =============================================================================
# CUSTOM CSS STYLING
# =============================================================================

def inject_custom_css():
    """Inject custom CSS to match the Lovable HTML design."""
    css = """
    <style>
    /* Main theme - Dark Slate */
    .stApp {
        background-color: #0f172a;
    }
    
    /* Custom scrollbar */
    ::-webkit-scrollbar {
        width: 8px;
    }
    ::-webkit-scrollbar-track {
        background: transparent;
    }
    ::-webkit-scrollbar-thumb {
        background: #334155;
        border-radius: 8px;
    }
    ::-webkit-scrollbar-thumb:hover {
        background: #475569;
    }
    
    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background: linear-gradient(135deg, rgba(2, 6, 23, 0.95), rgba(15, 23, 42, 0.9));
        border-right: 1px solid #1e293b;
    }
    
    [data-testid="stSidebar"] > div:first-child {
        background: none;
    }
    
    /* Hide default sidebar padding */
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"] {
        padding: 0;
        gap: 0;
    }
    
    /* Chat message styling */
    .stChatMessage {
        background-color: transparent;
        border-radius: 1rem;
        padding: 0;
    }
    
    /* User message styling */
    [data-testid="stChatMessage"]:nth-child(odd) {
        justify-content: flex-end;
    }
    
    [data-testid="stChatMessage"]:nth-child(odd) > div {
        background: linear-gradient(135deg, #6366f1, #818cf8);
        border-radius: 1rem;
        border-top-right-radius: 0.25rem;
        box-shadow: 0 4px 15px rgba(99, 102, 241, 0.2);
        padding: 0.875rem 1.25rem;
    }
    
    /* Assistant message styling */
    [data-testid="stChatMessage"]:nth-child(even) > div {
        background: rgba(30, 41, 59, 0.7);
        border: 1px solid rgba(51, 65, 85, 0.5);
        border-radius: 1rem;
        border-top-left-radius: 0.25rem;
        padding: 0.875rem 1.25rem;
    }
    
    /* Chat message content styling */
    [data-testid="stChatMessage"] p {
        margin: 0;
    }
    
    /* Input area styling */
    .stChatInputContainer {
        border: 1px solid #334155;
        border-radius: 1rem;
        background: rgba(30, 41, 59, 0.7);
        padding: 0.5rem 1rem;
    }
    
    .stChatInputContainer:focus-within {
        border-color: #818cf8;
        box-shadow: 0 0 0 2px rgba(129, 140, 248, 0.2);
    }
    
    /* File uploader styling */
    [data-testid="stFileUploader"] {
        background: rgba(15, 23, 42, 0.4);
        border: 2px dashed #334155;
        border-radius: 1rem;
        padding: 2rem;
        text-align: center;
        transition: all 0.25s ease;
    }
    
    [data-testid="stFileUploader"]:hover {
        border-color: #818cf8;
        background: rgba(99, 102, 241, 0.06);
    }
    
    /* Button styling */
    .stButton > button {
        background: linear-gradient(135deg, #6366f1, #818cf8);
        color: white;
        border: none;
        border-radius: 0.75rem;
        padding: 0.5rem 1.5rem;
        font-weight: 500;
        transition: all 0.2s ease;
    }
    
    .stButton > button:hover {
        background: linear-gradient(135deg, #4f46e5, #6366f1);
        box-shadow: 0 4px 15px rgba(99, 102, 241, 0.3);
    }
    
    /* Citation badge styling */
    .citation-badge {
        display: inline-flex;
        align-items: center;
        gap: 0.375rem;
        padding: 0.25rem 0.625rem;
        margin: 0.25rem;
        border-radius: 9999px;
        background: rgba(15, 23, 42, 0.7);
        border: 1px solid #334155;
        font-size: 0.75rem;
        color: #94a3b8;
    }
    
    .citation-badge svg {
        width: 0.75rem;
        height: 0.75rem;
    }
    
    /* Status dot pulse animation */
    @keyframes softPulse {
        0%, 100% {
            box-shadow: 0 0 0 0 rgba(74, 222, 128, 0.5);
        }
        50% {
            box-shadow: 0 0 0 6px rgba(74, 222, 128, 0);
        }
    }
    
    .status-dot-ready {
        animation: softPulse 2s infinite;
    }
    
    /* Header gradient */
    .gradient-icon {
        background: linear-gradient(135deg, #818cf8 0%, #6366f1 50%, #8b5cf6 100%);
    }
    
    /* Disclaimer text */
    .disclaimer {
        font-size: 0.6875rem;
        color: #475569;
        text-align: center;
        margin-top: 0.5rem;
    }
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)


# =============================================================================
# DOCUMENT PROCESSING FUNCTIONS
# =============================================================================

def extract_text_from_pdf(file) -> Tuple[str, Dict[int, str]]:
    """
    Extract text from PDF file with page tracking for citations.
    
    Args:
        file: Uploaded file object
        
    Returns:
        Tuple of (full_text, page_dict) where page_dict maps page numbers to text
    """
    try:
        pdf_reader = PdfReader(io.BytesIO(file.getvalue()))
        full_text = []
        page_dict = {}
        
        for page_num, page in enumerate(pdf_reader.pages, start=1):
            page_text = page.extract_text()
            if page_text.strip():
                page_dict[page_num] = page_text
                full_text.append(f"[Page {page_num}]\n{page_text}")
        
        return "\n\n".join(full_text), page_dict
    except Exception as e:
        st.error(f"Error reading PDF: {str(e)}")
        return "", {}


def extract_text_from_docx(file) -> Tuple[str, Dict[int, str]]:
    """
    Extract text from DOCX file with paragraph tracking.
    
    Args:
        file: Uploaded file object
        
    Returns:
        Tuple of (full_text, paragraph_dict)
    """
    try:
        doc = DocxDocument(io.BytesIO(file.getvalue()))
        full_text = []
        para_dict = {}
        
        for para_num, para in enumerate(doc.paragraphs, start=1):
            if para.text.strip():
                para_dict[para_num] = para.text
                full_text.append(para.text)
        
        return "\n\n".join(full_text), para_dict
    except Exception as e:
        st.error(f"Error reading DOCX: {str(e)}")
        return "", {}


def extract_text_from_txt(file) -> Tuple[str, Dict[int, str]]:
    """
    Extract text from TXT file with line tracking.
    
    Args:
        file: Uploaded file object
        
    Returns:
        Tuple of (full_text, line_dict)
    """
    try:
        text = file.getvalue().decode("utf-8")
        lines = text.split("\n")
        line_dict = {}
        
        for line_num, line in enumerate(lines, start=1):
            if line.strip():
                line_dict[line_num] = line
        
        return text, line_dict
    except UnicodeDecodeError:
        # Try with different encoding
        try:
            text = file.getvalue().decode("latin-1")
            return text, {}
        except Exception as e:
            st.error(f"Error reading TXT file: {str(e)}")
            return "", {}


def extract_text_from_csv(file) -> Tuple[str, Dict[int, str]]:
    """
    Extract text from CSV file with row tracking.
    
    Args:
        file: Uploaded file object
        
    Returns:
        Tuple of (full_text, row_dict)
    """
    try:
        df = pd.read_csv(io.BytesIO(file.getvalue()))
        full_text = []
        row_dict = {}
        
        for row_num, row in df.iterrows():
            row_text = " | ".join([f"{col}: {val}" for col, val in row.items() if pd.notna(val)])
            row_dict[row_num + 1] = row_text
            full_text.append(row_text)
        
        return "\n\n".join(full_text), row_dict
    except Exception as e:
        st.error(f"Error reading CSV: {str(e)}")
        return "", {}


def process_uploaded_file(file) -> Optional[Dict]:
    """
    Process an uploaded file and extract its text content.
    
    Args:
        file: Uploaded file object from st.file_uploader
        
    Returns:
        Dictionary with file info or None if error
    """
    file_name = file.name
    file_size = file.size / (1024 * 1024)  # Convert to MB
    file_ext = os.path.splitext(file_name)[1].lower()
    
    # Check file size
    if file_size > MAX_FILE_SIZE_MB:
        st.error(f"File too large. Maximum size is {MAX_FILE_SIZE_MB}MB.")
        return None
    
    # Extract text based on file type
    text_content = ""
    page_dict = {}
    
    if file_ext == ".pdf":
        text_content, page_dict = extract_text_from_pdf(file)
    elif file_ext == ".docx":
        text_content, page_dict = extract_text_from_docx(file)
    elif file_ext == ".txt":
        text_content, page_dict = extract_text_from_txt(file)
    elif file_ext == ".csv":
        text_content, page_dict = extract_text_from_csv(file)
    else:
        st.error(f"Unsupported file type: {file_ext}")
        return None
    
    if not text_content:
        st.error(f"Could not extract text from {file_name}")
        return None
    
    return {
        "name": file_name,
        "type": file_ext,
        "size": f"{file_size:.1f} MB",
        "content": text_content,
        "pages": page_dict,
        "status": "ready",
        "uploaded_at": datetime.now().strftime("%Y-%m-%d %H:%M")
    }


def get_file_icon_color(file_type: str) -> str:
    """Return color for file type icon."""
    colors = {
        ".pdf": "rose",
        ".docx": "blue",
        ".txt": "sky",
        ".csv": "emerald"
    }
    return colors.get(file_type, "slate")


def get_file_icon_svg(file_type: str) -> str:
    """Return SVG icon for file type."""
    return '<svg xmlns="http://www.w3.org/2000/svg" width="1rem" height="1rem" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/></svg>'


# =============================================================================
# GEMINI API FUNCTIONS
# =============================================================================

def get_gemini_api_key() -> Optional[str]:
    """
    Get Gemini API key from Streamlit secrets or environment variables.
    
    Returns:
        API key string or None if not found
    """
    # Try Streamlit secrets first (for cloud deployment)
    try:
        api_key = st.secrets["GEMINI_API_KEY"]
        if api_key:
            return api_key
    except (KeyError, FileNotFoundError):
        pass
    
    # Fall back to environment variable (for local development)
    api_key = os.getenv("GEMINI_API_KEY")
    if api_key:
        return api_key
    
    return None


def list_available_models():
    """List all available Gemini models for the current API key."""
    try:
        api_key = get_gemini_api_key()
        if not api_key:
            return []
        
        genai.configure(api_key=api_key)
        models = genai.list_models()
        
        # Filter for models that support generateContent
        available_models = [
            model.name for model in models
            if 'generateContent' in model.supported_generation_methods
        ]
        
        # Remove 'models/' prefix if present
        available_models = [
            m.replace('models/', '') if m.startswith('models/') else m
            for m in available_models
        ]
        
        return available_models
    except Exception as e:
        return []


def initialize_gemini():
    """Initialize the Gemini AI client with fallback model support."""
    api_key = get_gemini_api_key()
    
    if not api_key:
        st.error("""
        🔑 **Gemini API Key Not Found**
        
        Please add your Gemini API key:
        - **Streamlit Cloud**: Add `GEMINI_API_KEY` in Secrets
        - **Local**: Create `.env` file with `GEMINI_API_KEY=your_key`
        
        Get your API key from: https://makersuite.google.com/app/apikey
        """)
        st.stop()
    
    genai.configure(api_key=api_key)
    
    # Try primary model, then fallback models
    models_to_try = [GEMINI_MODEL] + FALLBACK_MODELS
    
    for idx, model_name in enumerate(models_to_try):
        try:
            # Initialize model without testing (test happens during actual use)
            model = genai.GenerativeModel(model_name)
            if idx > 0:  # Not the first (primary) model
                st.warning(f"⚠️ Using fallback model: {model_name}")
            return model
        except Exception as e:
            # Log the error for debugging
            print(f"Failed to initialize model '{model_name}': {str(e)}")
            
            if idx == len(models_to_try) - 1:  # Last model failed
                # Show error with available models
                available = list_available_models()
                
                error_msg = f"""
                ❌ **Failed to initialize Gemini model**
                
                Tried models: {', '.join(models_to_try)}
                
                Last error: {str(e)}
                """
                
                if available:
                    error_msg += f"""
                    
                **Available models for your API key:**
                {', '.join(available[:10])}
                
                Try editing `app.py` line 70 and set:
                ```python
                GEMINI_MODEL = "{available[0]}"
                ```
                    """
                
                error_msg += """
                
                Please check:
                1. Your API key is valid
                2. You have access to Gemini API
                3. The model is available in your region
                
                Get your API key from: https://makersuite.google.com/app/apikey
                """
                
                st.error(error_msg)
                st.stop()
            continue
    
    return genai.GenerativeModel(GEMINI_MODEL)  # Fallback return


def construct_rag_prompt(question: str, documents: Dict) -> str:
    """
    Construct RAG prompt with document context.
    
    Args:
        question: User's question
        documents: Dictionary of uploaded documents
        
    Returns:
        Formatted prompt string
    """
    if not documents:
        return f"""
        You are a helpful assistant. The user has not uploaded any documents yet.
        
        Question: {question}
        
        Please inform the user that they need to upload documents first, and then you can help answer questions about them.
        """
    
    # Build context from all documents
    context_parts = []
    for doc_name, doc_data in documents.items():
        context_parts.append(f"""
        DOCUMENT: {doc_name}
        TYPE: {doc_data['type']}
        CONTENT:
        {doc_data['content'][:50000]}  # Limit content per document
        ---
        """)
    
    context = "\n\n".join(context_parts)
    
    prompt = f"""
    You are a helpful assistant specialized in answering questions based on uploaded documents.
    
    Here are the documents available:
    
    {context}
    
    INSTRUCTIONS:
    1. Answer the user's question based ONLY on the provided documents.
    2. If the answer is not in the documents, clearly state that.
    3. Be specific and cite which document (and page number if applicable) your information comes from.
    4. For citations, use this format: [Document Name · p.X] or [Document Name · line X]
    5. Provide clear, well-structured answers with bullet points when appropriate.
    
    QUESTION: {question}
    
    Answer:
    """
    
    return prompt


def parse_citations(response_text: str, documents: Dict) -> List[str]:
    """
    Parse citations from Gemini response.
    
    Args:
        response_text: The response text from Gemini
        documents: Dictionary of uploaded documents
        
    Returns:
        List of citation strings
    """
    citations = []
    
    # Pattern to match citations like [Document Name · p.12] or [Document Name · line 45]
    citation_pattern = r'\[([^\]]+?)\s*·\s*(p\.|page|line)\s*(\d+)\]'
    matches = re.findall(citation_pattern, response_text)
    
    for doc_name, prefix, number in matches:
        citations.append(f"{doc_name} · {prefix}{number}")
    
    # Also look for document name mentions
    for doc_name in documents.keys():
        if doc_name.lower() in response_text.lower() and doc_name not in [c.split(' · ')[0] for c in citations]:
            citations.append(doc_name)
    
    return list(set(citations))


# =============================================================================
# SIDEBAR COMPONENTS
# =============================================================================

def render_sidebar_header():
    """Render the sidebar header with logo and title."""
    st.markdown("""
    <div style="padding: 1.5rem; border-bottom: 1px solid #1e293b;">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <div style="width: 2.25rem; height: 2.25rem; border-radius: 0.75rem; 
                        background: linear-gradient(135deg, #818cf8, #6366f1, #8b5cf6);
                        display: flex; align-items: center; justify-content: center;
                        box-shadow: 0 4px 15px rgba(99, 102, 241, 0.3);">
                <svg xmlns="http://www.w3.org/2000/svg" width="1.25rem" height="1.25rem" 
                     viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2" 
                     stroke-linecap="round" stroke-linejoin="round">
                    <path d="M12 3v3M12 18v3M3 12h3M18 12h3M5.6 5.6l2.1 2.1M16.3 16.3l2.1 2.1M5.6 18.4l2.1-2.1M16.3 7.7l2.1-2.1"/>
                </svg>
            </div>
            <div>
                <h1 style="color: #f1f5f9; font-size: 1rem; font-weight: 600; margin: 0; line-height: 1.2;">
                    Document Library
                </h1>
                <p style="color: #64748b; font-size: 0.75rem; margin: 0;">Manage your knowledge base</p>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)


def render_file_uploader():
    """Render the file upload section."""
    st.markdown('<div style="padding: 1.25rem 1.25rem 0;">', unsafe_allow_html=True)
    
    uploaded_files = st.file_uploader(
        label="Drop files here or browse",
        type=["pdf", "txt", "csv", "docx"],
        accept_multiple_files=True,
        label_visibility="collapsed",
        help=f"Supports PDF, TXT, CSV, DOCX — up to {MAX_FILE_SIZE_MB}MB"
    )
    
    st.markdown('</div>', unsafe_allow_html=True)
    
    return uploaded_files


def render_document_list():
    """Render the list of uploaded documents."""
    if "documents" not in st.session_state or not st.session_state.documents:
        return
    
    st.markdown(f"""
    <div style="padding: 1.5rem 1.25rem 0.5rem; display: flex; align-items: center; justify-content: space-between;">
        <h2 style="font-size: 0.75rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.05em; color: #64748b; margin: 0;">
            Uploaded Documents
        </h2>
        <span style="font-size: 0.75rem; color: #64748b; background: rgba(30, 41, 59, 0.7);
                    padding: 0.125rem 0.5rem; border-radius: 9999px;">
            {len(st.session_state.documents)}
        </span>
    </div>
    """, unsafe_allow_html=True)
    
    # Render each document
    for doc_name, doc_data in list(st.session_state.documents.items()):
        file_color = get_file_icon_color(doc_data['type'])
        file_icon = get_file_icon_svg(doc_data['type'])
        
        # Container for each document item
        st.markdown(f"""
        <div style="display: flex; align-items: center; gap: 0.75rem; padding: 0.75rem;
                    border-radius: 0.75rem; transition: background-color 0.2s ease;"
                    onmouseover="this.style.backgroundColor='rgba(30, 41, 59, 0.6)'"
                    onmouseout="this.style.backgroundColor='transparent'">
            <div style="width: 2rem; height: 2rem; border-radius: 0.5rem; flex-shrink: 0;
                        background: rgba(244, 63, 94, 0.1) if '{file_color}' == 'rose' else
                                   rgba(14, 165, 233, 0.1) if '{file_color}' == 'sky' else
                                   rgba(16, 185, 129, 0.1) if '{file_color}' == 'emerald' else
                                   rgba(59, 130, 246, 0.1);
                        display: flex; align-items: center; justify-content: center;">
                <span style="color: rgb(244, 63, 94) if '{file_color}' == 'rose' else
                             rgb(14, 165, 233) if '{file_color}' == 'sky' else
                             rgb(16, 185, 129) if '{file_color}' == 'emerald' else
                             rgb(59, 130, 246);
                             display: flex; align-items: center; justify-content: center;
                             width: 1.25rem; height: 1.25rem;">
                    {file_icon}
                </span>
            </div>
            <div style="flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 0.25rem;">
                <p style="font-size: 0.875rem; font-weight: 500; color: #e2e8f0; margin: 0;
                          overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">
                    {doc_name}
                </p>
                <div style="display: flex; align-items: center; gap: 0.5rem;">
                    <span style="width: 0.375rem; height: 0.375rem; border-radius: 50%;
                                 background: rgb(52, 211, 153);"></span>
                    <span style="font-size: 0.75rem; color: rgb(52, 211, 153); font-weight: 500;">Ready</span>
                    <span style="font-size: 0.75rem; color: #475569;">·</span>
                    <span style="font-size: 0.75rem; color: #64748b;">{doc_data['size']}</span>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Create columns for layout (icon + name, delete button)
        col1, col2 = st.columns([11, 1])
        
        with col2:
            # Delete button
            delete_button_key = f"delete_{doc_name}"
            st.markdown(get_delete_button_html(delete_button_key), unsafe_allow_html=True)
            
            if st.button("🗑️", key=delete_button_key, help="Delete document",
                        use_container_width=False):
                del st.session_state.documents[doc_name]
                st.rerun()
        
        st.markdown('<div style="height: 0.375rem;"></div>', unsafe_allow_html=True)


def render_sidebar_footer():
    """Render the sidebar footer with user info."""
    st.markdown("""
    <div style="margin-top: auto; padding: 1rem 1.25rem; border-top: 1px solid #1e293b; 
                display: flex; align-items: center; gap: 0.75rem;">
        <div style="width: 2rem; height: 2rem; border-radius: 50%; background: #334155; 
                    display: flex; align-items: center; justify-content: center; 
                    font-size: 0.75rem; font-weight: 600; color: #e2e8f0;">
            HX
        </div>
        <div style="flex: 1; min-width: 0;">
            <p style="font-size: 0.875rem; font-weight: 500; color: #e2e8f0; margin: 0; 
                      overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">
                Hxmble Bee
            </p>
            <p style="font-size: 0.75rem; color: #64748b; margin: 0;">Pro plan</p>
        </div>
    </div>
    """, unsafe_allow_html=True)


def render_sidebar():
    """Render the complete sidebar."""
    with st.sidebar:
        render_sidebar_header()
        
        # File upload
        uploaded_files = render_file_uploader()
        
        # Process newly uploaded files
        if uploaded_files:
            for file in uploaded_files:
                if file.name not in st.session_state.get("documents", {}):
                    with st.spinner(f"Processing {file.name}..."):
                        doc_info = process_uploaded_file(file)
                        if doc_info:
                            if "documents" not in st.session_state:
                                st.session_state.documents = {}
                            st.session_state.documents[file.name] = doc_info
        
        # Document list
        render_document_list()
        
        # Footer
        render_sidebar_footer()


# =============================================================================
# MAIN CHAT INTERFACE
# =============================================================================

def render_chat_header():
    """Render the chat header."""
    doc_count = len(st.session_state.get("documents", {}))
    
    st.markdown(f"""
    <div style="display: flex; align-items: center; justify-content: space-between; 
                padding: 1rem 1.5rem; border-bottom: 1px solid #1e293b; 
                background: rgba(15, 23, 42, 0.8); backdrop-filter: blur(10px);">
        <div style="display: flex; align-items: center; gap: 0.75rem;">
            <div style="width: 2.5rem; height: 2.5rem; border-radius: 0.75rem; 
                        background: linear-gradient(135deg, #818cf8, #6366f1, #8b5cf6);
                        display: flex; align-items: center; justify-content: center;
                        box-shadow: 0 0 0 1px rgba(99, 102, 241, 0.25), 0 8px 30px -8px rgba(99, 102, 241, 0.4);">
                <svg xmlns="http://www.w3.org/2000/svg" width="1.25rem" height="1.25rem" 
                     viewBox="0 0 24 24" fill="none" stroke="white" stroke-width="2" 
                     stroke-linecap="round" stroke-linejoin="round">
                    <path d="M12 2l2.39 4.84L20 8l-4 3.9.94 5.5L12 14.77 7.06 17.4 8 11.9 4 8l5.61-1.16L12 2z"/>
                </svg>
            </div>
            <div>
                <h1 style="font-size: 1.125rem; font-weight: 600; color: #f1f5f9; margin: 0;">
                    Chat With Me
                </h1>
                <p style="font-size: 0.75rem; color: #64748b; margin: 0; display: flex; align-items: center; gap: 0.375rem;">
                    <span style="width: 0.375rem; height: 0.375rem; border-radius: 50%; 
                                 background: rgb(52, 211, 153);"></span>
                    AI ready · {doc_count} document{'' if doc_count == 1 else 's'} loaded
                </p>
            </div>
        </div>
        <div style="display: flex; align-items: center; gap: 0.5rem;">
    """, unsafe_allow_html=True)
    
    # New chat button
    if st.button("🔄 New Chat", key="new_chat", help="Start a new conversation"):
        st.session_state.messages = [{"role": "assistant", "content": "Hello! I have read your documents. What would you like to know?"}]
        st.rerun()
    
    st.markdown("</div></div>", unsafe_allow_html=True)


def render_chat_messages():
    """Render the chat message history."""
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {"role": "assistant", "content": "Hello! I have read your documents. What would you like to know?"}
        ]
    
    # Display chat messages
    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            
            # Display citations for assistant messages
            if message["role"] == "assistant" and "citations" in message:
                if message["citations"]:
                    st.markdown("**Sources:**")
                    for citation in message["citations"]:
                        st.markdown(f"📄 {citation}")


def render_chat_input(model):
    """Render the chat input and handle user messages."""
    if prompt := st.chat_input("Ask anything about your documents..."):
        # Add user message to chat history
        st.session_state.messages.append({"role": "user", "content": prompt})
        
        # Display user message
        with st.chat_message("user"):
            st.markdown(prompt)
        
        # Generate assistant response
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                # Construct RAG prompt
                rag_prompt = construct_rag_prompt(
                    prompt, 
                    st.session_state.get("documents", {})
                )
                
                # Generate response with streaming
                response_placeholder = st.empty()
                full_response = ""
                
                try:
                    response = model.generate_content(
                        rag_prompt,
                        stream=True
                    )
                    
                    for chunk in response:
                        if chunk.text:
                            full_response += chunk.text
                            response_placeholder.markdown(full_response + "▌")
                    
                    response_placeholder.markdown(full_response)
                    
                    # Parse citations
                    citations = parse_citations(
                        full_response, 
                        st.session_state.get("documents", {})
                    )
                    
                    if citations:
                        st.markdown("**Sources:**")
                        for citation in citations:
                            st.markdown(f"📄 {citation}")
                    
                    # Add assistant response to chat history
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": full_response,
                        "citations": citations if citations else []
                    })
                    
                except Exception as e:
                    error_msg = f"Error generating response: {str(e)}"
                    st.error(error_msg)
                    st.session_state.messages.append({
                        "role": "assistant",
                        "content": error_msg
                    })


def render_disclaimer():
    """Render the disclaimer text."""
    st.markdown("""
    <p class="disclaimer">
        Chat With Me may produce inaccurate information. Always verify critical answers.
    </p>
    """, unsafe_allow_html=True)


# =============================================================================
# MAIN APP
# =============================================================================

def main():
    """Main application entry point."""
    # Inject custom CSS
    inject_custom_css()
    
    # Initialize session state
    if "documents" not in st.session_state:
        st.session_state.documents = {}
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {"role": "assistant", "content": "Hello! I have read your documents. What would you like to know?"}
        ]
    
    # Initialize Gemini
    model = initialize_gemini()
    
    # Render sidebar
    render_sidebar()
    
    # Render main chat interface
    render_chat_header()
    render_chat_messages()
    render_chat_input(model)
    render_disclaimer()


if __name__ == "__main__":
    main()
