import json
from pathlib import Path
from typing import Dict

class ThemeManager:
    """Manage application themes"""
    
    def __init__(self):
        self.themes = self.load_default_themes()
        self.load_custom_themes()
        
    def load_default_themes(self) -> Dict:
        """Load default themes"""
        return {
            "Default": {
                "name": "Default",
                "background": "#FFFFFF",
                "text": "#000000",
                "sidebar": "#F5F5F5",
                "accent": "#2196F3",
                "stylesheet": self.create_stylesheet("#FFFFFF", "#000000", "#F5F5F5", "#2196F3")
            },
            "Catppuccin": {
                "name": "Catppuccin",
                "background": "#1E1E2E",
                "text": "#CDD6F4",
                "sidebar": "#181825",
                "accent": "#89B4FA",
                "stylesheet": self.create_stylesheet("#1E1E2E", "#CDD6F4", "#181825", "#89B4FA")
            },
            "Cobalt": {
                "name": "Cobalt",
                "background": "#193549",
                "text": "#FFFFFF",
                "sidebar": "#0D3A58",
                "accent": "#FFC600",
                "stylesheet": self.create_stylesheet("#193549", "#FFFFFF", "#0D3A58", "#FFC600")
            },
            "Everforest": {
                "name": "Everforest",
                "background": "#2D353B",
                "text": "#D3C6AA",
                "sidebar": "#343F44",
                "accent": "#A7C080",
                "stylesheet": self.create_stylesheet("#2D353B", "#D3C6AA", "#343F44", "#A7C080")
            },
            "Evergreen": {
                "name": "Evergreen",
                "background": "#1A472A",
                "text": "#B6E0B8",
                "sidebar": "#0F2D1A",
                "accent": "#4CAF50",
                "stylesheet": self.create_stylesheet("#1A472A", "#B6E0B8", "#0F2D1A", "#4CAF50")
            },
            "Dark": {
                "name": "Dark",
                "background": "#1E1E1E",
                "text": "#D4D4D4",
                "sidebar": "#252525",
                "accent": "#569CD6",
                "stylesheet": self.create_stylesheet("#1E1E1E", "#D4D4D4", "#252525", "#569CD6")
            },
            "Solarized": {
                "name": "Solarized",
                "background": "#002B36",
                "text": "#839496",
                "sidebar": "#073642",
                "accent": "#2AA198",
                "stylesheet": self.create_stylesheet("#002B36", "#839496", "#073642", "#2AA198")
            }
        }
        
    def load_custom_themes(self):
        """Load custom themes from themes directory"""
        themes_dir = Path("themes")
        if themes_dir.exists():
            for theme_file in themes_dir.glob("*.json"):
                try:
                    with open(theme_file, 'r') as f:
                        theme_data = json.load(f)
                        self.themes[theme_data["name"]] = theme_data
                except Exception as e:
                    print(f"Error loading theme {theme_file}: {e}")
                    
    def create_stylesheet(self, bg_color, text_color, sidebar_color, accent_color):
        """Create Qt stylesheet from colors"""
        return f"""
        QMainWindow {{
            background-color: {sidebar_color};
        }}
        
        QWidget#sidebar {{
            background-color: {sidebar_color};
            border: none;
        }}
        
        QGroupBox {{
            background-color: {sidebar_color};
            color: {text_color};
            border: 1px solid {accent_color};
            border-radius: 5px;
            margin-top: 10px;
            padding-top: 10px;
            font-weight: bold;
        }}
        
        QGroupBox::title {{
            subcontrol-origin: margin;
            left: 10px;
            padding: 0 5px 0 5px;
        }}
        
        QListWidget, QTreeWidget {{
            background-color: {sidebar_color};
            color: {text_color};
            border: 1px solid #555555;
            border-radius: 3px;
            padding: 5px;
        }}
        
        QListWidget::item:selected, QTreeWidget::item:selected {{
            background-color: {accent_color};
            color: white;
        }}
        
        QListWidget::item:hover, QTreeWidget::item:hover {{
            background-color: rgba(255, 255, 255, 0.1);
        }}
        
        QPushButton {{
            background-color: {accent_color};
            color: white;
            border: none;
            padding: 8px 16px;
            border-radius: 4px;
            font-weight: bold;
        }}
        
        QPushButton:hover {{
            background-color: {self.adjust_color(accent_color, 20)};
        }}
        
        QPushButton:pressed {{
            background-color: {self.adjust_color(accent_color, -20)};
        }}
        
        QSlider::groove:horizontal {{
            border: 1px solid #555555;
            height: 4px;
            background: {sidebar_color};
            border-radius: 2px;
        }}
        
        QSlider::handle:horizontal {{
            background: {accent_color};
            border: 1px solid #555555;
            width: 18px;
            margin: -2px 0;
            border-radius: 9px;
        }}
        
        QStatusBar {{
            background-color: {sidebar_color};
            color: {text_color};
            border-top: 1px solid #555555;
        }}
        
        QProgressBar {{
            border: 1px solid #555555;
            border-radius: 3px;
            text-align: center;
        }}
        
        QProgressBar::chunk {{
            background-color: {accent_color};
            border-radius: 3px;
        }}
        
        QToolBar {{
            background-color: {sidebar_color};
            border: none;
            spacing: 5px;
        }}
        
        QToolButton {{
            background-color: rgba(255, 255, 255, 0.1);
            color: {text_color};
            border: 1px solid #555555;
            border-radius: 3px;
            padding: 5px;
        }}
        
        QToolButton:hover {{
            background-color: rgba(255, 255, 255, 0.2);
        }}
        
        QLabel {{
            color: {text_color};
        }}
        """
        
    def adjust_color(self, hex_color, amount):
        """Adjust color brightness"""
        hex_color = hex_color.lstrip('#')
        rgb = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        
        adjusted = []
        for component in rgb:
            new_component = max(0, min(255, component + amount))
            adjusted.append(new_component)
            
        return f"#{adjusted[0]:02x}{adjusted[1]:02x}{adjusted[2]:02x}"
        
    def get_theme(self, theme_name: str) -> Dict:
        """Get theme by name"""
        return self.themes.get(theme_name, self.themes["Default"])
        
    def save_theme(self, theme_data: Dict):
        """Save a custom theme"""
        themes_dir = Path("themes")
        themes_dir.mkdir(exist_ok=True)
        
        theme_file = themes_dir / f"{theme_data['name'].lower().replace(' ', '_')}.json"
        with open(theme_file, 'w') as f:
            json.dump(theme_data, f, indent=2)
            
        self.themes[theme_data["name"]] = theme_data
