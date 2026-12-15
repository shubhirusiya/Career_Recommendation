"""Resume text extraction and transparent skill extraction for CareerAI."""
from pathlib import Path
import re
import io

MAX_BYTES = 5 * 1024 * 1024
MAX_TEXT_CHARS = 30000

SKILL_TERMS = {
    "Python": ["python"], "C++": ["c++", "cpp"], "Java": ["java"],
    "SQL": ["sql", "mysql", "postgresql", "postgres", "sqlite"],
    "Excel": ["excel", "spreadsheets"], "Power BI": ["power bi", "powerbi"],
    "Data Analysis": ["data analysis", "data analytics", "pandas", "data cleaning"],
    "Machine Learning": ["machine learning", "scikit-learn", "sklearn", "tensorflow", "pytorch"],
    "Deep Learning": ["deep learning", "neural network", "keras"],
    "NLP": ["natural language processing", "nlp", "text classification", "tokenization"],
    "Communication": ["communication", "presentation", "stakeholder"],
    "Problem Solving": ["problem solving", "problem-solving", "analytical thinking"],
    "Leadership": ["leadership", "team lead", "mentored"],
    "Statistics": ["statistics", "statistical analysis", "hypothesis testing"],
    "Networking": ["networking", "tcp/ip", "dns", "routing"],
    "Web Development": ["html", "css", "javascript", "react", "fastapi", "django"],
    "Cloud": ["aws", "azure", "gcp", "cloud computing"],
    "Git": ["git", "github", "version control"],
    "Communication": ["communication", "presentation", "stakeholder management"],
    "Design": ["figma", "ui/ux", "user experience", "wireframe"],
    "Cybersecurity": ["cybersecurity", "penetration testing", "owasp", "security audit"],
    "Financial Analysis": ["financial analysis", "financial modeling", "valuation", "accounting"],
    "Business Knowledge": ["business analysis", "requirements gathering", "market research"],
    "Creativity": ["creative", "design thinking", "ideation"],
}

def _extract_pdf(data: bytes):
    import fitz
    doc = fitz.open(stream=data, filetype="pdf")
    pages = []
    for page in doc:
        text = page.get_text("text") or ""
        # Image-only/scanned pages may have no text; OCR is attempted if configured.
        if len(text.strip()) < 20:
            # OCR is optional. pytesseract is only a Python wrapper; the separate
            # Tesseract executable must also be installed for scanned PDFs.
            try:
                import pytesseract
                from PIL import Image
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                image = Image.open(io.BytesIO(pix.tobytes("png")))
                text = pytesseract.image_to_string(image)
            except Exception:
                # Preserve empty text; extract_resume will return an actionable
                # message rather than hiding the OCR failure behind a vague error.
                text = text or ""
        pages.append(text)
    return "\n".join(pages)

def _spacy_skill_matches(text: str):
    """PhraseMatcher-based skill detection using a lightweight spaCy English pipeline."""
    try:
        import spacy
        from spacy.matcher import PhraseMatcher
        nlp = spacy.blank("en")
        matcher = PhraseMatcher(nlp.vocab, attr="LOWER")
        patterns = {}
        for skill, aliases in SKILL_TERMS.items():
            patterns[skill] = [nlp.make_doc(alias) for alias in aliases]
        for skill, docs in patterns.items():
            if docs:
                matcher.add(skill, docs)
        doc = nlp(text[:MAX_TEXT_CHARS])
        return {nlp.vocab.strings[match_id] for match_id, start, end in matcher(doc)}
    except Exception:
        return set()

def extract_resume(file_name: str, data: bytes):
    if len(data) > MAX_BYTES:
        raise ValueError("Resume must be 5 MB or smaller.")
    ext = Path(file_name).suffix.lower()
    if ext == ".pdf":
        text = _extract_pdf(data)
    elif ext == ".docx":
        from docx import Document
        doc = Document(io.BytesIO(data))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        tables = [" ".join(cell.text for cell in row.cells) for table in doc.tables for row in table.rows]
        text = "\n".join(paragraphs + tables)
    elif ext == ".txt":
        text = data.decode("utf-8", errors="replace")
    else:
        raise ValueError("Unsupported file type. Upload PDF, DOCX, or TXT.")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()[:MAX_TEXT_CHARS]
    if not text:
        if ext == ".pdf":
            raise ValueError("No selectable text was found in this PDF. It may be a scanned/image-only PDF. Try exporting/downloading a text-based PDF, upload a DOCX/TXT file, or install the Tesseract OCR application (the Python package alone is not enough). You can also paste the resume text into the text box.")
        raise ValueError("No readable text found in this file. Please try another file or paste the resume text manually.")
    lower = text.lower()
    skills = sorted(_spacy_skill_matches(text))
    # Regex fallback keeps skill extraction usable if spaCy is not installed.
    for skill, aliases in SKILL_TERMS.items():
        if any(re.search(r"(?<!\w)" + re.escape(alias.lower()) + r"(?!\w)", lower) for alias in aliases) and skill not in skills:
            skills.append(skill)
    # Best-effort contact and section extraction; this is not a validated parser.
    email = re.search(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", text, re.I)
    phone = re.search(r"(?<!\d)(?:\+?\d[\d ()-]{8,}\d)(?!\d)", text)
    sections = {}
    for label, pattern in {
        "education": r"(?im)^(education|academic background|academics)\s*:?\s*$",
        "experience": r"(?im)^(experience|work experience|internship|professional experience)\s*:?\s*$",
        "projects": r"(?im)^(projects|personal projects|academic projects)\s*:?\s*$",
        "certifications": r"(?im)^(certifications|certificates)\s*:?\s*$",
    }.items():
        match = re.search(pattern, text)
        if match:
            sections[label] = True
    return {
        "file_name": Path(file_name).name, "text": text, "character_count": len(text),
        "skills": skills, "email_detected": bool(email), "phone_detected": bool(phone),
        "sections_detected": list(sections.keys()),
        "parser_note": "Text extraction and keyword-based skill detection. Verify extracted skills before relying on them."
    }
