import json
from pathlib import Path
from datetime import datetime

class SimpleBookmarkManager:
    """Simple bookmark manager without external dependencies"""
    
    def __init__(self):
        self.bookmarks_file = Path.home() / '.jo_reader' / 'bookmarks.json'
        self.bookmarks = self.load_bookmarks()
        
    def load_bookmarks(self):
        if self.bookmarks_file.exists():
            try:
                with open(self.bookmarks_file, 'r') as f:
                    return json.load(f)
            except:
                return {}
        return {}
        
    def save_bookmarks(self):
        self.bookmarks_file.parent.mkdir(exist_ok=True)
        with open(self.bookmarks_file, 'w') as f:
            json.dump(self.bookmarks, f, indent=2)
            
    def add_bookmark(self, file_path, page, note=""):
        if file_path not in self.bookmarks:
            self.bookmarks[file_path] = []
            
        bookmark = {
            'page': page,
            'note': note,
            'time': datetime.now().isoformat()
        }
        
        self.bookmarks[file_path].append(bookmark)
        self.save_bookmarks()
        
    def get_bookmarks(self, file_path):
        return self.bookmarks.get(file_path, [])

class SimpleSearch:
    """Simple text search"""
    
    @staticmethod
    def search_text(text, query, case_sensitive=False):
        """Search for text in content"""
        if not case_sensitive:
            text = text.lower()
            query = query.lower()
            
        results = []
        lines = text.split('\n')
        
        for i, line in enumerate(lines):
            if query in line:
                # Find position
                pos = line.find(query)
                context_start = max(0, pos - 20)
                context_end = min(len(line), pos + len(query) + 20)
                context = line[context_start:context_end]
                
                results.append({
                    'line': i,
                    'position': pos,
                    'context': context
                })
                
        return results

class SimpleExport:
    """Simple export functionality"""
    
    @staticmethod
    def export_to_txt(content, output_path):
        """Export to text file"""
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(content)
            
    @staticmethod
    def export_to_html(content, output_path, title="Document"):
        """Export to HTML"""
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>{title}</title>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    line-height: 1.6;
                    max-width: 800px;
                    margin: 0 auto;
                    padding: 20px;
                }}
                pre {{
                    background-color: #f5f5f5;
                    padding: 10px;
                    border-radius: 5px;
                    overflow-x: auto;
                }}
            </style>
        </head>
        <body>
            <pre>{content}</pre>
        </body>
        </html>
        """
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html)
