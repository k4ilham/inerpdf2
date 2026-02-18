# inerPdf - The Ultimate PDF Tool Suite

inerPdf is a powerful, local web application built with Python and Flask that provides a complete suite of PDF manipulation tools. Designed with a premium, glassmorphism-inspired UI, it offers a seamless experience for managing your PDF documents.

## Features

- **Merge PDF**: Combine multiple PDF files into a single document.
- **Split PDF**: Extract all pages from a PDF into separate files (zipped).
- **Compress PDF**: Optimize PDF file size (basic compression).
- **Convert**:
  - **PDF to Word**: Convert PDF documents to editable `.docx` files.
  - **PDF to JPG**: Convert PDF pages to high-quality images.
- **Rotate PDF**: Rotate PDF pages by 90, 180, or 270 degrees.
- **Unlock PDF**: Remove passwords from encrypted PDFs.
- **Watermark PDF**: Add text watermarks to your documents.

## Requirements

- Python 3.8+
- Flask
- pypdf
- pdf2docx
- pymupdf (fitz)
- reportlab

## Installation & Usage

1.  **Navigate to the project directory:**
    ```bash
    cd c:\inercorp\inerpdf
    ```

2.  **Create a virtual environment (optional but recommended):**
    ```bash
    python -m venv venv
    .\venv\Scripts\activate
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Run the application:**
    ```bash
    python app.py
    ```

5.  **Access the tool:**
    Open your browser and go to `http://127.0.0.1:8080`.

## Notes
- All processed files are stored temporarily in the `uploads` directory.
- The application is configured to run on port 8080 by default.

## License
MIT
