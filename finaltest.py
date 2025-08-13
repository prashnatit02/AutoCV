import os
import pathlib
import fitz  # PyMuPDF
import docx
import json
import pandas as pd
import re
import streamlit as st
import matplotlib.pyplot as plt
import seaborn as sns
import google.generativeai as genai


genai.configure(api_key="AIzaSyCA5l7cG6CfqvRrSZpLqwOzv5yVuvD2DS0")
model = genai.GenerativeModel("gemini-1.5-flash")


resume_dir = pathlib.Path("C:/Users/2149527/OneDrive - Cognizant/Desktop/Resume_Analyser")

def extract_text_from_pdf(file_path):
    text = ""
    with fitz.open(file_path) as doc:
        for page in doc:
            text += page.get_text()
    return text


def extract_text_from_docx(file_path):
    doc = docx.Document(file_path)
    return "\n".join([para.text for para in doc.paragraphs])


def analyze_resume(resume_text, job_role):
    prompt = f"""
You are a resume analyzer. Your task is to evaluate a candidate's resume: {resume_text}
based on the provided job role: "{job_role}".
Return the output in the following JSON format:

1) Personal_Information: Extract the candidate’s name, email, and phone number ,also keep the tag like name=xxx, email=xxx, phonenumber=xxx in string.
2) Primary_Skill_Set: Extract and list the key skills that explicitly align with the job description. If no clear match is found, return the message: 'No primary skill matched.' While identifying primary skills, do not factor in the candidate's experience level—focus solely on skill relevance in string.
3) Secondary_Skill_Set: List additional skills that are present in the resume but not directly related to the job description in string .
4) Certification: Mention any certifications found in the resume. If none are present, mark as no certification mention in string .
5) Rating:
   Provide a rating out of 10 based on the following strict criteria:
   - Experience:
     If the candidate has less than 70% of the required experience mentioned in the job description, the rating must not exceed 5, regardless of other strengths.
     If the experience is between 70% and 100%, deduct proportionally.
   - Skill Set:
     If any of the key skills listed in the job description are missing from the resume, the rating must be further reduced and must not exceed 4, even if the experience is sufficient and if its mention like developer then you need to look for developer, else with key word .
   - Certifications:
     Consider certifications as a bonus, but they cannot compensate for missing experience or key skills and please explacitly give rating in integer.
6) Job_Profile_Summary_Relevance: Extract and summarize the parts of the candidate’s profile that are most relevant to the job description.
7) Suggestive_Profile: Suggest alternative job roles that may better suit the candidate based on their experience, skills, and certifications in string.
"""
    response = model.generate_content(prompt)
    response_text = response.text.strip()

    match = re.search(r"\{.*\}", response_text, re.DOTALL)
    json_str = match.group(0) if match else response_text

    try:
        return json.loads(json_str)
    except json.JSONDecodeError:
        return {"Error": "Failed to parse JSON", "Raw_Response": response_text}


st.title("Resume Analyzer")
job_role = st.text_area("Enter Job Role Description", height=100)

if job_role and st.button("Analyze Resumes"):
    results = []
    for file_path in resume_dir.iterdir():
        if file_path.suffix.lower() in [".pdf", ".docx"]:
            st.write(f"Processing: {file_path.name}")
            try:
                if file_path.suffix.lower() == ".pdf":
                    resume_text = extract_text_from_pdf(file_path)
                else:
                    resume_text = extract_text_from_docx(file_path)

                analysis = analyze_resume(resume_text, job_role)
                analysis["File_Name"] = file_path.name
                results.append(analysis)
            except Exception as e:
                results.append({"File_Name": file_path.name, "Error": str(e)})

    df = pd.DataFrame(results)

    if "Rating" in df.columns:
        df["Overall_Fit_For_Job"] = df["Rating"].apply(
            lambda x: "Excellent Matched" if x > 8 else ("Matched with Job Profile" if x > 3 else "Not Matched with Job Profile")
        )

        st.subheader("Analysis Results")
        st.dataframe(df)

        st.subheader("Rating Distribution")
        fig, ax = plt.subplots()
        sns.histplot(df["Rating"], bins=10, kde=True, ax=ax)
        st.pyplot(fig)

        st.subheader("Job Fit Categorization")
        fit_counts = df["Overall_Fit_For_Job"].value_counts()
        fig2, ax2 = plt.subplots()
        ax2.pie(fit_counts, labels=fit_counts.index, autopct="%1.1f%%", startangle=90)
        ax2.axis("equal")
        st.pyplot(fig2)

        st.download_button("Download Results as CSV", df.to_csv(index=False), file_name="resume_analysis_results.csv", mime="text/csv")
    else:
        st.warning("API key limit exceed")
