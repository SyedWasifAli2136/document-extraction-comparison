import boto3
import json
import os
from dotenv import load_dotenv
import fitz  # PyMuPDF
from PIL import Image
import io

# Load environment variables
load_dotenv()

# ===== CONFIGURATION FROM .ENV FILE =====
AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
DOCUMENT_PATH = os.getenv("DOCUMENT_PATH")


def validate_config():
    """Validate that all required environment variables are set"""
    required_vars = {
        "AWS_ACCESS_KEY_ID": AWS_ACCESS_KEY_ID,
        "AWS_SECRET_ACCESS_KEY": AWS_SECRET_ACCESS_KEY,
        "DOCUMENT_PATH": DOCUMENT_PATH
    }
    
    missing_vars = [var for var, value in required_vars.items() if not value]
    
    if missing_vars:
        print("✗ Error: Missing required environment variables in .env file:")
        for var in missing_vars:
            print(f"  - {var}")
        print("\nPlease check your .env file and try again.")
        return False
    
    return True


def convert_pdf_to_images(pdf_path):
    """Convert PDF pages to images using PyMuPDF"""
    print(f"Converting PDF to images: {pdf_path}")
    
    pdf_document = fitz.open(pdf_path)
    images = []
    
    for page_num in range(len(pdf_document)):
        page = pdf_document[page_num]
        
        # Render page to image at 300 DPI for better quality
        pix = page.get_pixmap(dpi=300)
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        
        # Convert to bytes
        img_byte_arr = io.BytesIO()
        img.save(img_byte_arr, format='PNG')
        img_bytes = img_byte_arr.getvalue()
        
        images.append(img_bytes)
    
    pdf_document.close()
    print(f"✓ Converted {len(images)} pages to images")
    
    return images


def extract_text_from_document(file_path):
    """
    Extract text from a document using Amazon Textract
    Handles PDFs by converting to images first
    """
    print(f"Processing document: {file_path}")
    
    # Initialize Textract client
    textract = boto3.client(
        'textract',
        aws_access_key_id=AWS_ACCESS_KEY_ID,
        aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
        region_name=AWS_REGION
    )
    
    # Detect file type
    file_ext = os.path.splitext(file_path)[1].lower()
    
    # If PDF, convert to images first
    if file_ext == '.pdf':
        print("PDF detected - converting to images first...")
        images = convert_pdf_to_images(file_path)
        
        # Process each page
        all_responses = []
        for page_num, img_bytes in enumerate(images, 1):
            print(f"Processing page {page_num}/{len(images)} with Textract...")
            
            try:
                response = textract.analyze_document(
                    Document={'Bytes': img_bytes},
                    FeatureTypes=['TABLES', 'FORMS']
                )
                all_responses.append(response)
                print(f"  ✓ Page {page_num} processed - {len(response['Blocks'])} blocks detected")
                
            except Exception as e:
                print(f"  ✗ Error processing page {page_num}: {e}")
                raise
        
        # Combine all responses
        combined_response = combine_page_responses(all_responses)
        print(f"✓ All pages processed successfully!")
        print(f"  Total blocks detected: {len(combined_response['Blocks'])}")
        
        return combined_response
    
    else:
        # For images and other formats, process directly
        with open(file_path, 'rb') as document:
            document_bytes = document.read()
        
        print(f"Sending request to Amazon Textract...")
        
        try:
            response = textract.analyze_document(
                Document={'Bytes': document_bytes},
                FeatureTypes=['TABLES', 'FORMS']
            )
            
            print(f"✓ Document processed successfully!")
            print(f"  Total blocks detected: {len(response['Blocks'])}")
            
            return response
        
        except Exception as e:
            print(f"✗ Error calling Textract: {e}")
            raise


def combine_page_responses(responses):
    """Combine multiple page responses into one"""
    if len(responses) == 1:
        return responses[0]
    
    combined = {
        'DocumentMetadata': responses[0]['DocumentMetadata'],
        'Blocks': []
    }
    
    # Combine all blocks from all pages
    for page_num, response in enumerate(responses, 1):
        for block in response['Blocks']:
            # Add page number to block for reference
            block['PageNumber'] = page_num
            combined['Blocks'].append(block)
    
    return combined


def extract_text_content(response):
    """Extract all text from Textract response"""
    text_blocks = []
    current_page = None
    
    for block in response['Blocks']:
        if block['BlockType'] == 'LINE':
            # Add page separator if page changed
            page_num = block.get('PageNumber', 1)
            if current_page != page_num:
                if current_page is not None:
                    text_blocks.append(f"\n--- Page {page_num} ---\n")
                current_page = page_num
            
            text_blocks.append(block['Text'])
    
    return '\n'.join(text_blocks)


def extract_tables(response):
    """Extract tables from Textract response"""
    blocks = response['Blocks']
    tables = []
    
    # Create a map of block IDs to blocks
    block_map = {block['Id']: block for block in blocks}
    
    # Find all table blocks
    for block in blocks:
        if block['BlockType'] == 'TABLE':
            table = extract_table_data(block, block_map)
            page_num = block.get('PageNumber', 1)
            tables.append({
                'page': page_num,
                'data': table
            })
    
    return tables


