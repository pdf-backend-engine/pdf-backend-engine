from fastapi import FastAPI, UploadFile, File
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
import subprocess
import os
import shutil

app = FastAPI()

# Allow Netlify frontend to communicate
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/convert-to-pdf")
async def convert_to_pdf(file: UploadFile = File(...)):
    temp_dir = "temp_files"
    os.makedirs(temp_dir, exist_ok=True)
    
    input_path = os.path.join(temp_dir, file.filename)
    with open(input_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    # LibreOffice CLI execution
    cmd = f"libreoffice --headless --convert-to pdf {input_path} --outdir {temp_dir}"
    subprocess.run(cmd, shell=True, check=True)
    
    output_filename = os.path.splitext(file.filename)[0] + ".pdf"
    output_path = os.path.join(temp_dir, output_filename)
    
    with open(output_path, "rb") as f:
        pdf_bytes = f.read()
        
    # Cleanup server memory
    os.remove(input_path)
    os.remove(output_path)
    
    return Response(content=pdf_bytes, media_type="application/pdf", headers={
        "Content-Disposition": f"attachment; filename={output_filename}"
    })