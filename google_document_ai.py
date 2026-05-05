from google.cloud import documentai_v1 as documentai
import json
import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ===== CONFIGURATION FROM .ENV FILE =====
PROJECT_ID = os.getenv("GCP_PROJECT_ID")
LOCATION = os.getenv("GCP_LOCATION")
PROCESSOR_ID = os.getenv("GCP_PROCESSOR_ID")
FILE_PATH = os.getenv("DOCUMENT_PATH")
SERVICE_ACCOUNT_KEY = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

# Set the service account credentials
if SERVICE_ACCOUNT_KEY:
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = SERVICE_ACCOUNT_KEY

def extract_text_from_document(project_id, location, processor_id, file_path):
    """
    Extract text from a document using Google Document AI
    """
    print(f"Processing document: {file_path}")
    
    # Initialize Document AI client
    opts = {"api_endpoint": f"{location}-documentai.googleapis.com"}
    client = documentai.DocumentProcessorServiceClient(client_options=opts)
    
    # Full resource name of the processor
    name = client.processor_path(project_id, location, processor_id)
    
    # Read the file into memory
    with open(file_path, "rb") as file:
        file_content = file.read()
    
    # Determine MIME type based on file extension
    mime_type_map = {
        '.pdf': 'application/pdf',
        '.png': 'image/png',
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.tiff': 'image/tiff',
        '.gif': 'image/gif'
    }
    file_ext = os.path.splitext(file_path)[1].lower()
    mime_type = mime_type_map.get(file_ext, 'application/pdf')
    
    # Configure the process request
    raw_document = documentai.RawDocument(
        content=file_content,
        mime_type=mime_type
    )
    
    request = documentai.ProcessRequest(
        name=name,
        raw_document=raw_document
    )
    
    # Process the document
    print("Sending request to Document AI...")
    result = client.process_document(request=request)
    document = result.document
    
    print(f"✓ Document processed successfully!")
    print(f"  Total pages: {len(document.pages)}")
    print(f"  Total characters: {len(document.text)}")
    
    return document

def save_to_json(document, output_file="extracted_data.json"):
    """
    Save extracted data to JSON file
    """
    data = {
        "full_text": document.text,
        "pages": len(document.pages),
        "mime_type": document.mime_type,
        "paragraphs": [],
        "tables": [],
        "entities": []
    }
    
    # Extract paragraphs
    for page in document.pages:
        for paragraph in page.paragraphs:
            text = get_text(paragraph.layout, document)
            data["paragraphs"].append({
                "text": text,
                "confidence": paragraph.layout.confidence
            })
    
    # Extract tables if any
    for page in document.pages:
        for table in page.tables:
            table_data = []
            for row in table.body_rows:
                row_data = []
                for cell in row.cells:
                    cell_text = get_text(cell.layout, document)
                    row_data.append(cell_text)
                table_data.append(row_data)
            data["tables"].append(table_data)
    
    # Extract entities if any
    for entity in document.entities:
        data["entities"].append({
            "type": entity.type_,
            "mention_text": entity.mention_text,
            "confidence": entity.confidence
        })
    
    # Save to JSON file
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"✓ Data saved to {output_file}")

def save_to_markdown(document, output_file="extracted_data.md"):
    """
    Save extracted text to Markdown file
    """
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("# Extracted Document Content\n\n")
        f.write("---\n\n")
        f.write(f"**Total Pages:** {len(document.pages)}\n\n")
        f.write(f"**MIME Type:** {document.mime_type}\n\n")
        f.write("---\n\n")
        f.write("## Full Text\n\n")
        f.write(document.text)
        f.write("\n\n---\n\n")
        
        # Add tables if any
        for i, page in enumerate(document.pages, 1):
            if page.tables:
                f.write(f"## Tables from Page {i}\n\n")
                for j, table in enumerate(page.tables, 1):
                    f.write(f"### Table {j}\n\n")
                    for row in table.body_rows:
                        row_text = " | ".join([get_text(cell.layout, document) for cell in row.cells])
                        f.write(f"| {row_text} |\n")
                    f.write("\n")
    
    print(f"✓ Text saved to {output_file}")

def get_text(layout, document):
    """
    Extract text from a layout element
    """
    text = ""
    for segment in layout.text_anchor.text_segments:
        start_index = int(segment.start_index) if segment.start_index else 0
        end_index = int(segment.end_index)
        text += document.text[start_index:end_index]
    return text

def validate_config():
    """
    Validate that all required environment variables are set
    """
    required_vars = {
        "GCP_PROJECT_ID": PROJECT_ID,
        "GCP_LOCATION": LOCATION,
        "GCP_PROCESSOR_ID": PROCESSOR_ID,
        "DOCUMENT_PATH": FILE_PATH,
        "GOOGLE_APPLICATION_CREDENTIALS": SERVICE_ACCOUNT_KEY
    }
    
    missing_vars = [var for var, value in required_vars.items() if not value]
    
    if missing_vars:
        print("✗ Error: Missing required environment variables in .env file:")
        for var in missing_vars:
            print(f"  - {var}")
        print("\nPlease check your .env file and try again.")
        return False
    
    return True

# ===== MAIN EXECUTION =====
if __name__ == "__main__":
    try:
        # Validate configuration
        if not validate_config():
            exit(1)
        
        # Extract text from document
        document = extract_text_from_document(
            PROJECT_ID,
            LOCATION,
            PROCESSOR_ID,
            FILE_PATH
        )
        
        # Save to JSON
        save_to_json(document, "extracted_data.json")
        
        # Save to Markdown
        save_to_markdown(document, "extracted_data.md")
        
        print("\n✓ All done! Check the output files.")
        
    except FileNotFoundError as e:
        print(f"\n✗ Error: File not found - {str(e)}")
        print("Please check the DOCUMENT_PATH in your .env file.")
    except Exception as e:
        print(f"\n✗ Error: {str(e)}")
        print("\nMake sure you have:")
        print("1. Created a .env file with all required variables")
        print("2. Installed required packages: pip install google-cloud-documentai python-dotenv")