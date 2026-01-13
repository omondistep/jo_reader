import os
import fitz
import ebooklib
from ebooklib import epub
from bs4 import BeautifulSoup
import markdown
from docx import Document as DocxDocument
from PIL import Image
import io
from typing import Dict, Any
from pathlib import Path

class DocumentProcessor:
    """Process different document formats"""
    
    def __init__(self):
        self.supported_formats = {
            '.pdf': self.process_pdf,
            '.epub': self.process_epub,
            '.mobi': self.process_mobi,
            '.html': self.process_html,
            '.htm': self.process_html,
            '.md': self.process_markdown,
            '.txt': self.process_text,
            '.docx': self.process_docx,
            '.jpg': self.process_image,
            '.jpeg': self.process_image,
            '.png': self.process_image,
            '.gif': self.process_image,
            '.bmp': self.process_image
        }
        
    def process(self, file_path: str) -> Dict[str, Any]:
        """Process a document file"""
        extension = Path(file_path).suffix.lower()
        
        if extension not in self.supported_formats:
            raise ValueError(f"Unsupported file format: {extension}")
            
        processor = self.supported_formats[extension]
        return processor(file_path)
        
    def process_pdf(self, file_path: str) -> Dict[str, Any]:
        """Process PDF file"""
        doc = fitz.open(file_path)
        
        # Extract metadata
        metadata = doc.metadata
        page_count = len(doc)
        
        # Extract text from first few pages for preview
        text_content = ""
        for i in range(min(5, page_count)):
            page = doc.load_page(i)
            text_content += page.get_text()
            
        doc.close()
        
        return {
            'type': 'pdf',
            'metadata': metadata,
            'page_count': page_count,
            'preview': text_content[:500],
            'file_path': file_path
        }
        
    def process_epub(self, file_path: str) -> Dict[str, Any]:
        """Process EPUB file"""
        book = epub.read_epub(file_path)
        
        # Extract metadata
        metadata = {
            'title': book.get_metadata('DC', 'title'),
            'author': book.get_metadata('DC', 'creator'),
            'language': book.get_metadata('DC', 'language')
        }
        
        # Extract content
        content = ""
        for item in book.get_items():
            if item.get_type() == ebooklib.ITEM_DOCUMENT:
                soup = BeautifulSoup(item.get_content(), 'html.parser')
                content += soup.get_text()
                
        return {
            'type': 'epub',
            'metadata': metadata,
            'content': content,
            'file_path': file_path
        }
        
    def process_html(self, file_path: str) -> Dict[str, Any]:
        """Process HTML file"""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        soup = BeautifulSoup(content, 'html.parser')
        text = soup.get_text()
        
        return {
            'type': 'html',
            'content': content,
            'text': text,
            'file_path': file_path
        }
        
    def process_markdown(self, file_path: str) -> Dict[str, Any]:
        """Process Markdown file"""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        html = markdown.markdown(content)
        
        return {
            'type': 'text',
            'content': html,
            'raw': content,
            'file_path': file_path
        }
        
    def process_text(self, file_path: str) -> Dict[str, Any]:
        """Process text file"""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        return {
            'type': 'text',
            'content': content,
            'file_path': file_path
        }
        
    def process_docx(self, file_path: str) -> Dict[str, Any]:
        """Process Word document"""
        doc = DocxDocument(file_path)
        
        content = []
        for paragraph in doc.paragraphs:
            content.append(paragraph.text)
            
        return {
            'type': 'text',
            'content': '\n'.join(content),
            'file_path': file_path
        }
        
    def process_image(self, file_path: str) -> Dict[str, Any]:
        """Process image file"""
        img = Image.open(file_path)
        
        return {
            'type': 'image',
            'width': img.width,
            'height': img.height,
            'format': img.format,
            'file_path': file_path
        }
        
    def process_mobi(self, file_path: str) -> Dict[str, Any]:
        """Process MOBI file (placeholder)"""
        # Note: Requires mobi library
        return {
            'type': 'text',
            'content': 'MOBI support requires additional libraries.',
            'file_path': file_path
        }
