import streamlit as st

# top of app.py
from src.resume_parser import extract_text_from_pdf
from src.job_api import fetch_linkedin_jobs, fetch_naukri_jobs
from src.openai_client import ask_openai


st.set_page_config(page_title="AI Based Job Recommendation System", layout="wide")
st.title("🤖✨ AI Job Recommender")
st.markdown("Upload your resume and get personalized job recommendations powered by AI!")

# --- helper UI styles
CARD_STYLE = "border-radius:10px; padding:12px; font-size:15px;"
DARK_CARD = CARD_STYLE + "background-color:#111111; color:white;"
LIGHT_CARD = CARD_STYLE + "background-color:#f0f0f0; color:black;"

# file uploader
uploaded_file = st.file_uploader("Upload your resume (PDF only)", type=["pdf"])

# keep state for keywords and jobs so button clicks work reliably
if "search_keywords" not in st.session_state:
    st.session_state.search_keywords = None
if "linkedin_jobs" not in st.session_state:
    st.session_state.linkedin_jobs = []
if "naukri_jobs" not in st.session_state:
    st.session_state.naukri_jobs = []

if uploaded_file:
    # 1) Extract text
    with st.spinner("Extracting text from your resume..."):
        try:
            resume_text = extract_text_from_pdf(uploaded_file)
        except Exception as e:
            st.error(f"Failed to extract resume text: {e}")
            resume_text = None

    if resume_text:
        # 2) Summarize, analyze gaps, roadmap (wrapped in try/except)
        try:
            with st.spinner("Summarizing your resume..."):
                summary = ask_openai(
                    f"Summarize this resume highlighting key skills and experiences:\n\n{resume_text}",
                    max_tokens=500,
                )

            with st.spinner("Finding skill gaps..."):
                gaps = ask_openai(
                    f"Analyze this resume and highlight missing skills, certifications, and experience needed for better job opportunities:\n\n{resume_text}",
                    max_tokens=400,
                )

            with st.spinner("Creating future roadmap..."):
                roadmap = ask_openai(
                    "Based on this resume, suggest a future roadmap to improve this person's career prospects (skills to learn, certifications needed, industry exposure):\n\n"
                    + resume_text,
                    max_tokens=400,
                )
        except Exception as e:
            st.error(f"OpenAI request failed: {e}")
            summary = gaps = roadmap = "N/A (error during AI call)"

        # Display results
        st.markdown("---")
        st.header("Resume Summary")
        st.markdown(f"<div style='{DARK_CARD}'>{summary}</div>", unsafe_allow_html=True)

        st.markdown("---")
        st.header("Skill Gaps & Missing Areas")
        st.markdown(f"<div style='{DARK_CARD}'>{gaps}</div>", unsafe_allow_html=True)

        st.markdown("---")
        st.header("Future Roadmap & Preparation Strategy")
        st.markdown(f"<div style='{LIGHT_CARD}'>{roadmap}</div>", unsafe_allow_html=True)

        st.success("✅ Analysis completed successfully!")

        # Button to get keywords (store in session_state)
        if st.button("Generate Job Keywords"):
            try:
                with st.spinner("Generating job keywords..."):
                    keywords = ask_openai(
                        "Based on this resume, generate a list of 5 relevant job search keywords or job titles that would help in finding suitable job opportunities.\n\nResume:\n"
                        + resume_text,
                        max_tokens=100,
                    )
                # normalize the keywords into a comma-separated string
                cleaned = keywords.replace("\n", ",").replace("  ", " ").strip()
                # remove duplicate commas/spaces
                cleaned = ",".join([k.strip() for k in cleaned.split(",") if k.strip()])
                st.session_state.search_keywords = cleaned
                st.success(f"Extracted Job Keywords: {cleaned}")
            except Exception as e:
                st.error(f"Failed to extract keywords: {e}")

        # If we have keywords, let the user fetch jobs
        if st.session_state.get("search_keywords"):
            st.markdown("---")
            st.header("Job Search Controls")
            if st.button("Fetch Jobs from LinkedIn & Naukri"):
                keywords_to_search = st.session_state.search_keywords
                with st.spinner("Fetching jobs from LinkedIn and Naukri..."):
                    try:
                        st.session_state.linkedin_jobs = fetch_linkedin_jobs(keywords_to_search, rows=20)
                    except Exception as e:
                        st.error(f"LinkedIn fetch failed: {e}")
                        st.session_state.linkedin_jobs = []
                    try:
                        st.session_state.naukri_jobs = fetch_naukri_jobs(keywords_to_search, rows=20)
                    except Exception as e:
                        st.error(f"Naukri fetch failed: {e}")
                        st.session_state.naukri_jobs = []

        # Display LinkedIn jobs
        st.markdown("---")
        st.header("Top LinkedIn Jobs (USA)")
        if st.session_state.linkedin_jobs:
            for job in st.session_state.linkedin_jobs:
                st.markdown(f"**{job.get('title','-')}** at *{job.get('companyName','-')}*")
                st.markdown(f"📍 {job.get('location','-')}")
                link = job.get("link")
                if link:
                    st.markdown(f"🔗 [View Job]({link})")
                st.markdown("---")
        else:
            st.warning("No jobs found on LinkedIn or you haven't fetched them yet.")

        # Display Naukri jobs
        st.markdown("---")
        st.header("Top Naukri Jobs (India)")
        if st.session_state.naukri_jobs:
            for job in st.session_state.naukri_jobs:
                st.markdown(f"**{job.get('title','-')}** at *{job.get('companyName','-')}*")
                st.markdown(f"📍 {job.get('location','-')}")
                link = job.get("link")
                if link:
                    st.markdown(f"🔗 [View Job]({link})")
                st.markdown("---")
        else:
            st.warning("No jobs found on Naukri or you haven't fetched them yet.")
else:
    st.info("Upload a PDF resume to start the analysis.")
