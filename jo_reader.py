import sys
import os
import json
import threading
from pathlib import Path
from datetime import datetime
import mimetypes

from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
import fitz  # PyMuPDF

# Import EPUB support conditionally
EPUB_AVAILABLE = False
try:
    import ebooklib
    from ebooklib import epub
    from bs4 import BeautifulSoup
    EPUB_AVAILABLE = True
except ImportError:
    print("EPUB support disabled. Install: pip install EbookLib beautifulsoup4")

class DocumentReader(QMainWindow):
    def __init__(self):
        super().__init__()
        self.current_documents = {}
        self.zoom_level = 1.0
        self.recent_files = []
        self.current_theme = "Default"
        self.init_ui()
        self.load_settings()
        
    def init_ui(self):
        self.setWindowTitle("Universal Document Reader")
        self.setGeometry(100, 100, 1400, 800)
        
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)
        
        # Create splitter
        splitter = QSplitter(Qt.Horizontal)
        
        # Left sidebar
        self.sidebar = self.create_sidebar()
        splitter.addWidget(self.sidebar)
        
        # Main area
        self.main_area = self.create_main_area()
        splitter.addWidget(self.main_area)
        
        splitter.setSizes([250, 1150])
        main_layout.addWidget(splitter)
        
        # Create menus
        self.create_menus()
        
        # Create toolbar
        self.create_toolbar()
        
        # Status bar
        self.create_status_bar()
        
        # Apply initial theme
        self.apply_theme("Default")
        
    def create_sidebar(self):
        sidebar = QWidget()
        sidebar.setObjectName("sidebar")
        layout = QVBoxLayout(sidebar)
        
        # Recent files
        recent_group = QGroupBox("Recent Files")
        recent_layout = QVBoxLayout()
        
        self.recent_list = QListWidget()
        self.recent_list.itemDoubleClicked.connect(self.open_recent_file)
        recent_layout.addWidget(self.recent_list)
        
        clear_btn = QPushButton("Clear")
        clear_btn.clicked.connect(self.clear_recent_files)
        recent_layout.addWidget(clear_btn)
        
        recent_group.setLayout(recent_layout)
        layout.addWidget(recent_group)
        
        # Table of Contents
        toc_group = QGroupBox("Table of Contents")
        toc_layout = QVBoxLayout()
        
        self.toc_tree = QTreeWidget()
        self.toc_tree.setHeaderLabel("Chapters")
        self.toc_tree.itemClicked.connect(self.navigate_toc)
        toc_layout.addWidget(self.toc_tree)
        
        toc_group.setLayout(toc_layout)
        layout.addWidget(toc_group)
        
        # Theme selector
        theme_group = QGroupBox("Display")
        theme_layout = QVBoxLayout()
        
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Default", "Dark", "Light", "Sepia", "Green", "Blue", "Cobalt", "Evergreen"])
        self.theme_combo.currentTextChanged.connect(self.apply_theme)
        theme_layout.addWidget(QLabel("Theme:"))
        theme_layout.addWidget(self.theme_combo)
        
        # Background color
        self.bg_combo = QComboBox()
        self.bg_combo.addItems(["White", "Cream", "Light Gray", "Dark Gray", "Black", "Green", "Blue", "Yellow"])
        self.bg_combo.currentTextChanged.connect(self.change_background)
        theme_layout.addWidget(QLabel("Background:"))
        theme_layout.addWidget(self.bg_combo)
        
        # Font size
        font_layout = QHBoxLayout()
        font_layout.addWidget(QLabel("Font:"))
        self.font_size = QSpinBox()
        self.font_size.setRange(8, 36)
        self.font_size.setValue(14)
        self.font_size.valueChanged.connect(self.change_font_size)
        font_layout.addWidget(self.font_size)
        theme_layout.addLayout(font_layout)
        
        theme_group.setLayout(theme_layout)
        layout.addWidget(theme_group)
        
        layout.addStretch()
        return sidebar
        
    def create_main_area(self):
        container = QWidget()
        layout = QVBoxLayout(container)
        
        # Tab widget for multiple documents
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.tabCloseRequested.connect(self.close_tab)
        layout.addWidget(self.tab_widget)
        
        return container
        
    def create_menus(self):
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("&File")
        
        open_action = QAction("&Open Files...", self)
        open_action.setShortcut("Ctrl+O")
        open_action.triggered.connect(self.open_files)
        file_menu.addAction(open_action)
        
        open_folder_action = QAction("Open &Folder...", self)
        open_folder_action.setShortcut("Ctrl+Shift+O")
        open_folder_action.triggered.connect(self.open_folder)
        file_menu.addAction(open_folder_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("E&xit", self)
        exit_action.setShortcut("Ctrl+Q")
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # View menu
        view_menu = menubar.addMenu("&View")
        
        zoom_in_action = QAction("Zoom &In", self)
        zoom_in_action.setShortcut("Ctrl++")
        zoom_in_action.triggered.connect(self.zoom_in)
        view_menu.addAction(zoom_in_action)
        
        zoom_out_action = QAction("Zoom &Out", self)
        zoom_out_action.setShortcut("Ctrl+-")
        zoom_out_action.triggered.connect(self.zoom_out)
        view_menu.addAction(zoom_out_action)
        
        reset_zoom_action = QAction("&Reset Zoom", self)
        reset_zoom_action.setShortcut("Ctrl+0")
        reset_zoom_action.triggered.connect(self.reset_zoom)
        view_menu.addAction(reset_zoom_action)
        
        view_menu.addSeparator()
        
        # Font actions
        font_bigger = QAction("Increase Font", self)
        font_bigger.setShortcut("Ctrl+Shift++")
        font_bigger.triggered.connect(self.increase_font)
        view_menu.addAction(font_bigger)
        
        font_smaller = QAction("Decrease Font", self)
        font_smaller.setShortcut("Ctrl+Shift+-")
        font_smaller.triggered.connect(self.decrease_font)
        view_menu.addAction(font_smaller)
        
    def create_toolbar(self):
        toolbar = self.addToolBar("Main")
        toolbar.setMovable(False)
        
        # Open button
        open_btn = QAction(QIcon.fromTheme("document-open"), "Open", self)
        open_btn.triggered.connect(self.open_files)
        toolbar.addAction(open_btn)
        
        toolbar.addSeparator()
        
        # Navigation
        prev_btn = QAction(QIcon.fromTheme("go-previous"), "Previous", self)
        prev_btn.triggered.connect(self.prev_page)
        toolbar.addAction(prev_btn)
        
        next_btn = QAction(QIcon.fromTheme("go-next"), "Next", self)
        next_btn.triggered.connect(self.next_page)
        toolbar.addAction(next_btn)
        
        # Page display
        self.page_label = QLabel("Page: 0/0")
        toolbar.addWidget(self.page_label)
        
        toolbar.addSeparator()
        
        # Zoom controls
        zoom_out_btn = QAction(QIcon.fromTheme("zoom-out"), "Zoom Out", self)
        zoom_out_btn.triggered.connect(self.zoom_out)
        toolbar.addAction(zoom_out_btn)
        
        self.zoom_label = QLabel("100%")
        toolbar.addWidget(self.zoom_label)
        
        zoom_in_btn = QAction(QIcon.fromTheme("zoom-in"), "Zoom In", self)
        zoom_in_btn.triggered.connect(self.zoom_in)
        toolbar.addAction(zoom_in_btn)
        
    def create_status_bar(self):
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximum(100)
        self.progress_bar.setFixedWidth(150)
        self.status_bar.addPermanentWidget(self.progress_bar)
        
    def open_files(self):
        """Open multiple files"""
        file_filter = "All Files (*.*);;PDF (*.pdf);;Text (*.txt);;HTML (*.html *.htm);;EPUB (*.epub);;Markdown (*.md)"
        
        files, _ = QFileDialog.getOpenFileNames(self, "Open Documents", "", file_filter)
        
        if files:
            for file_path in files:
                self.load_document(file_path)
                
    def open_folder(self):
        """Open all supported files from a folder"""
        folder = QFileDialog.getExistingDirectory(self, "Select Folder")
        
        if folder:
            extensions = {'.pdf', '.txt', '.html', '.htm', '.epub', '.md'}
            
            for root, dirs, files in os.walk(folder):
                for file in files:
                    if Path(file).suffix.lower() in extensions:
                        file_path = os.path.join(root, file)
                        self.load_document(file_path)
                        
    def load_document(self, file_path):
        """Load a document"""
        try:
            # Check if already open
            for i in range(self.tab_widget.count()):
                widget = self.tab_widget.widget(i)
                if hasattr(widget, 'file_path') and widget.file_path == file_path:
                    self.tab_widget.setCurrentIndex(i)
                    return
                    
            # Add to recent
            self.add_to_recent(file_path)
            
            # Create document tab
            tab = DocumentTab(file_path, self)
            index = self.tab_widget.addTab(tab, Path(file_path).name)
            self.tab_widget.setCurrentIndex(index)
            
            # Update TOC
            self.update_toc(tab)
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to load file: {str(e)}")
            
    def add_to_recent(self, file_path):
        """Add file to recent list"""
        if file_path in self.recent_files:
            self.recent_files.remove(file_path)
            
        self.recent_files.insert(0, file_path)
        self.recent_files = self.recent_files[:10]
        
        # Update list
        self.recent_list.clear()
        for file in self.recent_files:
            item = QListWidgetItem(Path(file).name)
            item.setToolTip(file)
            self.recent_list.addItem(item)
            
        self.save_settings()
        
    def open_recent_file(self, item):
        """Open recent file"""
        file_name = item.text()
        for file_path in self.recent_files:
            if Path(file_path).name == file_name:
                self.load_document(file_path)
                break
                
    def clear_recent_files(self):
        """Clear recent files list"""
        self.recent_files.clear()
        self.recent_list.clear()
        self.save_settings()
        
    def close_tab(self, index):
        """Close a tab"""
        widget = self.tab_widget.widget(index)
        if widget:
            widget.cleanup()
        self.tab_widget.removeTab(index)
        
    def apply_theme(self, theme_name):
        """Apply theme"""
        themes = {
            "Default": {
                "bg": "#FFFFFF",
                "text": "#000000",
                "sidebar": "#F5F5F5",
                "accent": "#2196F3"
            },
            "Dark": {
                "bg": "#1E1E1E",
                "text": "#FFFFFF",
                "sidebar": "#2D2D30",
                "accent": "#569CD6"
            },
            "Light": {
                "bg": "#FFFFFF",
                "text": "#000000",
                "sidebar": "#F0F0F0",
                "accent": "#1976D2"
            },
            "Sepia": {
                "bg": "#F7F2E0",
                "text": "#5C4B37",
                "sidebar": "#E8DFCA",
                "accent": "#8B7355"
            },
            "Green": {
                "bg": "#E8F5E9",
                "text": "#1B5E20",
                "sidebar": "#C8E6C9",
                "accent": "#4CAF50"
            },
            "Blue": {
                "bg": "#E3F2FD",
                "text": "#0D47A1",
                "sidebar": "#BBDEFB",
                "accent": "#2196F3"
            },
            "Cobalt": {
                "bg": "#193549",
                "text": "#FFFFFF",
                "sidebar": "#0D3A58",
                "accent": "#FFC600"
            },
            "Evergreen": {
                "bg": "#1A472A",
                "text": "#B6E0B8",
                "sidebar": "#0F2D1A",
                "accent": "#4CAF50"
            }
        }
        
        theme = themes.get(theme_name, themes["Default"])
        
        stylesheet = f"""
        QMainWindow {{
            background-color: {theme['sidebar']};
        }}
        QWidget#sidebar {{
            background-color: {theme['sidebar']};
        }}
        QGroupBox {{
            background-color: {theme['sidebar']};
            color: {theme['text']};
            border: 1px solid {theme['accent']};
            border-radius: 5px;
            margin-top: 10px;
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px 0 5px;
        }}
        QListWidget, QTreeWidget {{
            background-color: {theme['sidebar']};
            color: {theme['text']};
            border: 1px solid #555555;
            border-radius: 3px;
        }}
        QListWidget::item:selected, QTreeWidget::item:selected {{
            background-color: {theme['accent']};
            color: white;
        }}
        QTabWidget::pane {{
            border: 1px solid #555555;
            background-color: {theme['bg']};
        }}
        QTabBar::tab {{
            background-color: {theme['sidebar']};
            color: {theme['text']};
            padding: 8px 16px;
            margin-right: 2px;
        }}
        QTabBar::tab:selected {{
            background-color: {theme['bg']};
            border-bottom: 2px solid {theme['accent']};
        }}
        QStatusBar {{
            background-color: {theme['sidebar']};
            color: {theme['text']};
        }}
        QProgressBar {{
            border: 1px solid #555555;
            border-radius: 3px;
            text-align: center;
        }}
        QProgressBar::chunk {{
            background-color: {theme['accent']};
            border-radius: 3px;
        }}
        """
        
        self.setStyleSheet(stylesheet)
        self.current_theme = theme_name
        
        # Apply to all tabs
        for i in range(self.tab_widget.count()):
            tab = self.tab_widget.widget(i)
            if hasattr(tab, 'apply_theme'):
                tab.apply_theme(theme)
                
    def change_background(self, bg_name):
        """Change background color - OVERRIDES document colors"""
        colors = {
            "White": "#FFFFFF",
            "Cream": "#FFF8E7",
            "Light Gray": "#F5F5F5",
            "Dark Gray": "#2C2C2C",
            "Black": "#000000",
            "Green": "#E8F5E9",
            "Blue": "#E3F2FD",
            "Yellow": "#FFFDE7"
        }
        
        color = colors.get(bg_name, "#FFFFFF")
        
        # Apply to ALL tabs (force override)
        for i in range(self.tab_widget.count()):
            tab = self.tab_widget.widget(i)
            if hasattr(tab, 'set_background'):
                tab.set_background(color)
                
    def change_font_size(self, size):
        """Change font size for all documents"""
        for i in range(self.tab_widget.count()):
            tab = self.tab_widget.widget(i)
            if hasattr(tab, 'set_font_size'):
                tab.set_font_size(size)
                
    def increase_font(self):
        """Increase font size"""
        current = self.font_size.value()
        if current < 36:
            self.font_size.setValue(current + 1)
            
    def decrease_font(self):
        """Decrease font size"""
        current = self.font_size.value()
        if current > 8:
            self.font_size.setValue(current - 1)
            
    def update_toc(self, tab):
        """Update table of contents"""
        self.toc_tree.clear()
        
        if hasattr(tab, 'toc_items') and tab.toc_items:
            root = QTreeWidgetItem(self.toc_tree, [Path(tab.file_path).name])
            for item in tab.toc_items:
                tree_item = QTreeWidgetItem(root, [item['title']])
                tree_item.setData(0, Qt.UserRole, item)
            self.toc_tree.expandAll()
            
    def navigate_toc(self, item, column):
        """Navigate to TOC item"""
        data = item.data(0, Qt.UserRole)
        if data:
            current_tab = self.tab_widget.currentWidget()
            if current_tab and hasattr(current_tab, 'navigate_to'):
                current_tab.navigate_to(data)
                
    def zoom_in(self):
        """Zoom in"""
        self.zoom_level = min(self.zoom_level * 1.2, 5.0)
        self.update_zoom()
        
    def zoom_out(self):
        """Zoom out"""
        self.zoom_level = max(self.zoom_level / 1.2, 0.2)
        self.update_zoom()
        
    def reset_zoom(self):
        """Reset zoom"""
        self.zoom_level = 1.0
        self.update_zoom()
        
    def update_zoom(self):
        """Update zoom display"""
        self.zoom_label.setText(f"{int(self.zoom_level * 100)}%")
        
        current_tab = self.tab_widget.currentWidget()
        if current_tab and hasattr(current_tab, 'set_zoom'):
            current_tab.set_zoom(self.zoom_level)
            
    def prev_page(self):
        """Go to previous page"""
        current_tab = self.tab_widget.currentWidget()
        if current_tab and hasattr(current_tab, 'prev_page'):
            current_tab.prev_page()
            self.update_page_info()
            
    def next_page(self):
        """Go to next page"""
        current_tab = self.tab_widget.currentWidget()
        if current_tab and hasattr(current_tab, 'next_page'):
            current_tab.next_page()
            self.update_page_info()
            
    def update_page_info(self):
        """Update page info in toolbar"""
        current_tab = self.tab_widget.currentWidget()
        if current_tab and hasattr(current_tab, 'get_page_info'):
            current, total = current_tab.get_page_info()
            self.page_label.setText(f"Page: {current}/{total}")
            
    def save_settings(self):
        """Save settings"""
        config_dir = Path.home() / '.jo_reader'
        config_dir.mkdir(exist_ok=True)
        
        settings = {
            'recent_files': self.recent_files,
            'theme': self.current_theme,
            'zoom': self.zoom_level,
            'font_size': self.font_size.value(),
            'geometry': self.saveGeometry().data().hex()
        }
        
        with open(config_dir / 'settings.json', 'w') as f:
            json.dump(settings, f, indent=2)
            
    def load_settings(self):
        """Load settings"""
        config_file = Path.home() / '.jo_reader' / 'settings.json'
        
        if config_file.exists():
            try:
                with open(config_file, 'r') as f:
                    settings = json.load(f)
                    
                self.recent_files = settings.get('recent_files', [])
                self.current_theme = settings.get('theme', 'Default')
                self.zoom_level = settings.get('zoom', 1.0)
                font_size = settings.get('font_size', 14)
                
                self.theme_combo.setCurrentText(self.current_theme)
                self.font_size.setValue(font_size)
                
                if 'geometry' in settings:
                    self.restoreGeometry(QByteArray.fromHex(settings['geometry'].encode()))
                    
                # Update recent list
                for file in self.recent_files:
                    if Path(file).exists():
                        item = QListWidgetItem(Path(file).name)
                        item.setToolTip(file)
                        self.recent_list.addItem(item)
                        
            except Exception as e:
                print(f"Error loading settings: {e}")
                
    def closeEvent(self, event):
        """Handle close event"""
        self.save_settings()
        
        # Close all tabs
        for i in range(self.tab_widget.count()):
            widget = self.tab_widget.widget(i)
            if widget:
                widget.cleanup()
                
        event.accept()

class DocumentTab(QWidget):
    """Tab for displaying a document"""
    
    def __init__(self, file_path, parent=None):
        super().__init__(parent)
        self.file_path = file_path
        self.zoom_level = 1.0
        self.current_page = 0
        self.total_pages = 0
        self.background_color = "#FFFFFF"
        self.text_color = "#000000"
        self.font_size = 14
        self.toc_items = []
        self.html_content = []
        self.current_html_page = 0
        self.init_ui()
        self.load_document()
        
    def init_ui(self):
        layout = QVBoxLayout(self)
        
        # Create scroll area
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        
        # Content widget
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)
        self.content_layout.setContentsMargins(40, 40, 40, 40)
        self.content_layout.setSpacing(20)
        
        # Text display for HTML/Text/EPUB
        self.text_display = QTextBrowser()
        self.text_display.setOpenExternalLinks(True)
        self.text_display.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.content_layout.addWidget(self.text_display)
        
        # Image display for PDF/Images
        self.image_label = QLabel()
        self.image_label.setAlignment(Qt.AlignCenter)
        self.content_layout.addWidget(self.image_label)
        
        self.scroll_area.setWidget(self.content_widget)
        layout.addWidget(self.scroll_area)
        
        # Page navigation (for multi-page docs)
        self.nav_widget = QWidget()
        nav_layout = QHBoxLayout(self.nav_widget)
        
        self.prev_btn = QPushButton("◀ Previous")
        self.prev_btn.clicked.connect(self.prev_page)
        nav_layout.addWidget(self.prev_btn)
        
        self.page_spin = QSpinBox()
        self.page_spin.setMinimum(1)
        self.page_spin.valueChanged.connect(self.go_to_page)
        nav_layout.addWidget(self.page_spin)
        
        self.page_label = QLabel("/ 0")
        nav_layout.addWidget(self.page_label)
        
        self.next_btn = QPushButton("Next ▶")
        self.next_btn.clicked.connect(self.next_page)
        nav_layout.addWidget(self.next_btn)
        
        nav_layout.addStretch()
        layout.addWidget(self.nav_widget)
        
    def load_document(self):
        """Load document based on extension"""
        extension = Path(self.file_path).suffix.lower()
        
        try:
            if extension == '.pdf':
                self.load_pdf()
            elif extension in ['.txt', '.md']:
                self.load_text()
            elif extension in ['.html', '.htm']:
                self.load_html()
            elif extension == '.epub':
                self.load_epub()
            else:
                # Try to determine from MIME type
                mime_type, _ = mimetypes.guess_type(self.file_path)
                if mime_type and 'text' in mime_type:
                    self.load_text()
                else:
                    raise ValueError(f"Unsupported file type: {extension}")
                    
        except Exception as e:
            self.text_display.setText(f"Error loading document: {str(e)}")
            self.text_display.show()
            self.image_label.hide()
            self.nav_widget.hide()
            
    def load_pdf(self):
        """Load PDF file"""
        self.pdf_doc = fitz.open(self.file_path)
        self.total_pages = len(self.pdf_doc)
        
        # Setup navigation
        self.page_spin.setRange(1, self.total_pages)
        self.page_label.setText(f"/ {self.total_pages}")
        self.nav_widget.show()
        
        # Extract TOC
        self.extract_pdf_toc()
        
        # Display first page
        self.display_pdf_page(0)
        
    def extract_pdf_toc(self):
        """Extract table of contents from PDF"""
        self.toc_items = []
        try:
            toc = self.pdf_doc.get_toc()
            for item in toc:
                level, title, page = item
                self.toc_items.append({
                    'title': title,
                    'page': page - 1,  # Convert to 0-indexed
                    'type': 'pdf'
                })
        except:
            pass
            
    def display_pdf_page(self, page_num):
        """Display a PDF page with background override"""
        if not hasattr(self, 'pdf_doc'):
            return
            
        page = self.pdf_doc.load_page(page_num)
        
        # Apply zoom
        zoom = self.zoom_level * 1.5
        mat = fitz.Matrix(zoom, zoom)
        
        # Get pixmap with forced background
        pix = page.get_pixmap(matrix=mat)
        
        # Convert to QImage
        img_data = pix.samples
        qimage = QImage(img_data, pix.width, pix.height, pix.stride, QImage.Format_RGB888)
        
        # Apply background color OVERRIDE
        pixmap = QPixmap.fromImage(qimage)
        
        # Create new pixmap with forced background
        bg_pixmap = QPixmap(pixmap.size())
        bg_color = QColor(self.background_color)
        bg_pixmap.fill(bg_color)
        
        # Draw original image on top
        painter = QPainter(bg_pixmap)
        painter.drawPixmap(0, 0, pixmap)
        painter.end()
        
        # Display
        self.image_label.setPixmap(bg_pixmap)
        self.image_label.show()
        self.text_display.hide()
        
        # Update page info
        self.current_page = page_num
        self.page_spin.setValue(page_num + 1)
        
        # Update parent's page label
        if self.parent() and hasattr(self.parent(), 'update_page_info'):
            self.parent().update_page_info()
            
    def load_text(self):
        """Load text file"""
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except UnicodeDecodeError:
            with open(self.file_path, 'r', encoding='latin-1') as f:
                content = f.read()
                
        self.display_text(content)
        self.nav_widget.hide()
        
    def load_html(self):
        """Load HTML file - FIXED to handle complex HTML"""
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except UnicodeDecodeError:
            with open(self.file_path, 'r', encoding='latin-1') as f:
                content = f.read()
                
        # Clean and chunk HTML for navigation
        self.html_content = self.chunk_html(content, 10000)  # 10KB chunks
        self.total_pages = len(self.html_content)
        
        if self.total_pages > 1:
            self.page_spin.setRange(1, self.total_pages)
            self.page_label.setText(f"/ {self.total_pages}")
            self.nav_widget.show()
        else:
            self.nav_widget.hide()
            
        # Display first chunk
        self.display_html_content(0)
        
    def chunk_html(self, html, chunk_size):
        """Split HTML into readable chunks"""
        chunks = []
        
        # Parse HTML to get structure
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')
            
            # Remove scripts and styles
            for script in soup(["script", "style"]):
                script.decompose()
                
            # Get clean text with paragraphs
            text = soup.get_text(separator='\n\n')
            
            # Split by paragraphs
            paragraphs = text.split('\n\n')
            
            current_chunk = ""
            for para in paragraphs:
                if len(current_chunk) + len(para) > chunk_size and current_chunk:
                    chunks.append(current_chunk)
                    current_chunk = para
                else:
                    if current_chunk:
                        current_chunk += "\n\n" + para
                    else:
                        current_chunk = para
                        
            if current_chunk:
                chunks.append(current_chunk)
                
        except:
            # Fallback: simple text splitting
            chunks = [html[i:i+chunk_size] for i in range(0, len(html), chunk_size)]
            
        return chunks
        
    def display_html_content(self, chunk_num):
        """Display HTML chunk with CSS override"""
        if chunk_num < 0 or chunk_num >= len(self.html_content):
            return
            
        # FORCE CSS override for background and text colors
        css = f"""
        <style>
        body {{
            background-color: {self.background_color} !important;
            color: {self.text_color} !important;
            font-family: 'Georgia', 'Times New Roman', serif !important;
            font-size: {self.font_size * self.zoom_level}pt !important;
            line-height: 1.6 !important;
            margin: 0 !important;
            padding: 20px !important;
        }}
        
        /* Force all elements to inherit colors */
        * {{
            background-color: inherit !important;
            color: inherit !important;
            border-color: {self.text_color} !important;
        }}
        
        /* Specific element overrides */
        div, p, span, h1, h2, h3, h4, h5, h6, li, td, th {{
            background-color: inherit !important;
            color: inherit !important;
        }}
        
        /* Links */
        a {{
            color: #0066cc !important;
            text-decoration: underline !important;
        }}
        
        /* Code blocks */
        pre, code {{
            background-color: rgba(0, 0, 0, 0.05) !important;
            color: {self.text_color} !important;
            border: 1px solid rgba(0, 0, 0, 0.1) !important;
            padding: 10px !important;
            border-radius: 4px !important;
            font-family: 'Monaco', 'Courier New', monospace !important;
        }}
        
        /* Tables */
        table {{
            border-collapse: collapse !important;
            width: 100% !important;
        }}
        th, td {{
            border: 1px solid rgba(0, 0, 0, 0.2) !important;
            padding: 8px !important;
        }}
        </style>
        """
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            {css}
        </head>
        <body>
            {self.html_content[chunk_num]}
        </body>
        </html>
        """
        
        self.text_display.setHtml(html)
        self.text_display.show()
        self.image_label.hide()
        
        self.current_page = chunk_num
        self.page_spin.setValue(chunk_num + 1)
        
        if self.parent() and hasattr(self.parent(), 'update_page_info'):
            self.parent().update_page_info()
            
    def load_epub(self):
        """Load EPUB file with proper navigation"""
        if not EPUB_AVAILABLE:
            self.text_display.setText(
                "EPUB support requires: pip install EbookLib beautifulsoup4\n\n"
                "Install with: pip install EbookLib beautifulsoup4"
            )
            self.text_display.show()
            self.image_label.hide()
            self.nav_widget.hide()
            return
            
        try:
            self.epub_book = epub.read_epub(self.file_path)
            self.epub_items = []
            self.toc_items = []
            
            # Extract all readable items
            for item in self.epub_book.get_items():
                if item.get_type() == ebooklib.ITEM_DOCUMENT:
                    try:
                        soup = BeautifulSoup(item.get_content(), 'html.parser')
                        
                        # Remove scripts and styles
                        for script in soup(["script", "style"]):
                            script.decompose()
                            
                        # Get clean HTML
                        content = str(soup)
                        self.epub_items.append({
                            'content': content,
                            'title': soup.title.string if soup.title else "Untitled",
                            'size': len(content)
                        })
                        
                        # Add to TOC
                        self.toc_items.append({
                            'title': soup.title.string if soup.title else "Untitled",
                            'index': len(self.epub_items) - 1,
                            'type': 'epub'
                        })
                        
                    except Exception as e:
                        print(f"Error processing EPUB item: {e}")
                        continue
                        
            if not self.epub_items:
                raise ValueError("No readable content found in EPUB")
                
            self.total_pages = len(self.epub_items)
            
            # Setup navigation
            self.page_spin.setRange(1, self.total_pages)
            self.page_label.setText(f"/ {self.total_pages}")
            self.nav_widget.show()
            
            # Display first item
            self.display_epub_item(0)
            
        except Exception as e:
            self.text_display.setText(f"Error loading EPUB: {str(e)}\n\nMake sure EbookLib and beautifulsoup4 are installed.")
            self.text_display.show()
            self.image_label.hide()
            self.nav_widget.hide()
            
    def display_epub_item(self, item_num):
        """Display EPUB item with CSS override"""
        if not hasattr(self, 'epub_items') or item_num < 0 or item_num >= len(self.epub_items):
            return
            
        # FORCE CSS override
        css = f"""
        <style>
        body {{
            background-color: {self.background_color} !important;
            color: {self.text_color} !important;
            font-family: 'Georgia', 'Times New Roman', serif !important;
            font-size: {self.font_size * self.zoom_level}pt !important;
            line-height: 1.6 !important;
            margin: 0 !important;
            padding: 40px !important;
            max-width: 800px !important;
            margin: 0 auto !important;
        }}
        
        /* Force all elements to inherit */
        * {{
            background-color: inherit !important;
            color: inherit !important;
        }}
        
        /* Specific overrides */
        div, p, span, h1, h2, h3, h4, h5, h6 {{
            background-color: inherit !important;
            color: inherit !important;
            margin-top: 1em !important;
            margin-bottom: 0.5em !important;
        }}
        
        p {{
            text-align: justify !important;
            margin-bottom: 1em !important;
        }}
        
        a {{
            color: #0066cc !important;
        }}
        
        img {{
            max-width: 100% !important;
            height: auto !important;
        }}
        </style>
        """
        
        item = self.epub_items[item_num]
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <title>{item['title']}</title>
            {css}
        </head>
        <body>
            <h1>{item['title']}</h1>
            {item['content']}
        </body>
        </html>
        """
        
        self.text_display.setHtml(html)
        self.text_display.show()
        self.image_label.hide()
        
        self.current_page = item_num
        self.page_spin.setValue(item_num + 1)
        
        if self.parent() and hasattr(self.parent(), 'update_page_info'):
            self.parent().update_page_info()
            
    def display_text(self, content):
        """Display plain text with styling"""
        # Convert to HTML with styling
        html_content = content.replace('\n', '<br>')
        
        css = f"""
        <style>
        body {{
            background-color: {self.background_color} !important;
            color: {self.text_color} !important;
            font-family: 'Courier New', monospace !important;
            font-size: {self.font_size * self.zoom_level}pt !important;
            line-height: 1.6 !important;
            margin: 0 !important;
            padding: 20px !important;
            white-space: pre-wrap !important;
        }}
        </style>
        """
        
        html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            {css}
        </head>
        <body>
            {html_content}
        </body>
        </html>
        """
        
        self.text_display.setHtml(html)
        self.text_display.show()
        self.image_label.hide()
        
    def set_zoom(self, zoom_level):
        """Set zoom level"""
        self.zoom_level = zoom_level
        
        if hasattr(self, 'pdf_doc'):
            self.display_pdf_page(self.current_page)
        elif hasattr(self, 'html_content'):
            self.display_html_content(self.current_page)
        elif hasattr(self, 'epub_items'):
            self.display_epub_item(self.current_page)
        else:
            # For plain text, adjust font
            self.set_font_size(self.font_size)
            
    def set_background(self, color):
        """Set background color - FORCES override"""
        self.background_color = color
        
        # Update display immediately
        if hasattr(self, 'pdf_doc'):
            self.display_pdf_page(self.current_page)
        elif hasattr(self, 'html_content'):
            self.display_html_content(self.current_page)
        elif hasattr(self, 'epub_items'):
            self.display_epub_item(self.current_page)
        else:
            # Re-display text with new background
            self.set_font_size(self.font_size)
            
    def set_font_size(self, size):
        """Set font size"""
        self.font_size = size
        
        # Update display
        if hasattr(self, 'html_content'):
            self.display_html_content(self.current_page)
        elif hasattr(self, 'epub_items'):
            self.display_epub_item(self.current_page)
        else:
            # For text display
            css = f"""
            <style>
            body {{
                background-color: {self.background_color} !important;
                color: {self.text_color} !important;
                font-size: {self.font_size * self.zoom_level}pt !important;
            }}
            </style>
            """
            
            current_html = self.text_display.toHtml()
            if '<style>' not in current_html:
                current_html = f'<style>{css}</style>{current_html}'
            else:
                # Replace existing style
                import re
                current_html = re.sub(r'<style>.*?</style>', f'<style>{css}</style>', current_html, flags=re.DOTALL)
                
            self.text_display.setHtml(current_html)
            
    def apply_theme(self, theme):
        """Apply theme colors"""
        self.background_color = theme['bg']
        self.text_color = theme['text']
        
        # Force update display
        self.set_background(theme['bg'])
        
    def prev_page(self):
        """Go to previous page"""
        if self.current_page > 0:
            if hasattr(self, 'pdf_doc'):
                self.display_pdf_page(self.current_page - 1)
            elif hasattr(self, 'html_content'):
                self.display_html_content(self.current_page - 1)
            elif hasattr(self, 'epub_items'):
                self.display_epub_item(self.current_page - 1)
                
    def next_page(self):
        """Go to next page"""
        if hasattr(self, 'pdf_doc'):
            if self.current_page < self.total_pages - 1:
                self.display_pdf_page(self.current_page + 1)
        elif hasattr(self, 'html_content'):
            if self.current_page < len(self.html_content) - 1:
                self.display_html_content(self.current_page + 1)
        elif hasattr(self, 'epub_items'):
            if self.current_page < len(self.epub_items) - 1:
                self.display_epub_item(self.current_page + 1)
                
    def go_to_page(self, page):
        """Go to specific page"""
        page_idx = page - 1  # Convert to 0-indexed
        
        if hasattr(self, 'pdf_doc'):
            if 0 <= page_idx < self.total_pages:
                self.display_pdf_page(page_idx)
        elif hasattr(self, 'html_content'):
            if 0 <= page_idx < len(self.html_content):
                self.display_html_content(page_idx)
        elif hasattr(self, 'epub_items'):
            if 0 <= page_idx < len(self.epub_items):
                self.display_epub_item(page_idx)
                
    def get_page_info(self):
        """Get current page info"""
        current = self.current_page + 1
        if hasattr(self, 'pdf_doc'):
            total = self.total_pages
        elif hasattr(self, 'html_content'):
            total = len(self.html_content)
        elif hasattr(self, 'epub_items'):
            total = len(self.epub_items)
        else:
            total = 1
            
        return current, total
        
    def navigate_to(self, toc_item):
        """Navigate to TOC item"""
        if toc_item['type'] == 'pdf':
            self.go_to_page(toc_item['page'] + 1)
        elif toc_item['type'] == 'epub':
            self.display_epub_item(toc_item['index'])
            
    def cleanup(self):
        """Cleanup resources"""
        if hasattr(self, 'pdf_doc'):
            self.pdf_doc.close()

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Jo Reader")
    app.setStyle("Fusion")
    
    # Create and show main window
    reader = DocumentReader()
    reader.show()
    
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()
