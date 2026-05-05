# Document Extraction Comparison

A side-by-side implementation of **Google Document AI** and **Amazon Textract** for OCR and structured document extraction — including full text, tables, form fields (key-value pairs), and Markdown/JSON output. Includes setup verification scripts for both providers.

---

## Features

**Google Document AI**
- Full text extraction with paragraph segmentation
- Table detection and structured extraction
- Entity recognition
- JSON + Markdown output
- Multi-format support: PDF, PNG, JPG, TIFF, GIF

**Amazon Textract**
- Full text extraction (page-by-page)
- Table detection with row/cell parsing
- Form key-value pair extraction with confidence scores
- Multi-page PDF support via PyMuPDF (300 DPI conversion)
- JSON + Markdown output

**Both**
- Config validation before execution
- Environment variable based credentials (no hardcoded keys)
- Setup verification scripts to test credentials independently

---

## Tech Stack

| Layer | Google | AWS |
|---|---|---|
| OCR Service | Google Document AI | Amazon Textract |
| SDK | google-cloud-documentai | boto3 |
| PDF Support | Native | PyMuPDF → PNG conversion |
| Auth | Service Account JSON | Access Key + Secret |
| Output | JSON + Markdown | JSON + Markdown |

---

## Project Structure

```
document-extraction-comparison/
│
├── google_document_ai.py   # Google Document AI extraction pipeline
├── google_setup.py         # Verify Google credentials before running
│
├── amazon_textract.py      # Amazon Textract extraction pipeline
├── amazon_setup.py         # Verify AWS credentials before running
│
├── sample_docs/            # Place input documents here
│
├── requirements.txt
├── .env.example            # Template for all credentials
├── .gitignore
├── LICENSE
└── README.md
```

---

## Getting Started

### 1. Clone the repository

```bash
git clone https://github.com/SyedWasifAli2136/document-extraction-comparison.git
cd document-extraction-comparison
```

### 2. Create a virtual environment

```bash
python -m venv venv
source venv/bin/activate        # On Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set up credentials

```bash
cp .env.example .env
# Fill in your Google and/or AWS credentials
```

---

## Google Document AI Setup

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Enable **Document AI API**
3. Create a **Document AI processor** (e.g. Document OCR)
4. Create a **Service Account** with `Document AI API User` role
5. Download the JSON key file — store it locally, **never commit it**
6. Add path to key file in `.env` as `GOOGLE_APPLICATION_CREDENTIALS`

**Verify setup:**
```bash
python google_setup.py
```

**Run extraction:**
```bash
python google_document_ai.py
```

Output: `extracted_data.json` + `extracted_data.md`

---

## Amazon Textract Setup

1. Go to [AWS Console → IAM](https://console.aws.amazon.com/iam)
2. Create an IAM user with `AmazonTextractFullAccess` policy
3. Generate access keys
4. Add to `.env` as `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY`

**Verify setup:**
```bash
python amazon_setup.py
```

**Run extraction:**
```bash
python amazon_textract.py
```

Output: `textract_output.json` + `textract_output.md`

---

## Output Format

Both pipelines produce:

**JSON output:**
```json
{
  "full_text": "...",
  "tables": [
    { "page": 1, "data": [["Col1", "Col2"], ["Val1", "Val2"]] }
  ],
  "key_value_pairs": [
    { "key": "Account Number", "value": "503201267", "confidence": 99.2, "page": 1 }
  ]
}
```

**Markdown output:** human-readable with full text, tables, and key-value pairs formatted cleanly.

---

## Security

> ⚠️ **Never commit credentials to GitHub.**
> - Google service account JSON key files must be kept local only
> - AWS access keys must stay in `.env` only
> - Both `.env` and `*.json` credential files are gitignored

---

## License

MIT License — see [LICENSE](LICENSE) for details.

---

*Built by [Syed Wasif Ali](https://github.com/SyedWasifAli2136) · AI Engineer*
