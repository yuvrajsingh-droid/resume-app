from flask import Flask, render_template, request, send_file
from fpdf import FPDF
import PyPDF2
import io
import re

app = Flask(__name__)

# --- RESUME BUILDER LOGIC ---
class PDF(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 15)
        self.cell(0, 10, 'Resume', 0, 1, 'C')

def create_resume(data):
    pdf = PDF()
    pdf.add_page()
    pdf.set_font("Arial", size=12)
    
    # Format 1: Clean & Professional
    pdf.set_font("Arial", 'B', 16)
    pdf.cell(0, 10, data['name'], ln=True, align='L')
    pdf.set_font("Arial", size=12)
    pdf.cell(0, 10, f"Email: {data['email']}", ln=True, align='L')
    pdf.line(10, 35, 200, 35)
    
    pdf.ln(10)
    pdf.set_font("Arial", 'B', 14)
    pdf.cell(0, 10, "Skills", ln=True)
    pdf.set_font("Arial", size=12)
    pdf.multi_cell(0, 10, data['skills'])
    
    pdf.ln(5)
    pdf.set_font("Arial", 'B', 14)
    pdf.cell(0, 10, "Experience", ln=True)
    pdf.set_font("Arial", size=12)
    pdf.multi_cell(0, 10, data['experience'])
    
    # Save to a bytes buffer instead of disk for free hosting compatibility
    pdf_bytes = pdf.output(dest='S').encode('latin-1')
    return io.BytesIO(pdf_bytes)

# --- ATS CHECKER LOGIC ---
def calculate_ats_score(resume_text, job_desc):
    # Extremely basic MVP logic: Keyword matching
    resume_words = set(re.findall(r'\b\w+\b', resume_text.lower()))
    jd_words = set(re.findall(r'\b\w+\b', job_desc.lower()))
    
    # Remove common stop words (simplified)
    stop_words = {'and', 'the', 'to', 'a', 'of', 'in', 'is', 'for', 'with'}
    jd_keywords = jd_words - stop_words
    
    match_count = sum(1 for word in jd_keywords if word in resume_words)
    score = int((match_count / len(jd_keywords)) * 100) if jd_keywords else 0
    
    missing_keywords = list(jd_keywords - resume_words)[:5] # Top 5 missing
    
    return score, missing_keywords

# --- ROUTES ---
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/build', methods=['POST'])
def build_resume():
    data = request.form
    pdf_buffer = create_resume(data)
    return send_file(pdf_buffer, as_attachment=True, download_name="Resume.pdf", mimetype='application/pdf')

@app.route('/check', methods=['POST'])
def check_ats():
    job_desc = request.form['job_desc']
    file = request.files['resume_pdf']
    
    # Extract text from PDF
    pdf_reader = PyPDF2.PdfReader(file)
    resume_text = ""
    for page in pdf_reader.pages:
        resume_text += page.extract_text()
        
    score, missing = calculate_ats_score(resume_text, job_desc)
    
    # For MVP, returning simple text. In a full app, render a results HTML page.
    return f"<h1>ATS Score: {score}%</h1><p><b>Missing Keywords (Add these to upgrade):</b> {', '.join(missing)}</p><a href='/'>Go Back</a>"

if __name__ == '__main__':
    app.run(debug=True)