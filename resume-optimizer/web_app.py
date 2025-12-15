# web_app.py - Streamlit Web Application for ATS Resume Optimizer
# Deploy this to Streamlit Cloud for a self-service product

import streamlit as st
from io import BytesIO
import os

# Import our modules
from api_integration import ResumeOptimizer, AIManager
from pdf_report_generator import ATSReportGenerator

# Page config
st.set_page_config(
    page_title="ATS Resume Optimizer",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #e94560;
        text-align: center;
        margin-bottom: 0.5rem;
    }
    .sub-header {
        font-size: 1.1rem;
        color: #666;
        text-align: center;
        margin-bottom: 2rem;
    }
    .score-box {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        border-radius: 15px;
        padding: 2rem;
        text-align: center;
        color: white;
    }
    .score-number {
        font-size: 4rem;
        font-weight: bold;
        color: #e94560;
    }
    .keyword-found {
        background-color: #d4edda;
        color: #155724;
        padding: 0.3rem 0.6rem;
        border-radius: 5px;
        margin: 0.2rem;
        display: inline-block;
    }
    .keyword-missing {
        background-color: #f8d7da;
        color: #721c24;
        padding: 0.3rem 0.6rem;
        border-radius: 5px;
        margin: 0.2rem;
        display: inline-block;
    }
    .stButton>button {
        background-color: #e94560;
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.5rem 2rem;
        font-weight: bold;
    }
    .stButton>button:hover {
        background-color: #ff6b8a;
    }
