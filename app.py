from flask import Flask, render_template, request, send_file, flash, redirect, url_for
import os
import io
import uuid
import zipfile
from werkzeug.utils import secure_filename
from pypdf import PdfReader, PdfWriter
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import letter
from pdf2docx import Converter
import fitz  # PyMuPDF

app = Flask(__name__)
app.secret_key = 'super_secret_key_inerpdf_secure_99'
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024 * 1024 # 16GB max

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

def get_temp_dir():
    temp_dir = os.path.join(app.config['UPLOAD_FOLDER'], str(uuid.uuid4()))
    os.makedirs(temp_dir, exist_ok=True)
    return temp_dir

@app.route('/')
def index():
    return render_template('index.html')

# --- Merge PDF ---
@app.route('/merge', methods=['GET', 'POST'])
def merge_pdf():
    if request.method == 'POST':
        files = request.files.getlist('files')
        if not files or files[0].filename == '':
            flash('No files selected', 'error')
            return redirect(request.url)
            
        temp_dir = get_temp_dir()
        merger = PdfWriter()
        
        try:
            for file in files:
                if file.filename.lower().endswith('.pdf'):
                    filename = secure_filename(file.filename)
                    path = os.path.join(temp_dir, filename)
                    file.save(path)
                    merger.append(path)
            
            output_path = os.path.join(temp_dir, 'merged_document.pdf')
            merger.write(output_path)
            merger.close()
            
            return send_file(output_path, as_attachment=True, download_name='inerpdf_merged.pdf')
        except Exception as e:
            flash(f'Error merging files: {str(e)}', 'error')
            return redirect(request.url)
            
    return render_template('tool.html', tool_name="Merge PDF", tool_id="merge")

# --- Split PDF ---
@app.route('/split', methods=['GET', 'POST'])
def split_pdf():
    if request.method == 'POST':
        file = request.files['files']
        if not file or file.filename == '':
            flash('No file selected', 'error')
            return redirect(request.url)
            
        temp_dir = get_temp_dir()
        filename = secure_filename(file.filename)
        path = os.path.join(temp_dir, filename)
        file.save(path)
        
        try:
            reader = PdfReader(path)
            total_pages = len(reader.pages)
            
            # Get split configurations from the form lists
            start_pages = request.form.getlist('start_page[]')
            end_pages = request.form.getlist('end_page[]')
            merge_ranges = request.form.get('merge_ranges') == 'true'
            
            # Build list of (start, end) tuples
            ranges = []
            if start_pages:
                for s, e in zip(start_pages, end_pages):
                    if s.strip(): # Ensure start is present
                        try:
                            start = int(s)
                            end = int(e) if e.strip() else start # If no end, single page
                            
                            # Validate bounds
                            start = max(1, min(start, total_pages))
                            end = max(1, min(end, total_pages))
                            if start > end: start, end = end, start 
                            
                            ranges.append((start, end))
                        except ValueError:
                            continue
            
            # If no valid ranges provided, default to splitting every page into its own file
            if not ranges:
                ranges = [(i+1, i+1) for i in range(total_pages)]
                merge_ranges = False # Force separate files
            
            
            if merge_ranges:
                # Case 1: Merge all selected ranges into ONE new PDF
                writer = PdfWriter()
                for start, end in ranges:
                    # pypdf pages are 0-indexed, inputs are 1-indexed
                    # range(start-1, end) covers start to end inclusive
                    for i in range(start-1, end):
                        if 0 <= i < total_pages:
                            writer.add_page(reader.pages[i])
                
                output_path = os.path.join(temp_dir, 'inerpdf_split_merged.pdf')
                with open(output_path, 'wb') as f:
                    writer.write(f)
                return send_file(output_path, as_attachment=True, download_name='inerpdf_split_merged.pdf')
                
            else:
                # Case 2: Create separate PDF for EACH range
                # If only one range resulted, send just that PDF
                if len(ranges) == 1:
                    start, end = ranges[0]
                    writer = PdfWriter()
                    for i in range(start-1, end):
                        if 0 <= i < total_pages:
                            writer.add_page(reader.pages[i])
                    
                    output_path = os.path.join(temp_dir, f'split_{start}-{end}.pdf')
                    with open(output_path, 'wb') as f:
                        writer.write(f)
                    return send_file(output_path, as_attachment=True, download_name=f'inerpdf_split_{start}-{end}.pdf')
                
                else:
                    # Multiple ranges -> ZIP them
                    import zipfile
                    zip_path = os.path.join(temp_dir, 'split_files.zip')
                    with zipfile.ZipFile(zip_path, 'w') as zipf:
                        for idx, (start, end) in enumerate(ranges):
                            writer = PdfWriter()
                            for i in range(start-1, end):
                                if 0 <= i < total_pages:
                                    writer.add_page(reader.pages[i])
                            
                            # Add to zip
                            range_filename = f'split_{idx+1}_pages_{start}-{end}.pdf'
                            range_path = os.path.join(temp_dir, range_filename)
                            with open(range_path, 'wb') as f:
                                writer.write(f)
                            zipf.write(range_path, arcname=range_filename)
                    
                    return send_file(zip_path, as_attachment=True, download_name='inerpdf_split_ranges.zip')

        except Exception as e:
            flash(f'Error splitting file: {str(e)}', 'error')
            return redirect(request.url)
            
    return render_template('tool.html', tool_name="Split PDF", tool_id="split")


