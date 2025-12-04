import uvicorn
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
import PyPDF2
import json
from sentence_transformers import SentenceTransformer
from qdrant_client import QdrantClient, models
import io
import re

app = FastAPI()

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],  # Allows the React app to communicate with the backend
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Sentence Transformer model
embedding_model = SentenceTransformer('all-mpnet-base-v2')

# Initialize Qdrant client
qdrant_client = QdrantClient(host="localhost", port=6333)

# Create a Qdrant collection if it doesn't exist
collection_name = "bill_embeddings"
try:
    qdrant_client.get_collection(collection_name=collection_name)
except Exception:
    qdrant_client.create_collection(
        collection_name=collection_name,
        vectors_config=models.VectorParams(size=embedding_model.get_sentence_embedding_dimension(), distance=models.Distance.COSINE),
    )

def extract_text_from_pdf(file: UploadFile, toc_page_from: int, toc_page_to: int, first_content_page: int, title_prefix: str, subtitle_prefix: str):
    try:
        pdf_reader = PyPDF2.PdfReader(io.BytesIO(file.file.read()))
        extracted_data = []
        current_title = None
        current_subtitle = None

        for page_num in range(first_content_page - 1, len(pdf_reader.pages)):
            page = pdf_reader.pages[page_num]
            text = page.extract_text()
            lines = text.split('\n')
            
            content_buffer = ""

            for line in lines:
                if line.strip().startswith(title_prefix):
                    if current_title and content_buffer:
                        extracted_data.append({"type": "content", "title": current_title, "subtitle": current_subtitle, "content": content_buffer.strip(), "page": page_num + 1})
                    content_buffer = ""
                    current_title = line.strip()
                    current_subtitle = None  # Reset subtitle on new title
                elif line.strip().startswith(subtitle_prefix):
                    if current_title and content_buffer:
                         extracted_data.append({"type": "content", "title": current_title, "subtitle": current_subtitle, "content": content_buffer.strip(), "page": page_num + 1})
                    content_buffer = ""
                    current_subtitle = line.strip()
                else:
                    content_buffer += line + " "

            if current_title and content_buffer:
                extracted_data.append({"type": "content", "title": current_title, "subtitle": current_subtitle, "content": content_buffer.strip(), "page": page_num + 1})

        return extracted_data, pdf_reader
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to extract text from PDF: {e}")


@app.post("/process_pdf/")
async def process_pdf(
    file: UploadFile = File(...),
    toc_page_from: int = Form(...),
    toc_page_to: int = Form(...),
    first_content_page: int = Form(...),
    title_prefix: str = Form(...),
    subtitle_prefix: str = Form(...),
):
    
    extracted_data, pdf_reader = extract_text_from_pdf(file, toc_page_from, toc_page_to, first_content_page, title_prefix, subtitle_prefix)
    
    # Save the extracted data to a JSON file
    json_filename = f"extracted_{{file.filename.replace('.pdf', '.json')}}"
    with open(json_filename, 'w') as f:
        json.dump(extracted_data, f, indent=4)

    # Save the original PDF
    pdf_filename = file.filename
    with open(pdf_filename, "wb") as f:
        f.write(file.file.read())

    # Create embeddings and upsert to Qdrant
    points_to_upsert = []
    for i, item in enumerate(extracted_data):
        if item.get("content"):
            embedding = embedding_model.encode(item["content"]).tolist()
            points_to_upsert.append(
                models.PointStruct(
                    id=i,
                    vector=embedding,
                    payload=item
                )
            )

    if points_to_upsert:
        qdrant_client.upsert(
            collection_name=collection_name,
            points=points_to_upsert,
            wait=True,
        )

    return {"message": "PDF processed and indexed successfully.", "json_file": json_filename, "pdf_file": pdf_filename}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
