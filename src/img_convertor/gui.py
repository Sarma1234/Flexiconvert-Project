"""Tkinter GUI for image conversion."""

import os
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import (
    ttk, filedialog, messagebox, scrolledtext
)
from typing import List, Optional, Dict, Any

from .core.models import JobConfig, ResizeMode, MetadataMode, Result
from .core.processor import process_batch, discover_inputs
from .core.utils import setup_logging, format_file_size


class ImageConverterGUI:
    """Main GUI application for image conversion."""
    
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("Image Converter")
        self.root.geometry("800x600")
        self.root.minsize(600, 400)
        
        # Configure logging
        self.logger = setup_logging()
        
        # File queue
        self.file_queue: List[Path] = []
        
        # Processing state
        self.processing = False
        self.processing_thread: Optional[threading.Thread] = None
        
        # Results storage
        self.results: List[Result] = []
        
        self.setup_ui()
        self.setup_bindings()
    
    def setup_ui(self):
        """Set up the user interface."""
        # Main frame
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Configure grid weights
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        main_frame.rowconfigure(1, weight=1)
        
        # Controls frame (left side)
        controls_frame = ttk.LabelFrame(main_frame, text="Settings", padding="10")
        controls_frame.grid(row=0, column=0, rowspan=2, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 10))
        
        # File controls
        file_frame = ttk.LabelFrame(controls_frame, text="Files", padding="5")
        file_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Button(file_frame, text="Add Files", command=self.add_files).pack(fill=tk.X, pady=2)
        ttk.Button(file_frame, text="Add Folder", command=self.add_folder).pack(fill=tk.X, pady=2)
        ttk.Button(file_frame, text="Clear List", command=self.clear_files).pack(fill=tk.X, pady=2)
        
        # Output settings
        output_frame = ttk.LabelFrame(controls_frame, text="Output", padding="5")
        output_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Output directory
        ttk.Label(output_frame, text="Output Folder:").pack(anchor=tk.W)
        self.output_var = tk.StringVar(value=str(Path.cwd() / "converted"))
        output_entry = ttk.Entry(output_frame, textvariable=self.output_var, state="readonly")
        output_entry.pack(fill=tk.X, pady=(0, 5))
        ttk.Button(output_frame, text="Select", command=self.select_output_dir).pack(fill=tk.X)
        
        # Format selection
        ttk.Label(output_frame, text="Target Format:").pack(anchor=tk.W, pady=(10, 0))
        self.format_var = tk.StringVar(value="jpg")
        format_combo = ttk.Combobox(output_frame, textvariable=self.format_var, 
                                   values=["jpg", "png", "webp", "tiff"], state="readonly")
        format_combo.pack(fill=tk.X, pady=(0, 10))
        format_combo.bind("<<ComboboxSelected>>", self.on_format_change)
        
        # Quality setting
        ttk.Label(output_frame, text="Quality:").pack(anchor=tk.W)
        self.quality_var = tk.IntVar(value=85)
        self.quality_scale = ttk.Scale(output_frame, from_=1, to=100, variable=self.quality_var, 
                                      orient=tk.HORIZONTAL)
        self.quality_scale.pack(fill=tk.X, pady=(0, 5))
        self.quality_label = ttk.Label(output_frame, text="85")
        self.quality_label.pack(anchor=tk.W)
        self.quality_scale.configure(command=self.on_quality_change)
        
        # Resize settings
        resize_frame = ttk.LabelFrame(controls_frame, text="Resize", padding="5")
        resize_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Resize mode
        ttk.Label(resize_frame, text="Mode:").pack(anchor=tk.W)
        self.resize_mode_var = tk.StringVar(value="none")
        resize_combo = ttk.Combobox(resize_frame, textvariable=self.resize_mode_var,
                                   values=["none", "fit", "exact", "percent"], state="readonly")
        resize_combo.pack(fill=tk.X, pady=(0, 10))
        resize_combo.bind("<<ComboboxSelected>>", self.on_resize_mode_change)
        
        # Dimensions frame
        self.dimensions_frame = ttk.Frame(resize_frame)
        self.dimensions_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Width
        ttk.Label(self.dimensions_frame, text="Width:").grid(row=0, column=0, sticky=tk.W)
        self.width_var = tk.StringVar()
        width_entry = ttk.Entry(self.dimensions_frame, textvariable=self.width_var, width=10)
        width_entry.grid(row=0, column=1, padx=(5, 0))
        
        # Height
        ttk.Label(self.dimensions_frame, text="Height:").grid(row=1, column=0, sticky=tk.W, pady=(5, 0))
        self.height_var = tk.StringVar()
        height_entry = ttk.Entry(self.dimensions_frame, textvariable=self.height_var, width=10)
        height_entry.grid(row=1, column=1, padx=(5, 0), pady=(5, 0))
        
        # Percent
        ttk.Label(self.dimensions_frame, text="Percent:").grid(row=2, column=0, sticky=tk.W, pady=(5, 0))
        self.percent_var = tk.StringVar()
        percent_entry = ttk.Entry(self.dimensions_frame, textvariable=self.percent_var, width=10)
        percent_entry.grid(row=2, column=1, padx=(5, 0), pady=(5, 0))
        
        # Keep aspect ratio
        self.keep_aspect_var = tk.BooleanVar(value=True)
        keep_aspect_check = ttk.Checkbutton(resize_frame, text="Keep aspect ratio", 
                                           variable=self.keep_aspect_var)
        keep_aspect_check.pack(anchor=tk.W, pady=(5, 0))
        
        # Other settings
        other_frame = ttk.LabelFrame(controls_frame, text="Other", padding="5")
        other_frame.pack(fill=tk.X, pady=(0, 10))
        
        # Metadata
        ttk.Label(other_frame, text="Metadata:").pack(anchor=tk.W)
        self.metadata_var = tk.StringVar(value="preserve")
        metadata_combo = ttk.Combobox(other_frame, textvariable=self.metadata_var,
                                     values=["preserve", "strip"], state="readonly")
        metadata_combo.pack(fill=tk.X, pady=(0, 10))
        
        # Options
        self.recursive_var = tk.BooleanVar()
        recursive_check = ttk.Checkbutton(other_frame, text="Recursive (for folders)", 
                                         variable=self.recursive_var)
        recursive_check.pack(anchor=tk.W, pady=2)
        
        self.overwrite_var = tk.BooleanVar()
        overwrite_check = ttk.Checkbutton(other_frame, text="Overwrite existing", 
                                         variable=self.overwrite_var)
        overwrite_check.pack(anchor=tk.W, pady=2)
        
        # Convert button
        self.convert_btn = ttk.Button(controls_frame, text="Convert", command=self.start_conversion)
        self.convert_btn.pack(fill=tk.X, pady=(10, 0))
        
        # File queue frame (right side)
        queue_frame = ttk.LabelFrame(main_frame, text="File Queue", padding="10")
        queue_frame.grid(row=0, column=1, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # Queue listbox
        self.queue_listbox = tk.Listbox(queue_frame, selectmode=tk.EXTENDED)
        queue_scrollbar = ttk.Scrollbar(queue_frame, orient=tk.VERTICAL, command=self.queue_listbox.yview)
        self.queue_listbox.configure(yscrollcommand=queue_scrollbar.set)
        
        self.queue_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        queue_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        
        # Progress frame (bottom)
        progress_frame = ttk.Frame(main_frame)
        progress_frame.grid(row=1, column=1, sticky=(tk.W, tk.E), pady=(10, 0))
        
        # Progress bar
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(progress_frame, variable=self.progress_var, 
                                           maximum=100, mode='determinate')
        self.progress_bar.pack(fill=tk.X, pady=(0, 5))
        
        # Status label
        self.status_var = tk.StringVar(value="Ready")
        status_label = ttk.Label(progress_frame, textvariable=self.status_var)
        status_label.pack(anchor=tk.W)
        
        # Initialize UI state
        self.update_ui_state()
    
    def setup_bindings(self):
        """Set up event bindings."""
        # Drag and drop (basic implementation)
        self.root.drop_target_register('DND_Files')
        self.root.dnd_bind('<<Drop>>', self.on_drop)
        
        # Queue listbox context menu
        self.queue_listbox.bind("<Button-3>", self.show_context_menu)
        
        # Window close
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def update_ui_state(self):
        """Update UI state based on current settings."""
        # Update quality visibility based on format
        format_ = self.format_var.get()
        if format_ in ["jpg", "webp"]:
            self.quality_scale.configure(state="normal")
            self.quality_label.configure(text=str(self.quality_var.get()))
        else:
            self.quality_scale.configure(state="disabled")
            self.quality_label.configure(text="N/A")
        
        # Update dimensions visibility based on resize mode
        mode = self.resize_mode_var.get()
        
        # Hide all dimension widgets
        for widget in self.dimensions_frame.winfo_children():
            widget.grid_remove()
        
        if mode == "fit":
            # Show width and height
            self.dimensions_frame.winfo_children()[0].grid()  # Width label
            self.dimensions_frame.winfo_children()[1].grid()  # Width entry
            self.dimensions_frame.winfo_children()[2].grid()  # Height label
            self.dimensions_frame.winfo_children()[3].grid()  # Height entry
        elif mode == "exact":
            # Show width, height, and keep aspect
            self.dimensions_frame.winfo_children()[0].grid()  # Width label
            self.dimensions_frame.winfo_children()[1].grid()  # Width entry
            self.dimensions_frame.winfo_children()[2].grid()  # Height label
            self.dimensions_frame.winfo_children()[3].grid()  # Height entry
        elif mode == "percent":
            # Show percent
            self.dimensions_frame.winfo_children()[4].grid()  # Percent label
            self.dimensions_frame.winfo_children()[5].grid()  # Percent entry
        
        # Update convert button state
        if self.processing:
            self.convert_btn.configure(text="Converting...", state="disabled")
        else:
            self.convert_btn.configure(text="Convert", state="normal")
    
    def add_files(self):
        """Add files to the queue."""
        filetypes = [
            ("Image files", "*.jpg *.jpeg *.png *.webp *.tiff *.tif *.bmp"),
            ("JPEG files", "*.jpg *.jpeg"),
            ("PNG files", "*.png"),
            ("WebP files", "*.webp"),
            ("TIFF files", "*.tiff *.tif"),
            ("BMP files", "*.bmp"),
            ("All files", "*.*")
        ]
        
        files = filedialog.askopenfilenames(
            title="Select image files",
            filetypes=filetypes
        )
        
        for file_path in files:
            path = Path(file_path)
            if path not in self.file_queue:
                self.file_queue.append(path)
        
        self.update_queue_display()
    
    def add_folder(self):
        """Add folder to the queue."""
        folder = filedialog.askdirectory(title="Select folder")
        if folder:
            path = Path(folder)
            if path not in self.file_queue:
                self.file_queue.append(path)
            self.update_queue_display()
    
    def clear_files(self):
        """Clear the file queue."""
        self.file_queue.clear()
        self.update_queue_display()
    
    def update_queue_display(self):
        """Update the queue listbox display."""
        self.queue_listbox.delete(0, tk.END)
        
        for path in self.file_queue:
            if path.is_file():
                display_text = f"📄 {path.name}"
            else:
                display_text = f"📁 {path.name}/"
            
            self.queue_listbox.insert(tk.END, display_text)
    
    def select_output_dir(self):
        """Select output directory."""
        directory = filedialog.askdirectory(title="Select output directory")
        if directory:
            self.output_var.set(directory)
    
    def on_format_change(self, event=None):
        """Handle format change."""
        self.update_ui_state()
    
    def on_quality_change(self, value):
        """Handle quality change."""
        self.quality_label.configure(text=str(int(float(value))))
    
    def on_resize_mode_change(self, event=None):
        """Handle resize mode change."""
        self.update_ui_state()
    
    def on_drop(self, event):
        """Handle file drop."""
        files = event.data.split()
        for file_path in files:
            path = Path(file_path.strip('{}'))
            if path not in self.file_queue:
                self.file_queue.append(path)
        
        self.update_queue_display()
    
    def show_context_menu(self, event):
        """Show context menu for queue items."""
        menu = tk.Menu(self.root, tearoff=0)
        menu.add_command(label="Remove Selected", command=self.remove_selected)
        menu.add_command(label="Clear All", command=self.clear_files)
        menu.tk_popup(event.x_root, event.y_root)
    
    def remove_selected(self):
        """Remove selected items from queue."""
        selection = self.queue_listbox.curselection()
        for index in reversed(selection):
            del self.file_queue[index]
        self.update_queue_display()
    
    def validate_settings(self) -> bool:
        """Validate current settings."""
        if not self.file_queue:
            messagebox.showwarning("Warning", "Please add files or folders to convert.")
            return False
        
        # Validate resize settings
        mode = self.resize_mode_var.get()
        if mode == "exact":
            try:
                width = int(self.width_var.get())
                height = int(self.height_var.get())
                if width <= 0 or height <= 0:
                    raise ValueError()
            except ValueError:
                messagebox.showerror("Error", "Please enter valid width and height for exact resize mode.")
                return False
        elif mode == "fit":
            try:
                width = self.width_var.get()
                height = self.height_var.get()
                if width:
                    width = int(width)
                    if width <= 0:
                        raise ValueError()
                if height:
                    height = int(height)
                    if height <= 0:
                        raise ValueError()
                if not width and not height:
                    messagebox.showerror("Error", "Please enter at least width or height for fit resize mode.")
                    return False
            except ValueError:
                messagebox.showerror("Error", "Please enter valid dimensions for fit resize mode.")
                return False
        elif mode == "percent":
            try:
                percent = int(self.percent_var.get())
                if percent <= 0 or percent > 500:
                    raise ValueError()
            except ValueError:
                messagebox.showerror("Error", "Please enter a valid percentage (1-500) for percent resize mode.")
                return False
        
        # Validate output directory
        output_dir = Path(self.output_var.get())
        if not output_dir.parent.exists():
            messagebox.showerror("Error", "Output directory parent does not exist.")
            return False
        
        return True
    
    def create_job_config(self) -> JobConfig:
        """Create JobConfig from current UI settings."""
        # Map resize mode
        resize_mode_map = {
            "none": ResizeMode.NONE,
            "fit": ResizeMode.FIT,
            "exact": ResizeMode.EXACT,
            "percent": ResizeMode.PERCENT,
        }
        
        # Map metadata mode
        metadata_mode_map = {
            "preserve": MetadataMode.PRESERVE,
            "strip": MetadataMode.STRIP,
        }
        
        # Get resize parameters
        width = None
        height = None
        percent = None
        
        mode = self.resize_mode_var.get()
        if mode == "fit" or mode == "exact":
            if self.width_var.get():
                width = int(self.width_var.get())
            if self.height_var.get():
                height = int(self.height_var.get())
        elif mode == "percent":
            if self.percent_var.get():
                percent = int(self.percent_var.get())
        
        return JobConfig(
            input_paths=self.file_queue,
            output_dir=Path(self.output_var.get()),
            target_format=self.format_var.get(),
            quality=self.quality_var.get(),
            resize_mode=resize_mode_map[mode],
            width=width,
            height=height,
            percent=percent,
            keep_aspect=self.keep_aspect_var.get(),
            metadata_mode=metadata_mode_map[self.metadata_var.get()],
            recursive=self.recursive_var.get(),
            overwrite=self.overwrite_var.get(),
            dry_run=False,
            quiet=True,  # GUI handles output
        )
    
    def start_conversion(self):
        """Start the conversion process in a separate thread."""
        if not self.validate_settings():
            return
        
        if self.processing:
            return
        
        self.processing = True
        self.results.clear()
        self.update_ui_state()
        
        # Create job config
        config = self.create_job_config()
        
        # Start processing thread
        self.processing_thread = threading.Thread(
            target=self.process_files,
            args=(config,),
            daemon=True
        )
        self.processing_thread.start()
    
    def process_files(self, config: JobConfig):
        """Process files in background thread."""
        try:
            # Discover input files
            input_files = discover_inputs(config.input_paths, config.recursive)
            
            if not input_files:
                self.root.after(0, lambda: messagebox.showwarning("Warning", "No supported image files found."))
                return
            
            # Update status
            self.root.after(0, lambda: self.status_var.set(f"Found {len(input_files)} files to process"))
            
            # Process files
            results = []
            for i, input_file in enumerate(input_files):
                if not self.processing:  # Check if cancelled
                    break
                
                # Update progress
                progress = (i / len(input_files)) * 100
                self.root.after(0, lambda p=progress: self.progress_var.set(p))
                self.root.after(0, lambda f=input_file.name: self.status_var.set(f"Processing: {f}"))
                
                # Process file
                from .core.processor import process_file
                result = process_file(input_file, config)
                results.append(result)
            
            # Update final progress
            self.root.after(0, lambda: self.progress_var.set(100))
            
            # Show results
            self.results = results
            self.show_results()
            
        except Exception as e:
            self.logger.error(f"Error during processing: {e}")
            self.root.after(0, lambda: messagebox.showerror("Error", f"Processing failed: {e}"))
        
        finally:
            # Reset processing state
            self.root.after(0, self.finish_processing)
    
    def finish_processing(self):
        """Finish processing and reset UI state."""
        self.processing = False
        self.update_ui_state()
        self.status_var.set("Ready")
    
    def show_results(self):
        """Show processing results."""
        if not self.results:
            return
        
        successful = sum(1 for r in self.results if r.success)
        failed = len(self.results) - successful
        
        # Calculate totals
        total_original = sum(r.original_size or 0 for r in self.results if r.success)
        total_new = sum(r.new_size or 0 for r in self.results if r.success)
        total_time = sum(r.processing_time or 0 for r in self.results if r.success)
        
        # Create result window
        result_window = tk.Toplevel(self.root)
        result_window.title("Conversion Results")
        result_window.geometry("600x400")
        result_window.transient(self.root)
        result_window.grab_set()
        
        # Summary frame
        summary_frame = ttk.Frame(result_window, padding="10")
        summary_frame.pack(fill=tk.X)
        
        summary_text = f"""
Conversion Complete!

Files processed: {len(self.results)}
Successful: {successful}
Failed: {failed}
Total time: {total_time:.2f} seconds
Size change: {format_file_size(total_original)} → {format_file_size(total_new)}
        """.strip()
        
        summary_label = ttk.Label(summary_frame, text=summary_text, justify=tk.LEFT)
        summary_label.pack(anchor=tk.W)
        
        # Buttons
        button_frame = ttk.Frame(result_window, padding="10")
        button_frame.pack(fill=tk.X)
        
        ttk.Button(button_frame, text="Open Output Folder", 
                  command=lambda: self.open_output_folder()).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="Close", 
                  command=result_window.destroy).pack(side=tk.LEFT)
        
        # Details frame
        details_frame = ttk.LabelFrame(result_window, text="Details", padding="10")
        details_frame.pack(fill=tk.BOTH, expand=True, padx="10", pady=(0, 10))
        
        # Create treeview for results
        columns = ("File", "Status", "Size", "Time")
        tree = ttk.Treeview(details_frame, columns=columns, show="headings", height=10)
        
        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=100)
        
        # Add results to treeview
        for result in self.results:
            status = "✓ Success" if result.success else "✗ Failed"
            size = f"{format_file_size(result.original_size or 0)} → {format_file_size(result.new_size or 0)}" if result.success else "N/A"
            time = f"{result.processing_time:.2f}s" if result.processing_time else "N/A"
            
            tree.insert("", tk.END, values=(result.input_path.name, status, size, time))
        
        # Scrollbar
        scrollbar = ttk.Scrollbar(details_frame, orient=tk.VERTICAL, command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        
        tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
    
    def open_output_folder(self):
        """Open the output folder in file explorer."""
        output_dir = Path(self.output_var.get())
        if output_dir.exists():
            if sys.platform == "win32":
                os.startfile(output_dir)
            elif sys.platform == "darwin":
                os.system(f"open '{output_dir}'")
            else:
                os.system(f"xdg-open '{output_dir}'")
        else:
            messagebox.showwarning("Warning", "Output directory does not exist.")
    
    def on_closing(self):
        """Handle window closing."""
        if self.processing:
            if messagebox.askokcancel("Quit", "Conversion is in progress. Cancel and quit?"):
                self.processing = False
                self.root.destroy()
        else:
            self.root.destroy()


def main():
    """Main GUI entry point."""
    root = tk.Tk()
    app = ImageConverterGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
