from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import Response
from fastapi.middleware.cors import CORSMiddleware
import subprocess
import os
import shutil
from pdf2docx import Converter
from pypdf import PdfReader, PdfWriter
import io

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 1. Word / Excel / Office to PDF
@app.post("/convert-to-pdf")
async def convert_to_pdf(file: UploadFile = File(...)):
    temp_dir = "temp_files"
    os.makedirs(temp_dir, exist_ok=True)
    input_path = os.path.join(temp_dir, file.filename)
    with open(input_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    cmd = f"libreoffice --headless --convert-to pdf {input_path} --outdir {temp_dir}"
    subprocess.run(cmd, shell=True, check=True)
    
    output_filename = os.path.splitext(file.filename)[0] + ".pdf"
    output_path = os.path.join(temp_dir, output_filename)
    
    with open(output_path, "rb") as f:
        pdf_bytes = f.read()
        
    if os.path.exists(input_path): os.remove(input_path)
    if os.path.exists(output_path): os.remove(output_path)
    return Response(content=pdf_bytes, media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename={output_filename}"})

# 2. PDF to Word (DOCX)
@app.post("/pdf-to-docx")
async def convert_pdf_to_docx(file: UploadFile = File(...)):
    temp_dir = "temp_files"
    os.makedirs(temp_dir, exist_ok=True)
    input_path = os.path.join(temp_dir, file.filename)
    with open(input_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    output_filename = os.path.splitext(file.filename)[0] + ".docx"
    output_path = os.path.join(temp_dir, output_filename)
    
    cv = Converter(input_path)
    cv.convert(output_path, start=0, end=None)
    cv.close()
    
    with open(output_path, "rb") as f:
        docx_bytes = f.read()
        
    if os.path.exists(input_path): os.remove(input_path)
    if os.path.exists(output_path): os.remove(output_path)
    return Response(content=docx_bytes, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document", headers={"Content-Disposition": f"attachment; filename={output_filename}"})

# 3. Protect PDF (Lock)
@app.post("/protect-pdf")
async def protect_pdf(file: UploadFile = File(...), password: str = Form(...)):
    reader = PdfReader(file.file)
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    writer.encrypt(password)
    output_stream = io.BytesIO()
    writer.write(output_stream)
    return Response(content=output_stream.getvalue(), media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=protected.pdf"})

# 4. Unlock PDF
@app.post("/unlock-pdf")
async def unlock_pdf(file: UploadFile = File(...), password: str = Form(...)):
    reader = PdfReader(file.file)
    if reader.is_encrypted:
        success = reader.decrypt(password)
        if not success:
            raise HTTPException(status_code=400, detail="Wrong Password")
    writer = PdfWriter()
    for page in reader.pages:
        writer.add_page(page)
    output_stream = io.BytesIO()
    writer.write(output_stream)
    return Response(content=output_stream.getvalue(), media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=unlocked.pdf"})