# --- Compress PDF ---
@app.route('/compress', methods=['GET', 'POST'])
def compress_pdf():
    if request.method == 'POST':
        file = request.files['files']
        if not file or file.filename == '':
            flash('No file selected')
            return redirect(request.url)

        temp_dir = get_temp_dir()
        path = os.path.join(temp_dir, secure_filename(file.filename))
        file.save(path)
        
        try:
            # Use PyMuPDF (fitz) for better compression
            doc = fitz.open(path)
            
            output_path = os.path.join(temp_dir, 'compressed.pdf')
            # garbage=4: dedup objects, clean, remove unused
            # deflate=True: compress streams
            doc.save(output_path, garbage=4, deflate=True, clean=True)
            
            return send_file(output_path, as_attachment=True, download_name='inerpdf_compressed.pdf')
            
        except Exception as e:
            flash(f'Error compressing: {str(e)}')
            return redirect(request.url)

    return render_template('tool.html', tool_name="Compress PDF", tool_id="compress")

# --- PDF to Word ---
@app.route('/convert-pdf-to-word', methods=['GET', 'POST'])
def pdf_to_word():
    if request.method == 'POST':
        file = request.files['files']
        if not file or file.filename == '':
            flash('No file selected')
            return redirect(request.url)

        temp_dir = get_temp_dir()
        path = os.path.join(temp_dir, secure_filename(file.filename))
        file.save(path)
        
        try:
            docx_filename = os.path.splitext(file.filename)[0] + '.docx'
            output_path = os.path.join(temp_dir, docx_filename)
            
            cv = Converter(path)
            cv.convert(output_path, start=0, end=None)
            cv.close()
            
            return send_file(output_path, as_attachment=True, download_name=docx_filename)
        except Exception as e:
            flash(f'Error converting to Word: {str(e)}')
            return redirect(request.url)

    return render_template('tool.html', tool_name="PDF to Word", tool_id="pdf-to-word")

# --- PDF to JPG ---
@app.route('/convert-pdf-to-jpg', methods=['GET', 'POST'])
def pdf_to_jpg():
    if request.method == 'POST':
        file = request.files['files']
        if not file or file.filename == '':
            flash('No file selected')
            return redirect(request.url)

        temp_dir = get_temp_dir()
        path = os.path.join(temp_dir, secure_filename(file.filename))
        file.save(path)
        
        try:
            doc = fitz.open(path)
            zip_path = os.path.join(temp_dir, 'images.zip')
            
            with zipfile.ZipFile(zip_path, 'w') as zipf:
                for i in range(len(doc)):
                    page = doc.load_page(i)
                    pix = page.get_pixmap()
                    img_path = os.path.join(temp_dir, f'page_{i+1}.jpg')
                    pix.save(img_path)
                    zipf.write(img_path, arcname=f'page_{i+1}.jpg')
                    
            return send_file(zip_path, as_attachment=True, download_name='inerpdf_images.zip')
            
        except Exception as e:
            flash(f'Error converting to JPG: {str(e)}')
            return redirect(request.url)

    return render_template('tool.html', tool_name="PDF to JPG", tool_id="pdf-to-jpg")

