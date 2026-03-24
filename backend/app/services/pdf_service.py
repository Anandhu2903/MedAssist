import pdfplumber

def extract_text_from_pdf(file_path: str) -> str:
    extracted_text = ""

    with pdfplumber.open(file_path) as pdf:
        for page in pdf.pages:
            extracted_text += page.extract_text() + "\n"

    return extracted_text