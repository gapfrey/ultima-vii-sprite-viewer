import os
import sys
from typing import Optional, Dict

from PyQt5 import QtWidgets, QtCore, QtGui
from PIL import Image

from vga_file import VgaFile


class SimpleSpriteViewer(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Ultima VII Sprite Viewer")
        self.vga_file: Optional[VgaFile] = None
        self.selected_shape_id: Optional[int] = None
        self.shape_names: Dict[int, str] = {}
        
        # Set a reasonable default size
        self.resize(1200, 800)
        
        # Set larger font for better readability
        font = self.font()
        font.setPointSize(10)  # Increase from default 8-9 to 10
        self.setFont(font)
        
        self._build_ui()
        self._create_menu_bar()
    
    def _build_ui(self):
        # Central widget with horizontal layout
        central_widget = QtWidgets.QWidget()
        self.setCentralWidget(central_widget)
        
        layout = QtWidgets.QHBoxLayout(central_widget)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setSpacing(10)
        
        # Left side - File selection
        left_panel = QtWidgets.QWidget()
        left_panel.setFixedWidth(300)
        left_layout = QtWidgets.QVBoxLayout(left_panel)
        
        # Game selection group
        game_group = QtWidgets.QGroupBox("Game Selection")
        game_layout = QtWidgets.QVBoxLayout(game_group)
        
        self.game_radio_bg = QtWidgets.QRadioButton("Ultima VII: The Black Gate (1024 shapes)")
        self.game_radio_si = QtWidgets.QRadioButton("Ultima VII: Serpent Isle (1132 shapes)")
        self.game_radio_bg.setChecked(True)  # Default to Black Gate
        
        game_layout.addWidget(self.game_radio_bg)
        game_layout.addWidget(self.game_radio_si)
        
        left_layout.addWidget(game_group)
        
        # File selection group
        file_group = QtWidgets.QGroupBox("File Selection")
        file_layout = QtWidgets.QFormLayout(file_group)
        
        # SHAPES.VGA selection
        self.shapes_edit = QtWidgets.QLineEdit()
        self.shapes_btn = QtWidgets.QPushButton("Browse...")
        self.shapes_btn.clicked.connect(self._browse_shapes)
        shapes_layout = QtWidgets.QHBoxLayout()
        shapes_layout.addWidget(self.shapes_edit)
        shapes_layout.addWidget(self.shapes_btn)
        file_layout.addRow("SHAPES.VGA*:", shapes_layout)
        
        # PALETTES.FLX selection
        self.palette_edit = QtWidgets.QLineEdit()
        self.palette_btn = QtWidgets.QPushButton("Browse...")
        self.palette_btn.clicked.connect(self._browse_palette)
        palette_layout = QtWidgets.QHBoxLayout()
        palette_layout.addWidget(self.palette_edit)
        palette_layout.addWidget(self.palette_btn)
        file_layout.addRow("PALETTES.FLX*:", palette_layout)
        
        # TEXT.flx selection (optional for names)
        self.text_edit = QtWidgets.QLineEdit()
        self.text_btn = QtWidgets.QPushButton("Browse...")
        self.text_btn.clicked.connect(self._browse_text)
        text_layout = QtWidgets.QHBoxLayout()
        text_layout.addWidget(self.text_edit)
        text_layout.addWidget(self.text_btn)
        file_layout.addRow("TEXT.FLX (optional):", text_layout)
        
        # Load button
        self.load_btn = QtWidgets.QPushButton("Load Sprites")
        self.load_btn.clicked.connect(self._load_sprites)
        self.load_btn.setEnabled(False)
        
        # Progress bar
        self.progress_bar = QtWidgets.QProgressBar()
        self.progress_bar.setVisible(False)
        
        # Output folder selection
        output_group = QtWidgets.QGroupBox("Export Settings")
        output_layout = QtWidgets.QFormLayout(output_group)
        
        output_folder_layout = QtWidgets.QHBoxLayout()
        self.output_edit = QtWidgets.QLineEdit()
        self.output_edit.setPlaceholderText("Select output folder...")
        self.output_folder_btn = QtWidgets.QPushButton("Browse...")
        self.output_folder_btn.clicked.connect(self._browse_output_folder)
        output_folder_layout.addWidget(self.output_edit)
        output_folder_layout.addWidget(self.output_folder_btn)
        output_layout.addRow("Output Folder:", output_folder_layout)
        
        # Export options group
        export_group = QtWidgets.QGroupBox("Export Options")
        export_layout = QtWidgets.QVBoxLayout(export_group)
        
        # Export type selection
        self.export_all_radio = QtWidgets.QRadioButton("Export All")
        self.export_tiles_radio = QtWidgets.QRadioButton("Export Tiles Only (0-149)")
        self.export_shapes_radio = QtWidgets.QRadioButton("Export Shapes Only (150+)")
        self.export_all_radio.setChecked(True)  # Default to all
        
        export_layout.addWidget(self.export_all_radio)
        export_layout.addWidget(self.export_tiles_radio)
        export_layout.addWidget(self.export_shapes_radio)
        
        # Upscaling option
        self.upscale_checkbox = QtWidgets.QCheckBox("2x Upscale (for better visibility)")
        export_layout.addWidget(self.upscale_checkbox)
        
        # Export button
        self.export_btn = QtWidgets.QPushButton("Export Selected")
        self.export_btn.clicked.connect(self._export_all_shapes)
        self.export_btn.setEnabled(False)
        
        left_layout.addWidget(file_group)
        left_layout.addWidget(self.load_btn)
        left_layout.addWidget(export_group)
        left_layout.addWidget(self.progress_bar)
        left_layout.addWidget(output_group)
        left_layout.addWidget(self.export_btn)
        left_layout.addStretch()
        
        # Middle panel - Sprite grid
        middle_panel = QtWidgets.QWidget()
        middle_layout = QtWidgets.QVBoxLayout(middle_panel)
        
        # Scroll area for sprites
        self.scroll_area = QtWidgets.QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAsNeeded)
        self.scroll_area.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAsNeeded)
        
        # Container for sprite grid
        self.sprite_container = QtWidgets.QWidget()
        self.sprite_layout = QtWidgets.QGridLayout(self.sprite_container)
        self.sprite_layout.setSpacing(5)
        
        self.scroll_area.setWidget(self.sprite_container)
        middle_layout.addWidget(self.scroll_area)
        
        # Right panel - Frame viewer
        right_panel = QtWidgets.QWidget()
        right_panel.setFixedWidth(300)
        right_layout = QtWidgets.QVBoxLayout(right_panel)
        
        # Frame viewer group
        frame_group = QtWidgets.QGroupBox("Frames")
        frame_layout = QtWidgets.QVBoxLayout(frame_group)
        
        # Frame scroll area
        self.frame_scroll_area = QtWidgets.QScrollArea()
        self.frame_scroll_area.setWidgetResizable(True)
        self.frame_scroll_area.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAsNeeded)
        self.frame_scroll_area.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAsNeeded)
        
        # Container for frame grid
        self.frame_container = QtWidgets.QWidget()
        self.frame_layout = QtWidgets.QGridLayout(self.frame_container)
        self.frame_layout.setSpacing(5)
        
        self.frame_scroll_area.setWidget(self.frame_container)
        frame_layout.addWidget(self.frame_scroll_area)
        
        right_layout.addWidget(frame_group)
        
        # Add panels to main layout
        layout.addWidget(left_panel)
        layout.addWidget(middle_panel, 1)  # Middle panel takes remaining space
        layout.addWidget(right_panel)
        
        # Add status bar with footnotes
        self.status_bar = self.statusBar()
        self.status_bar.showMessage("* Required files | TEXT.FLX is optional and provides shape names")
        
        # Connect file edit changes to enable/disable load button and clear sprites
        self.shapes_edit.textChanged.connect(self._on_file_changed)
        self.palette_edit.textChanged.connect(self._on_file_changed)
        self.text_edit.textChanged.connect(self._on_file_changed)
        self.output_edit.textChanged.connect(self._check_export_ready)
    
    def _create_menu_bar(self):
        """Create the application menu bar."""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu('&File')
        
        # Exit action
        exit_action = QtWidgets.QAction('E&xit', self)
        exit_action.setShortcut('Ctrl+Q')
        exit_action.setStatusTip('Exit the application')
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # Help menu
        help_menu = menubar.addMenu('&Help')
        
        # About action
        about_action = QtWidgets.QAction('&About', self)
        about_action.setStatusTip('About this application')
        about_action.triggered.connect(self._show_about_dialog)
        help_menu.addAction(about_action)
    
    def _show_about_dialog(self):
        """Show the About dialog."""
        about_dialog = QtWidgets.QDialog(self)
        about_dialog.setWindowTitle("About Ultima VII Sprite Viewer")
        about_dialog.setModal(True)
        
        # Set minimum size and allow resizing
        about_dialog.setMinimumSize(500, 400)
        about_dialog.resize(600, 500)  # Set initial size larger
        
        # Create scroll area for content
        scroll_area = QtWidgets.QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        scroll_area.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAsNeeded)
        
        # Create content widget
        content_widget = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(content_widget)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)
        
        # Title
        title_label = QtWidgets.QLabel("Ultima VII Sprite Viewer")
        title_label.setStyleSheet("font-size: 20px; font-weight: bold; margin: 10px;")
        title_label.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(title_label)
        
        # Version
        version_label = QtWidgets.QLabel("Version 1.0.0")
        version_label.setStyleSheet("font-size: 12px;")
        version_label.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(version_label)
        
        # Description
        desc_text = """
        A tool for viewing and exporting sprites from Ultima VII game files.
        
        This application allows you to:
        • Browse sprites from SHAPES.VGA files
        • View all frames of selected shapes
        • Export sprites to PNG format with proper naming
        • Use shape names from TEXT.FLX when available
        """
        
        desc_label = QtWidgets.QLabel(desc_text)
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet("margin: 10px; font-size: 11px;")
        layout.addWidget(desc_label)
        
        # Developer info
        dev_label = QtWidgets.QLabel("Developed by: UrAnt")
        dev_label.setAlignment(QtCore.Qt.AlignCenter)
        dev_label.setStyleSheet("font-style: italic; font-size: 12px;")
        layout.addWidget(dev_label)
        
        # GitHub link (placeholder)
        github_label = QtWidgets.QLabel("GitHub: [Your Repository URL]")
        github_label.setAlignment(QtCore.Qt.AlignCenter)
        github_label.setStyleSheet("color: blue; text-decoration: underline; font-size: 11px;")
        layout.addWidget(github_label)
        
        # License section
        license_text = """
        License: MIT License
        
        This software is provided as-is for educational and personal use.
        
        IMPORTANT LEGAL NOTICE:
        This tool is designed to work with Ultima VII game files (SHAPES.VGA, 
        PALETTES.FLX, TEXT.FLX). These game files are proprietary and copyrighted 
        by Electronic Arts Inc. and/or their respective owners. This tool does NOT 
        include or distribute any copyrighted game files.
        
        Users must own legitimate copies of Ultima VII to use this tool with 
        their own game files. The developers of this tool are not responsible 
        for any copyright infringement by users.
        """
        
        license_label = QtWidgets.QLabel(license_text)
        license_label.setWordWrap(True)
        license_label.setStyleSheet("margin: 10px; font-size: 11px; background: #f0f0f0; padding: 10px; border: 1px solid #ccc;")
        layout.addWidget(license_label)
        
        # Close button
        close_button = QtWidgets.QPushButton("Close")
        close_button.clicked.connect(about_dialog.accept)
        close_button.setMaximumWidth(100)
        button_layout = QtWidgets.QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(close_button)
        button_layout.addStretch()
        layout.addLayout(button_layout)
        
        # Set content widget to scroll area
        scroll_area.setWidget(content_widget)
        
        # Create main dialog layout
        main_layout = QtWidgets.QVBoxLayout(about_dialog)
        main_layout.addWidget(scroll_area)
        
        # Ensure proper sizing
        about_dialog.adjustSize()
        
        about_dialog.exec_()
    
    def _browse_shapes(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Select SHAPES.VGA", "", "SHAPES.VGA (SHAPES.VGA);;All Files (*.*)"
        )
        if path:
            if os.path.basename(path).upper() != "SHAPES.VGA":
                QtWidgets.QMessageBox.warning(self, "Invalid File", "Please select the file named SHAPES.VGA.")
                return
            self.shapes_edit.setText(path)
    
    def _browse_palette(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Select PALETTES.FLX", "", "PALETTES.FLX (PALETTES.FLX);;All Files (*.*)"
        )
        if path:
            if os.path.basename(path).upper() != "PALETTES.FLX":
                QtWidgets.QMessageBox.warning(self, "Invalid File", "Please select the file named PALETTES.FLX.")
                return
            self.palette_edit.setText(path)
    
    def _browse_text(self):
        path, _ = QtWidgets.QFileDialog.getOpenFileName(
            self, "Select TEXT.FLX", "", "TEXT.FLX (TEXT.FLX);;All Files (*.*)"
        )
        if path:
            if os.path.basename(path).upper() != "TEXT.FLX":
                QtWidgets.QMessageBox.warning(self, "Invalid File", "Please select the file named TEXT.FLX.")
                return
            self.text_edit.setText(path)
    
    def _browse_output_folder(self):
        path = QtWidgets.QFileDialog.getExistingDirectory(
            self, "Select Output Folder"
        )
        if path:
            self.output_edit.setText(path)
    
    def _check_export_ready(self):
        """Check if export button should be enabled."""
        output_folder = self.output_edit.text().strip()
        ready = (os.path.isdir(output_folder) and 
                 self.vga_file is not None and 
                 self.load_btn.isEnabled() == False)  # Sprites are loaded
        self.export_btn.setEnabled(ready)
    
    def _on_file_changed(self):
        """Called when file paths change - clear sprites and check if ready to load."""
        # Clear existing sprites when files change
        self._clear_sprites()
        
        # Check if files are ready
        self._check_files_ready()
        # Check if export is ready
        self._check_export_ready()
    
    def _check_files_ready(self):
        shapes = self.shapes_edit.text().strip()
        palette = self.palette_edit.text().strip()
        ready = (os.path.isfile(shapes) and os.path.basename(shapes).upper() == "SHAPES.VGA" and
                 os.path.isfile(palette) and os.path.basename(palette).upper() == "PALETTES.FLX")
        self.load_btn.setEnabled(ready)
    
    def _load_sprites(self):
        shapes_path = self.shapes_edit.text().strip()
        palette_path = self.palette_edit.text().strip()
        
        try:
            # Clear existing sprites
            self._clear_sprites()
            
            # Disable load button and file inputs, show progress
            self.load_btn.setEnabled(False)
            self._set_file_inputs_enabled(False)
            self.progress_bar.setVisible(True)
            self.progress_bar.setValue(0)
            self.status_bar.showMessage("Loading VGA file...")
            QtWidgets.QApplication.processEvents()
            
            # Load VGA file
            self.vga_file = VgaFile(shapes_path, palette_path)
            self.vga_file.load()
            
            self.status_bar.showMessage("Loading shape names...")
            QtWidgets.QApplication.processEvents()
            
            # Load shape names if TEXT.flx is available
            self._load_shape_names()
            
            self.status_bar.showMessage("Loading sprite grid...")
            QtWidgets.QApplication.processEvents()
            
            # Load sprites (frame 0 only) with progress
            self._load_sprite_grid_with_progress()
            
            # Hide progress bar - sprites are loaded
            self.progress_bar.setVisible(False)
            
            # Re-enable file inputs
            self._set_file_inputs_enabled(True)
            
            # Update status bar
            max_shapes = 1024 if self.game_radio_bg.isChecked() else 1132
            num_shapes = min(self.vga_file.get_num_shapes(), max_shapes)
            has_names = bool(self.shape_names)
            status_msg = f"Loaded {num_shapes} shapes"
            if has_names:
                status_msg += " with names"
            else:
                status_msg += " (no names - TEXT.FLX not provided)"
            self.status_bar.showMessage(status_msg)
            
            # Check if export is ready
            self._check_export_ready()
            
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Error", f"Failed to load sprites: {e}")
            self.progress_bar.setVisible(False)
            self._set_file_inputs_enabled(True)  # Re-enable file inputs on error
            self._check_files_ready()  # Re-enable button if files are still valid
    
    def _set_file_inputs_enabled(self, enabled: bool):
        """Enable or disable file input fields."""
        self.shapes_edit.setEnabled(enabled)
        self.shapes_btn.setEnabled(enabled)
        self.palette_edit.setEnabled(enabled)
        self.palette_btn.setEnabled(enabled)
        self.text_edit.setEnabled(enabled)
        self.text_btn.setEnabled(enabled)
        self.game_radio_bg.setEnabled(enabled)
        self.game_radio_si.setEnabled(enabled)
        self.export_all_radio.setEnabled(enabled)
        self.export_tiles_radio.setEnabled(enabled)
        self.export_shapes_radio.setEnabled(enabled)
        self.upscale_checkbox.setEnabled(enabled)
    
    def _clear_sprites(self):
        """Clear all sprites from the grid."""
        while self.sprite_layout.count():
            item = self.sprite_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        
        # Clear frames and reset selection
        self._clear_frames()
        self.selected_shape_id = None
        self.shape_names.clear()
        
        # Reset status bar
        self.status_bar.showMessage("* Required files | TEXT.FLX is optional and provides shape names")
    
    def _read_text_name(self, shape_id: int, text_data: bytes) -> str:
        """Read shape name from TEXT.flx data."""
        try:
            # Calculate the offset for the requested shape_id
            offset = 0x80 + shape_id * 8  # indexes start at byte 0x80 and have 8 bytes each
            # Extract the bytes for the specified shape_id
            text_offset = text_data[offset:offset+4]
            text_length = text_data[offset+4:offset+8]
            # Unpack the bytes to an integer
            offset_bits = int.from_bytes(text_offset, 'little')
            length_bits = int.from_bytes(text_length, 'little')
            
            if length_bits == 1:
                return f"unnamed #{shape_id:03X}"
            else:
                return text_data[offset_bits:offset_bits+length_bits-1].decode('utf-8', errors='replace')
        except Exception:
            return f"unnamed #{shape_id:03X}"
    
    def _load_shape_names(self):
        """Load shape names from TEXT.flx if available."""
        text_path = self.text_edit.text().strip()
        if not text_path or not os.path.isfile(text_path):
            return
        
        try:
            with open(text_path, "rb") as file:
                text_data = file.read()
            
            # Get max shapes based on game selection
            max_shapes = 1024 if self.game_radio_bg.isChecked() else 1132
            num_shapes = min(self.vga_file.get_num_shapes(), max_shapes)
            
            for shape_id in range(num_shapes):
                name = self._read_text_name(shape_id, text_data)
                self.shape_names[shape_id] = name
                
                # Update UI every 50 shapes to keep it responsive
                if shape_id % 50 == 0:
                    QtWidgets.QApplication.processEvents()
                
        except Exception as e:
            print(f"Warning: Could not load shape names: {e}")
    
    def _load_sprite_grid_with_progress(self):
        """Load all sprites (frame 0 only) into the grid with progress updates."""
        if not self.vga_file:
            return
        
        # Get max shapes based on game selection
        max_shapes = 1024 if self.game_radio_bg.isChecked() else 1132
        num_shapes = min(self.vga_file.get_num_shapes(), max_shapes)
        cols = 20  # Number of columns in the grid
        
        # Set progress bar range
        self.progress_bar.setMaximum(num_shapes)
        
        for shape_id in range(num_shapes):
            try:
                # Get frame 0 pixels
                pixels = self.vga_file.get_frame_pixels(shape_id, 0)
                if not pixels:
                    continue
                
                # Convert to QImage
                img = self._pixels_to_qimage(pixels)
                if img is None:
                    continue
                
                # Create sprite widget
                sprite_widget = self._create_sprite_widget(shape_id, img)
                
                # Add to grid
                row = shape_id // cols
                col = shape_id % cols
                self.sprite_layout.addWidget(sprite_widget, row, col)
                
            except Exception:
                # Skip errors for individual sprites
                pass
            
            # Update progress and UI more frequently
            self.progress_bar.setValue(shape_id + 1)
            if shape_id % 10 == 0:  # Update UI every 10 sprites
                QtWidgets.QApplication.processEvents()  # Keep UI responsive
    
    def _create_sprite_widget(self, shape_id: int, image: QtGui.QImage) -> QtWidgets.QWidget:
        """Create a widget to display a single sprite."""
        widget = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(widget)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(2)
        
        # Image label
        label = QtWidgets.QLabel()
        label.setAlignment(QtCore.Qt.AlignCenter)
        label.setStyleSheet("border: 1px solid #ccc; background: #f0f0f0;")
        
        # Convert QImage to QPixmap and set it
        pixmap = QtGui.QPixmap.fromImage(image)
        label.setPixmap(pixmap)
        
        # Shape ID and name label
        shape_name = self.shape_names.get(shape_id, f"Shape {shape_id}")
        id_label = QtWidgets.QLabel(f"{shape_id}: {shape_name}")
        id_label.setAlignment(QtCore.Qt.AlignCenter)
        id_label.setStyleSheet("font-size: 11px; color: #666; font-weight: bold;")
        id_label.setWordWrap(True)
        
        layout.addWidget(label)
        layout.addWidget(id_label)
        
        # Make widget clickable
        widget.mousePressEvent = lambda event: self._on_sprite_clicked(shape_id, widget)
        widget.setCursor(QtCore.Qt.PointingHandCursor)
        
        return widget
    
    def _on_sprite_clicked(self, shape_id: int, widget: QtWidgets.QWidget):
        """Handle sprite click - toggle selection and show frames."""
        if self.selected_shape_id == shape_id:
            # Deselect if already selected
            self._deselect_sprite(widget)
            self.selected_shape_id = None
            self._clear_frames()
        else:
            # Deselect previous selection
            if self.selected_shape_id is not None:
                self._deselect_all_sprites()
            
            # Select new sprite
            self._select_sprite(widget)
            self.selected_shape_id = shape_id
            self._load_frames(shape_id)
    
    def _select_sprite(self, widget: QtWidgets.QWidget):
        """Add red border to selected sprite."""
        widget.setStyleSheet("border: 2px solid red;")
    
    def _deselect_sprite(self, widget: QtWidgets.QWidget):
        """Remove red border from sprite."""
        widget.setStyleSheet("")
    
    def _deselect_all_sprites(self):
        """Remove selection from all sprites."""
        for i in range(self.sprite_layout.count()):
            item = self.sprite_layout.itemAt(i)
            if item and item.widget():
                item.widget().setStyleSheet("")
    
    def _clear_frames(self):
        """Clear all frames from the frame viewer."""
        while self.frame_layout.count():
            item = self.frame_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
    
    def _load_frames(self, shape_id: int):
        """Load all frames for the selected shape."""
        if not self.vga_file:
            return
        
        self._clear_frames()
        
        # Get number of frames for this shape
        num_frames = self.vga_file.get_num_frames(shape_id)
        cols = 4  # Number of columns in frame grid
        
        for frame_id in range(num_frames):
            try:
                # Get frame pixels
                pixels = self.vga_file.get_frame_pixels(shape_id, frame_id)
                if not pixels:
                    continue
                
                # Convert to QImage
                img = self._pixels_to_qimage(pixels)
                if img is None:
                    continue
                
                # Create frame widget
                frame_widget = self._create_frame_widget(shape_id, frame_id, img)
                
                # Add to grid
                row = frame_id // cols
                col = frame_id % cols
                self.frame_layout.addWidget(frame_widget, row, col)
                
            except Exception:
                # Skip errors for individual frames
                continue
    
    def _create_frame_widget(self, shape_id: int, frame_id: int, image: QtGui.QImage) -> QtWidgets.QWidget:
        """Create a widget to display a single frame."""
        widget = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(widget)
        layout.setContentsMargins(2, 2, 2, 2)
        layout.setSpacing(2)
        
        # Image label
        label = QtWidgets.QLabel()
        label.setAlignment(QtCore.Qt.AlignCenter)
        label.setStyleSheet("border: 1px solid #ccc; background: #f0f0f0;")
        
        # Convert QImage to QPixmap and set it
        pixmap = QtGui.QPixmap.fromImage(image)
        label.setPixmap(pixmap)
        
        # Frame ID label
        id_label = QtWidgets.QLabel(f"Frame {frame_id}")
        id_label.setAlignment(QtCore.Qt.AlignCenter)
        id_label.setStyleSheet("font-size: 10px; color: #666;")
        
        layout.addWidget(label)
        layout.addWidget(id_label)
        
        return widget
    
    def _export_all_shapes(self):
        """Export all shapes and frames to PNG files."""
        if not self.vga_file:
            return
        
        output_folder = self.output_edit.text().strip()
        if not os.path.isdir(output_folder):
            QtWidgets.QMessageBox.warning(self, "Invalid Folder", "Please select a valid output folder.")
            return
        
        try:
            # Disable export button and show progress
            self.export_btn.setEnabled(False)
            self.progress_bar.setVisible(True)
            self.progress_bar.setValue(0)
            
            # Get max shapes based on game selection
            max_shapes = 1024 if self.game_radio_bg.isChecked() else 1132
            num_shapes = min(self.vga_file.get_num_shapes(), max_shapes)
            
            # Determine which shapes to export based on selection
            if self.export_tiles_radio.isChecked():
                shape_range = range(0, min(150, num_shapes))  # Tiles only (0-149)
            elif self.export_shapes_radio.isChecked():
                shape_range = range(150, num_shapes)  # Shapes only (150+)
            else:
                shape_range = range(num_shapes)  # All shapes
            
            total_frames = 0
            
            # Count total frames for progress
            for shape_id in shape_range:
                total_frames += self.vga_file.get_num_frames(shape_id)
            
            self.progress_bar.setMaximum(total_frames)
            
            exported_count = 0
            
            # Export selected shapes and frames
            for shape_id in shape_range:
                num_frames = self.vga_file.get_num_frames(shape_id)
                
                for frame_id in range(num_frames):
                    try:
                        # Get frame pixels
                        pixels = self.vga_file.get_frame_pixels(shape_id, frame_id)
                        if not pixels:
                            continue
                        
                        # Convert to PIL Image
                        pil_image = self._pixels_to_pil_image(pixels)
                        if pil_image is None:
                            continue
                        
                        # Apply 2x upscaling if requested
                        if self.upscale_checkbox.isChecked():
                            new_size = (pil_image.width * 2, pil_image.height * 2)
                            pil_image = pil_image.resize(new_size, Image.NEAREST)  # Nearest neighbor for pixel art
                        
                        # Generate filename
                        filename = self._generate_filename(shape_id, frame_id)
                        filepath = os.path.join(output_folder, filename)
                        
                        # Save image
                        pil_image.save(filepath, "PNG")
                        exported_count += 1
                        
                    except Exception as e:
                        print(f"Error exporting shape {shape_id} frame {frame_id}: {e}")
                        continue
                    
                    # Update progress
                    self.progress_bar.setValue(exported_count)
                    QtWidgets.QApplication.processEvents()  # Keep UI responsive
            
            # Hide progress bar
            self.progress_bar.setVisible(False)
            
            # Show completion message
            QtWidgets.QMessageBox.information(
                self, "Export Complete", 
                f"Successfully exported {exported_count} frames to {output_folder}"
            )
            
            # Update status bar
            self.status_bar.showMessage(f"Exported {exported_count} frames to {os.path.basename(output_folder)}")
            
        except Exception as e:
            QtWidgets.QMessageBox.critical(self, "Export Error", f"Failed to export shapes: {e}")
            self.progress_bar.setVisible(False)
        finally:
            # Re-enable export button
            self._check_export_ready()
    
    def _generate_filename(self, shape_id: int, frame_id: int) -> str:
        """Generate filename for exported shape frame."""
        # Get shape name or use None if not available
        shape_name = self.shape_names.get(shape_id)
        
        if shape_name:
            # Clean shape name for filename (remove invalid characters)
            import re
            clean_name = re.sub(r'[<>:"/\\|?*]', '_', shape_name)
            clean_name = clean_name.replace(' ', '_')
            # Format: shape_shapenumber_framenumber_shapename.png
            return f"shape_{shape_id:04d}_{frame_id:02d}_{clean_name}.png"
        else:
            # Format: shape_shapenumber_framenumber.png (no redundant "_shape")
            return f"shape_{shape_id:04d}_{frame_id:02d}.png"
    
    def _pixels_to_pil_image(self, pixels):
        """Convert pixel data to PIL Image."""
        try:
            h = len(pixels)
            w = len(pixels[0]) if h > 0 else 0
            
            # Convert to RGBA format for PIL
            def clamp(v):
                return max(0, min(int(v), 255))

            rgba_pixels = []
            for row in pixels:
                for pixel in row:
                    if len(pixel) == 4:  # Already RGBA
                        rgba_pixels.append((clamp(pixel[0]), clamp(pixel[1]), clamp(pixel[2]), clamp(pixel[3])))
                    elif len(pixel) == 3:  # RGB, add alpha
                        rgba_pixels.append((clamp(pixel[0]), clamp(pixel[1]), clamp(pixel[2]), 255))
                    else:  # Single value, treat as grayscale
                        v = clamp(pixel)
                        rgba_pixels.append((v, v, v, 255))
            
            # Create PIL Image
            pil_image = Image.new('RGBA', (w, h))
            pil_image.putdata(rgba_pixels)
            return pil_image
            
        except Exception as e:
            print(f"Error converting pixels to PIL image: {e}")
            return None
    
    def _pixels_to_qimage(self, pixels):
        """Convert pixel data to QImage."""
        try:
            h = len(pixels)
            w = len(pixels[0]) if h > 0 else 0
            buf = QtGui.QImage(w, h, QtGui.QImage.Format_RGBA8888)
            for y in range(h):
                for x in range(w):
                    r, g, b, a = pixels[y][x]
                    buf.setPixelColor(x, y, QtGui.QColor(r, g, b, a))
            return buf
        except Exception:
            return None


def launch_simple_viewer():
    app = QtWidgets.QApplication([])
    viewer = SimpleSpriteViewer()
    viewer.show()
    app.exec_()


if __name__ == "__main__":
    launch_simple_viewer()