</style>
""", unsafe_allow_html=True)


def extract_text_from_file(uploaded_file):
    """Extract text from uploaded resume file."""
    file_type = uploaded_file.name.split('.')[-1].lower()

    if file_type == 'pdf':
        from PyPDF2 import PdfReader
        reader = PdfReader(uploaded_file)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text

    elif file_type == 'docx':
        import docx
        doc = docx.Document(uploaded_file)
        text = "\n".join([para.text for para in doc.paragraphs])
        return text

    elif file_type == 'txt':
        return uploaded_file.read().decode('utf-8')

    else:
        raise ValueError(f"Unsupported file type: {file_type}")


def main():
    # Header
    st.markdown('<p class="main-header">📄 ATS Resume Optimizer</p>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">Optimize your resume to beat Applicant Tracking Systems</p>', unsafe_allow_html=True)

    # Sidebar - Settings & Pricing
    with st.sidebar:
        st.header("⚙️ Settings")

        # API Configuration
        ai_provider = st.selectbox(
            "AI Provider",
            ["Auto (Best Available)", "Local (Ollama)", "OpenAI", "Anthropic Claude"],
            help="Local is free but requires Ollama. Cloud APIs are faster but cost money."
        )

        if "OpenAI" in ai_provider:
            openai_key = st.text_input("OpenAI API Key", type="password")
        elif "Anthropic" in ai_provider:
            anthropic_key = st.text_input("Anthropic API Key", type="password")
        else:
            openai_key = None
            anthropic_key = None

        st.divider()

        # Pricing Display
        st.header("💰 Pricing")
        st.markdown("""
        **Free Tier:** 1 analysis/day

        **Basic - $9/mo:**
        - 10 analyses/month
        - PDF reports

        **Pro - $29/mo:**
        - Unlimited analyses
        - Priority AI processing
        - Optimization suggestions

        **Enterprise:** Contact us
        """)

        st.divider()

        # Branding
        st.header("🏷️ Your Branding")
        business_name = st.text_input("Business Name", value="Resume Optimization Pro")
        contact_email = st.text_input("Contact Email", value="")

    # Main content - two columns
    col1, col2 = st.columns(2)

    with col1:
        st.header("📤 Upload Resume")
        resume_file = st.file_uploader(
            "Choose your resume file",
            type=['pdf', 'docx', 'txt'],
            help="Supported formats: PDF, DOCX, TXT"
        )

        if resume_file:
            st.success(f"✓ Uploaded: {resume_file.name}")

    with col2:
        st.header("📋 Job Description")
        job_description = st.text_area(
            "Paste the job description here",
            height=250,
            placeholder="Paste the complete job posting including requirements, responsibilities, and qualifications..."
        )

    # Analyze button
    st.divider()

    if st.button("🔍 Analyze & Optimize Resume", use_container_width=True, type="primary"):
        if not resume_file:
            st.error("Please upload your resume first.")
            return

        if len(job_description) < 50:
            st.error("Please paste a complete job description (at least 50 characters).")
            return

        # Extract resume text
        with st.spinner("Reading resume..."):
            try:
                resume_text = extract_text_from_file(resume_file)
            except Exception as e:
                st.error(f"Error reading resume: {e}")
                return

        # Initialize optimizer
        api_key = None
        provider = 'auto'
        if "OpenAI" in ai_provider and openai_key:
            api_key = openai_key
            provider = 'openai'
        elif "Anthropic" in ai_provider and anthropic_key:
            api_key = anthropic_key
            provider = 'anthropic'
        elif "Ollama" in ai_provider:
            provider = 'ollama'

        optimizer = ResumeOptimizer(api_key=api_key, provider=provider)

        # Run analysis
        with st.spinner("🤖 AI is analyzing your resume..."):
            try:
                analysis = optimizer.analyze_resume(resume_text, job_description)
            except Exception as e:
                st.error(f"Analysis failed: {e}")
                return

        # Run optimization
        with st.spinner("✨ Generating optimized content..."):
            try:
                missing_kw = analysis.get('missing_keywords', [])
                optimization = optimizer.optimize_resume(resume_text, job_description, missing_kw)
            except Exception as e:
                st.warning(f"Optimization partially failed: {e}")
                optimization = None

        # Store results in session
        st.session_state['analysis'] = analysis
        st.session_state['optimization'] = optimization
        st.session_state['resume_filename'] = resume_file.name
        st.session_state['business_name'] = business_name
        st.session_state['contact_email'] = contact_email

    # Display results
    if 'analysis' in st.session_state:
        analysis = st.session_state['analysis']
        optimization = st.session_state.get('optimization')

        st.divider()
        st.header("📊 Analysis Results")

        # Score display
        score = analysis.get('match_score', 0)

        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            st.markdown(f"""
            <div class="score-box">
                <div class="score-number">{score}%</div>
                <div>ATS Match Score</div>
            </div>
            """, unsafe_allow_html=True)

        # Score interpretation
        if score >= 80:
            st.success("🎯 Excellent match! Your resume is well-optimized for this position.")
        elif score >= 60:
            st.warning("⚡ Good match with room for improvement. See suggestions below.")
        elif score >= 40:
            st.warning("📝 Moderate match. Consider implementing the suggestions below.")
        else:
            st.error("⚠️ Low match. Significant revisions recommended.")

        # Summary
        st.subheader("📝 Summary")
        st.write(analysis.get('summary', 'No summary available.'))

        # Keywords
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("✅ Keywords Found")
            matched = analysis.get('matched_keywords', [])
            for kw in matched:
                st.markdown(f'<span class="keyword-found">{kw}</span>', unsafe_allow_html=True)

        with col2:
            st.subheader("❌ Missing Keywords")
            missing = analysis.get('missing_keywords', [])
            for kw in missing:
                st.markdown(f'<span class="keyword-missing">{kw}</span>', unsafe_allow_html=True)

        # Strengths & Gaps
        col1, col2 = st.columns(2)

        with col1:
            st.subheader("💪 Strengths")
            for s in analysis.get('strength_areas', []):
                st.write(f"✓ {s}")

        with col2:
            st.subheader("🔧 Areas to Improve")
            for g in analysis.get('gap_areas', []):
                st.write(f"• {g}")

        # Optimization results
        if optimization:
            st.divider()
            st.header("✨ Optimized Content")

            st.subheader("Professional Summary")
            st.info(optimization.get('professional_summary', 'Not available'))

            st.subheader("Optimized Experience Bullets")
            for i, item in enumerate(optimization.get('optimized_experience', []), 1):
                with st.expander(f"Bullet {i}"):
                    st.write("**Original:**", item.get('original', 'N/A'))
                    st.write("**Optimized:**", item.get('optimized', 'N/A'))
                    if item.get('keywords_added'):
                        st.write("**Keywords added:**", ", ".join(item['keywords_added']))

            st.subheader("Recommended Skills")
            skills = optimization.get('skills_section', {})
            if skills.get('technical'):
                st.write("**Technical:**", " | ".join(skills['technical']))
            if skills.get('tools'):
                st.write("**Tools:**", " | ".join(skills['tools']))
            if skills.get('soft_skills'):
                st.write("**Soft Skills:**", " | ".join(skills['soft_skills']))

        # Download PDF Report
        st.divider()
        st.header("📥 Download Report")

        if st.button("📄 Generate PDF Report", use_container_width=True):
            with st.spinner("Generating PDF..."):
                try:
                    generator = ATSReportGenerator(
                        st.session_state.get('business_name', 'Resume Optimization Pro'),
                        st.session_state.get('contact_email', '')
                    )
                    pdf_buffer = generator.generate_report(
                        analysis,
                        optimization,
                        st.session_state.get('resume_filename', 'Resume')
                    )

                    st.download_button(
                        label="⬇️ Download PDF Report",
                        data=pdf_buffer,
                        file_name="ATS_Optimization_Report.pdf",
                        mime="application/pdf",
                        use_container_width=True
                    )
                except Exception as e:
                    st.error(f"Error generating PDF: {e}")


if __name__ == "__main__":
    main()