def extract_table_data(table_block, block_map):
    """Extract data from a single table"""
    rows = {}
    
    if 'Relationships' not in table_block:
        return []
    
    for relationship in table_block['Relationships']:
        if relationship['Type'] == 'CHILD':
            for cell_id in relationship['Ids']:
                cell = block_map[cell_id]
                if cell['BlockType'] == 'CELL':
                    row_index = cell['RowIndex']
                    col_index = cell['ColumnIndex']
                    
                    if row_index not in rows:
                        rows[row_index] = {}
                    
                    # Get cell text
                    cell_text = get_cell_text(cell, block_map)
                    rows[row_index][col_index] = cell_text
    
    # Convert to 2D array
    table_data = []
    for row_index in sorted(rows.keys()):
        row = rows[row_index]
        row_data = [row.get(col_index, '') for col_index in sorted(row.keys())]
        table_data.append(row_data)
    
    return table_data


def get_cell_text(cell, block_map):
    """Get text content from a cell"""
    text = ""
    if 'Relationships' in cell:
        for relationship in cell['Relationships']:
            if relationship['Type'] == 'CHILD':
                for word_id in relationship['Ids']:
                    word = block_map[word_id]
                    if word['BlockType'] == 'WORD':
                        text += word['Text'] + " "
    return text.strip()


def extract_key_value_pairs(response):
    """Extract form key-value pairs from Textract response"""
    blocks = response['Blocks']
    key_map = {}
    value_map = {}
    block_map = {block['Id']: block for block in blocks}
    
    for block in blocks:
        if block['BlockType'] == 'KEY_VALUE_SET':
            if 'KEY' in block['EntityTypes']:
                key_map[block['Id']] = block
            elif 'VALUE' in block['EntityTypes']:
                value_map[block['Id']] = block
    
    kvs = []
    for key_id, key_block in key_map.items():
        key_text = get_text_from_block(key_block, block_map)
        
        value_text = ""
        if 'Relationships' in key_block:
            for relationship in key_block['Relationships']:
                if relationship['Type'] == 'VALUE':
                    for value_id in relationship['Ids']:
                        value_block = value_map.get(value_id)
                        if value_block:
                            value_text = get_text_from_block(value_block, block_map)
        
        page_num = key_block.get('PageNumber', 1)
        kvs.append({
            'key': key_text,
            'value': value_text,
            'confidence': key_block.get('Confidence', 0),
            'page': page_num
        })
    
    return kvs


def get_text_from_block(block, block_map):
    """Get text from a block"""
    text = ""
    if 'Relationships' in block:
        for relationship in block['Relationships']:
            if relationship['Type'] == 'CHILD':
                for word_id in relationship['Ids']:
                    word = block_map.get(word_id)
                    if word and word['BlockType'] == 'WORD':
                        text += word['Text'] + " "
    return text.strip()


def save_to_json(response, full_text, tables, key_values, output_file="textract_output.json"):
    """Save extracted data to JSON file"""
    data = {
        "full_text": full_text,
        "num_blocks": len(response['Blocks']),
        "tables": tables,
        "key_value_pairs": key_values,
        "raw_response": response  # Include full response for reference
    }
    
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    
    print(f"✓ Data saved to {output_file}")


def save_to_markdown(full_text, tables, key_values, output_file="textract_output.md"):
    """Save extracted data to Markdown file"""
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("# Extracted Document Content (Amazon Textract)\n\n")
        f.write("---\n\n")
        
        # Full text
        f.write("## Full Text\n\n")
        f.write(full_text)
        f.write("\n\n---\n\n")
        
        # Key-Value Pairs
        if key_values:
            f.write("## Form Fields (Key-Value Pairs)\n\n")
            for kv in key_values:
                f.write(f"**{kv['key']}** (Page {kv['page']}): {kv['value']} _(confidence: {kv['confidence']:.1f}%)_\n\n")
            f.write("---\n\n")
        
        # Tables
        if tables:
            f.write("## Tables\n\n")
            for i, table_info in enumerate(tables, 1):
                f.write(f"### Table {i} (Page {table_info['page']})\n\n")
                table = table_info['data']
                for row in table:
                    f.write("| " + " | ".join(row) + " |\n")
                f.write("\n")
    
    print(f"✓ Text saved to {output_file}")


# ===== MAIN EXECUTION =====
if __name__ == "__main__":
    try:
        # Validate configuration
        if not validate_config():
            exit(1)
        
        # Check if file exists
        if not os.path.exists(DOCUMENT_PATH):
            print(f"✗ Error: File not found at {DOCUMENT_PATH}")
            exit(1)
        
        # Extract text from document
        response = extract_text_from_document(DOCUMENT_PATH)
        
        # Extract different components
        full_text = extract_text_content(response)
        tables = extract_tables(response)
        key_values = extract_key_value_pairs(response)
        
        print(f"\n📊 Extraction Summary:")
        print(f"  - Text blocks: {len(full_text.split(chr(10)))}")
        print(f"  - Tables found: {len(tables)}")
        print(f"  - Key-value pairs: {len(key_values)}")
        
        # Save to JSON
        save_to_json(response, full_text, tables, key_values, "textract_output.json")
        
        # Save to Markdown
        save_to_markdown(full_text, tables, key_values, "textract_output.md")
        
        print("\n✓ All done! Check the output files.")
        
    except FileNotFoundError as e:
        print(f"\n✗ Error: File not found - {str(e)}")
    except Exception as e:
        print(f"\n✗ Error: {str(e)}")
        print("\nMake sure you have:")
        print("1. Created AWS account and IAM user")
        print("2. Set up access keys in .env file")
        print("3. Installed required packages: pip install boto3 python-dotenv PyMuPDF Pillow")