# --- Rotate PDF ---
@app.route('/rotate', methods=['GET', 'POST'])
def rotate_pdf():
    if request.method == 'POST':
        file = request.files['files']
        angle = int(request.form.get('angle', 90))
        
        if not file or file.filename == '':
            flash('No file selected')
            return redirect(request.url)
            
        temp_dir = get_temp_dir()
        path = os.path.join(temp_dir, secure_filename(file.filename))
        file.save(path)
        
        try:
            reader = PdfReader(path)
            writer = PdfWriter()
            
            for page in reader.pages:
                page.rotate(angle)
                writer.add_page(page)
                
            output_path = os.path.join(temp_dir, 'rotated.pdf')
            with open(output_path, 'wb') as f:
                writer.write(f)
                
            return send_file(output_path, as_attachment=True, download_name='inerpdf_rotated.pdf')
        except Exception as e:
            flash(f'Error rotating: {str(e)}')
            return redirect(request.url)

    return render_template('tool.html', tool_name="Rotate PDF", tool_id="rotate")

# --- Watermark PDF ---
@app.route('/watermark', methods=['GET', 'POST'])
def watermark_pdf():
    if request.method == 'POST':
        file = request.files['files']
        text = request.form.get('watermark_text', 'CONFIDENTIAL')
        
        if not file or file.filename == '':
             flash('No file selected')
             return redirect(request.url)
             
        temp_dir = get_temp_dir()
        path = os.path.join(temp_dir, secure_filename(file.filename))
        file.save(path)
        
        try:
            watermark_path = os.path.join(temp_dir, 'watermark.pdf')
            c = canvas.Canvas(watermark_path, pagesize=letter)
            
            # Simple centered diagonal watermark
            width, height = letter
            c.saveState()
            c.setFont("Helvetica-Bold", 60)
            c.setFillColorRGB(0.5, 0.5, 0.5, 0.3) 
            c.translate(width / 2, height / 2)
            c.rotate(45)
            c.drawCentredString(0, 0, text)
            c.restoreState()
            c.save()
            
            watermark_reader = PdfReader(watermark_path)
            watermark_page = watermark_reader.pages[0]
            
            reader = PdfReader(path)
            writer = PdfWriter()
            
            for page in reader.pages:
                page.merge_page(watermark_page)
                writer.add_page(page)
                
            output_path = os.path.join(temp_dir, 'watermarked.pdf')
            with open(output_path, 'wb') as f:
                writer.write(f)
                
            return send_file(output_path, as_attachment=True, download_name='inerpdf_watermarked.pdf')

        except Exception as e:
            flash(f'Error watermarking: {str(e)}')
            return redirect(request.url)

    return render_template('tool.html', tool_name="Watermark PDF", tool_id="watermark")

# --- Unlock PDF ---
@app.route('/unlock', methods=['GET', 'POST'])
def unlock_pdf():
    if request.method == 'POST':
        file = request.files['files']
        password = request.form.get('password', '')
        
        if not file:
            flash('No file uploaded')
            return redirect(request.url)

        temp_dir = get_temp_dir()
        path = os.path.join(temp_dir, secure_filename(file.filename))
        file.save(path)
        
        try:
            reader = PdfReader(path)
            
            if reader.is_encrypted:
                result = reader.decrypt(password)
                try:
                    len(reader.pages)
                except:
                    flash('Incorrect password or unable to decrypt')
                    return redirect(request.url)
            
            writer = PdfWriter()
            for page in reader.pages:
                writer.add_page(page)
                
            output_path = os.path.join(temp_dir, 'unlocked.pdf')
            with open(output_path, 'wb') as f:
                writer.write(f)
                
            return send_file(output_path, as_attachment=True, download_name='inerpdf_unlocked.pdf')
            
        except Exception as e:
            flash(f'Error unlocking: {str(e)}')
            return redirect(request.url)

    return render_template('tool.html', tool_name="Unlock PDF", tool_id="unlock")

if __name__ == '__main__':
    app.run(debug=True, port=8080)
