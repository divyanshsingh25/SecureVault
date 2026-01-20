import os
import re
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path
import hashlib
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.backends import default_backend
import base64
import threading

class EncryptionApp:
    def __init__(self, root):
        self.root = root
        self.root.title("SecureVault - File & Folder Encryption")
        self.root.geometry("900x850")
        self.root.configure(bg="#0f0f1e")
        self.root.resizable(True, True)
        
        # Variables
        self.selected_path = tk.StringVar()
        self.password = tk.StringVar()
        self.confirm_password = tk.StringVar()
        self.operation_mode = tk.StringVar(value="encrypt")
        self.is_processing = False
        self.password_strength = tk.StringVar(value="")
        self.password_visible = False
        self.confirm_visible = False
        
        # Trace password changes
        self.password.trace('w', self.check_password_strength)
        
        self.setup_ui()
        
    def check_password_strength(self, *args):
        pwd = self.password.get()
        
        if not pwd:
            self.password_strength.set("")
            self.strength_bar.config(bg="#2a2a3e")
            self.strength_label.config(text="", fg="#6c7086")
            return
        
        strength = 0
        feedback = []
        
        # Length check
        if len(pwd) >= 8:
            strength += 1
        if len(pwd) >= 12:
            strength += 1
        if len(pwd) >= 16:
            strength += 1
            
        # Character variety
        if re.search(r'[a-z]', pwd):
            strength += 1
        if re.search(r'[A-Z]', pwd):
            strength += 1
        if re.search(r'\d', pwd):
            strength += 1
        if re.search(r'[!@#$%^&*(),.?":{}|<>]', pwd):
            strength += 1
        
        # Determine strength level
        if strength <= 2:
            level = "Weak"
            color = "#f38ba8"
            bar_color = "#f38ba8"
            bar_width = 0.25
        elif strength <= 4:
            level = "Fair"
            color = "#fab387"
            bar_color = "#fab387"
            bar_width = 0.5
        elif strength <= 6:
            level = "Good"
            color = "#f9e2af"
            bar_color = "#f9e2af"
            bar_width = 0.75
        else:
            level = "Strong"
            color = "#a6e3a1"
            bar_color = "#a6e3a1"
            bar_width = 1.0
        
        self.password_strength.set(level)
        self.strength_label.config(text=f"Strength: {level}", fg=color)
        
        # Animate strength bar
        bar_pixel_width = int(360 * bar_width)
        self.strength_bar.config(width=bar_pixel_width, bg=bar_color)
        
    def setup_ui(self):
        # Header Section
        header_frame = tk.Frame(self.root, bg="#1a1a2e", height=120)
        header_frame.pack(fill="x", pady=0)
        header_frame.pack_propagate(False)
        
        title_label = tk.Label(
            header_frame,
            text="🔐 SecureVault",
            font=("Segoe UI", 32, "bold"),
            bg="#1a1a2e",
            fg="#89dceb"
        )
        title_label.pack(pady=(25, 5))
        
        subtitle_label = tk.Label(
            header_frame,
            text="Military-Grade File & Folder Encryption",
            font=("Segoe UI", 11),
            bg="#1a1a2e",
            fg="#b4befe"
        )
        subtitle_label.pack()
        
        # Main Content Container
        content_frame = tk.Frame(self.root, bg="#0f0f1e")
        content_frame.pack(fill="both", expand=True, padx=50, pady=30)
        
        # Mode Selection Card
        mode_card = tk.Frame(content_frame, bg="#1e1e2e", relief="flat")
        mode_card.pack(fill="x", pady=(0, 20))
        
        mode_title = tk.Label(
            mode_card,
            text="OPERATION MODE",
            font=("Segoe UI", 10, "bold"),
            bg="#1e1e2e",
            fg="#6c7086"
        )
        mode_title.pack(anchor="w", padx=25, pady=(20, 10))
        
        mode_btn_frame = tk.Frame(mode_card, bg="#1e1e2e")
        mode_btn_frame.pack(anchor="w", padx=25, pady=(0, 20))
        
        self.encrypt_btn = tk.Button(
            mode_btn_frame,
            text="🔒  Encrypt",
            command=lambda: self.set_mode("encrypt"),
            font=("Segoe UI", 11, "bold"),
            bg="#a6e3a1",
            fg="#1e1e2e",
            relief="flat",
            cursor="hand2",
            width=15,
            height=2
        )
        self.encrypt_btn.pack(side="left", padx=(0, 15))
        
        self.decrypt_btn = tk.Button(
            mode_btn_frame,
            text="🔓  Decrypt",
            command=lambda: self.set_mode("decrypt"),
            font=("Segoe UI", 11, "bold"),
            bg="#313244",
            fg="#cdd6f4",
            relief="flat",
            cursor="hand2",
            width=15,
            height=2
        )
        self.decrypt_btn.pack(side="left")
        
        # File/Folder Selection Card
        file_card = tk.Frame(content_frame, bg="#1e1e2e", relief="flat")
        file_card.pack(fill="x", pady=(0, 20))
        
        file_title = tk.Label(
            file_card,
            text="SELECT TARGET",
            font=("Segoe UI", 10, "bold"),
            bg="#1e1e2e",
            fg="#6c7086"
        )
        file_title.pack(anchor="w", padx=25, pady=(20, 10))
        
        path_frame = tk.Frame(file_card, bg="#1e1e2e")
        path_frame.pack(fill="x", padx=25, pady=(0, 20))
        
        self.path_entry = tk.Entry(
            path_frame,
            textvariable=self.selected_path,
            font=("Segoe UI", 11),
            bg="#313244",
            fg="#cdd6f4",
            relief="flat",
            insertbackground="#cdd6f4",
            bd=0
        )
        self.path_entry.pack(side="left", fill="x", expand=True, ipady=12, padx=(0, 15))
        
        browse_file_btn = tk.Button(
            path_frame,
            text="📄 File",
            command=self.browse_file,
            font=("Segoe UI", 10, "bold"),
            bg="#89b4fa",
            fg="#1e1e2e",
            relief="flat",
            cursor="hand2",
            padx=20,
            pady=10
        )
        browse_file_btn.pack(side="left", padx=(0, 10))
        
        browse_folder_btn = tk.Button(
            path_frame,
            text="📁 Folder",
            command=self.browse_folder,
            font=("Segoe UI", 10, "bold"),
            bg="#89b4fa",
            fg="#1e1e2e",
            relief="flat",
            cursor="hand2",
            padx=20,
            pady=10
        )
        browse_folder_btn.pack(side="left")
        
        # Password Card
        password_card = tk.Frame(content_frame, bg="#1e1e2e", relief="flat")
        password_card.pack(fill="x", pady=(0, 20))
        
        password_title = tk.Label(
            password_card,
            text="SECURITY",
            font=("Segoe UI", 10, "bold"),
            bg="#1e1e2e",
            fg="#6c7086"
        )
        password_title.pack(anchor="w", padx=25, pady=(20, 10))
        
        # Password Entry
        pwd_label = tk.Label(
            password_card,
            text="Password:",
            font=("Segoe UI", 10),
            bg="#1e1e2e",
            fg="#cdd6f4"
        )
        pwd_label.pack(anchor="w", padx=25, pady=(5, 5))
        
        pwd_frame = tk.Frame(password_card, bg="#1e1e2e")
        pwd_frame.pack(fill="x", padx=25, pady=(0, 10))
        
        self.password_entry = tk.Entry(
            pwd_frame,
            textvariable=self.password,
            show="●",
            font=("Segoe UI", 11),
            bg="#313244",
            fg="#cdd6f4",
            relief="flat",
            insertbackground="#cdd6f4",
            bd=0
        )
        self.password_entry.pack(side="left", fill="x", expand=True, ipady=12)
        
        self.show_pwd_btn = tk.Button(
            pwd_frame,
            text="👁",
            command=self.toggle_password,
            font=("Segoe UI", 12),
            bg="#45475a",
            fg="#cdd6f4",
            relief="flat",
            cursor="hand2",
            width=3,
            bd=0
        )
        self.show_pwd_btn.pack(side="left", padx=(5, 0), ipady=10)
        
        # Password Strength Indicator
        strength_container = tk.Frame(password_card, bg="#1e1e2e")
        strength_container.pack(fill="x", padx=25, pady=(0, 15))
        
        strength_bg = tk.Frame(strength_container, bg="#2a2a3e", height=8, width=360)
        strength_bg.pack(side="left")
        strength_bg.pack_propagate(False)
        
        self.strength_bar = tk.Frame(strength_bg, bg="#2a2a3e", height=8, width=0)
        self.strength_bar.place(x=0, y=0)
        
        self.strength_label = tk.Label(
            strength_container,
            text="",
            font=("Segoe UI", 9, "bold"),
            bg="#1e1e2e",
            fg="#6c7086"
        )
        self.strength_label.pack(side="left", padx=(15, 0))
        
        # Confirm Password
        confirm_label = tk.Label(
            password_card,
            text="Confirm Password:",
            font=("Segoe UI", 10),
            bg="#1e1e2e",
            fg="#cdd6f4"
        )
        confirm_label.pack(anchor="w", padx=25, pady=(5, 5))
        
        confirm_frame = tk.Frame(password_card, bg="#1e1e2e")
        confirm_frame.pack(fill="x", padx=25, pady=(0, 30))
        
        self.confirm_entry = tk.Entry(
            confirm_frame,
            textvariable=self.confirm_password,
            show="●",
            font=("Segoe UI", 11),
            bg="#313244",
            fg="#cdd6f4",
            relief="flat",
            insertbackground="#cdd6f4",
            bd=0
        )
        self.confirm_entry.pack(side="left", fill="x", expand=True, ipady=12)
        
        self.show_confirm_btn = tk.Button(
            confirm_frame,
            text="👁",
            command=self.toggle_confirm,
            font=("Segoe UI", 12),
            bg="#45475a",
            fg="#cdd6f4",
            relief="flat",
            cursor="hand2",
            width=3,
            bd=0
        )
        self.show_confirm_btn.pack(side="left", padx=(5, 0), ipady=10)
        
        # Action Button - CENTERED AND PROMINENT
        self.action_btn = tk.Button(
            password_card,
            text="🔐 ENCRYPT NOW",
            command=self.perform_operation,
            font=("Segoe UI", 16, "bold"),
            bg="#a6e3a1",
            fg="#1e1e2e",
            relief="flat",
            cursor="hand2",
            activebackground="#94e2d5",
            bd=0,
            width=25,
            height=2
        )
        self.action_btn.pack(pady=(0, 25))
        
        # Progress Bar (hidden initially) - AFTER ACTION BUTTON
        self.progress_frame = tk.Frame(content_frame, bg="#0f0f1e")
        
        self.progress_label = tk.Label(
            self.progress_frame,
            text="Processing...",
            font=("Segoe UI", 10),
            bg="#0f0f1e",
            fg="#f9e2af"
        )
        self.progress_label.pack(pady=(0, 10))
        
        style = ttk.Style()
        style.theme_use('clam')
        style.configure("Custom.Horizontal.TProgressbar",
                       troughcolor='#313244',
                       background='#89b4fa',
                       bordercolor='#313244',
                       lightcolor='#89b4fa',
                       darkcolor='#89b4fa')
        
        self.progress = ttk.Progressbar(
            self.progress_frame,
            mode='indeterminate',
            length=400,
            style="Custom.Horizontal.TProgressbar"
        )
        self.progress.pack(pady=(0, 20))
        
    def set_mode(self, mode):
        self.operation_mode.set(mode)
        
        if mode == "encrypt":
            self.encrypt_btn.config(bg="#a6e3a1", fg="#1e1e2e")
            self.decrypt_btn.config(bg="#313244", fg="#cdd6f4")
            self.action_btn.config(text="🔐 ENCRYPT NOW", bg="#a6e3a1", fg="#1e1e2e")
        else:
            self.encrypt_btn.config(bg="#313244", fg="#cdd6f4")
            self.decrypt_btn.config(bg="#89b4fa", fg="#1e1e2e")
            self.action_btn.config(text="🔓 DECRYPT NOW", bg="#89b4fa", fg="#1e1e2e")
    
    def toggle_password(self):
        if self.password_visible:
            self.password_entry.config(show="●")
            self.show_pwd_btn.config(text="👁")
            self.password_visible = False
        else:
            self.password_entry.config(show="")
            self.show_pwd_btn.config(text="🔒")
            self.password_visible = True
    
    def toggle_confirm(self):
        if self.confirm_visible:
            self.confirm_entry.config(show="●")
            self.show_confirm_btn.config(text="👁")
            self.confirm_visible = False
        else:
            self.confirm_entry.config(show="")
            self.show_confirm_btn.config(text="🔒")
            self.confirm_visible = True
    
    def browse_file(self):
        path = filedialog.askopenfilename(title="Select File to Encrypt/Decrypt")
        if path:
            self.selected_path.set(path)
    
    def browse_folder(self):
        path = filedialog.askdirectory(title="Select Folder to Encrypt/Decrypt")
        if path:
            self.selected_path.set(path)
    
    def derive_key(self, password, salt):
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
            backend=default_backend()
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return key
    
    def encrypt_file(self, file_path, password):
        try:
            salt = os.urandom(16)
            key = self.derive_key(password, salt)
            fernet = Fernet(key)
            
            with open(file_path, 'rb') as f:
                data = f.read()
            
            encrypted_data = fernet.encrypt(data)
            
            with open(file_path + '.encrypted', 'wb') as f:
                f.write(salt + encrypted_data)
            
            os.remove(file_path)
            return True
        except Exception as e:
            print(f"Error encrypting {file_path}: {e}")
            return False
    
    def decrypt_file(self, file_path, password):
        try:
            with open(file_path, 'rb') as f:
                data = f.read()
            
            salt = data[:16]
            encrypted_data = data[16:]
            
            key = self.derive_key(password, salt)
            fernet = Fernet(key)
            
            decrypted_data = fernet.decrypt(encrypted_data)
            
            original_path = file_path.replace('.encrypted', '')
            with open(original_path, 'wb') as f:
                f.write(decrypted_data)
            
            os.remove(file_path)
            return True
        except Exception as e:
            print(f"Error decrypting {file_path}: {e}")
            return False
    
    def process_directory(self, directory, password, operation):
        count = 0
        errors = 0
        
        for root, dirs, files in os.walk(directory):
            for file in files:
                file_path = os.path.join(root, file)
                
                if operation == "encrypt":
                    if not file.endswith('.encrypted'):
                        if self.encrypt_file(file_path, password):
                            count += 1
                        else:
                            errors += 1
                else:
                    if file.endswith('.encrypted'):
                        if self.decrypt_file(file_path, password):
                            count += 1
                        else:
                            errors += 1
        
        return count, errors
    
    def perform_operation(self):
        if self.is_processing:
            return
        
        path = self.selected_path.get()
        pwd = self.password.get()
        confirm = self.confirm_password.get()
        mode = self.operation_mode.get()
        
        # Validation
        if not path:
            messagebox.showerror("Error", "Please select a file or folder!")
            return
        
        if not os.path.exists(path):
            messagebox.showerror("Error", "Selected path does not exist!")
            return
        
        if not pwd:
            messagebox.showerror("Error", "Please enter a password!")
            return
        
        if pwd != confirm:
            messagebox.showerror("Error", "Passwords do not match!")
            return
        
        if len(pwd) < 6:
            messagebox.showerror("Error", "Password must be at least 6 characters!")
            return
        
        # Start processing
        self.is_processing = True
        self.action_btn.config(state="disabled")
        self.progress_frame.pack(fill="x", pady=(20, 0))
        self.progress.start(10)
        
        # Run in thread
        thread = threading.Thread(target=self.process_operation, args=(path, pwd, mode))
        thread.start()
    
    def process_operation(self, path, password, mode):
        try:
            if os.path.isfile(path):
                if mode == "encrypt":
                    success = self.encrypt_file(path, password)
                    msg = "✅ File encrypted successfully!" if success else "❌ Failed to encrypt file!"
                else:
                    success = self.decrypt_file(path, password)
                    msg = "✅ File decrypted successfully!" if success else "❌ Failed to decrypt file!\n\nPossible wrong password or corrupted file."
                
                self.root.after(0, lambda: self.show_result(success, msg))
            
            else:
                count, errors = self.process_directory(path, password, mode)
                action = "encrypted" if mode == "encrypt" else "decrypted"
                msg = f"✅ Operation Complete!\n\n📊 {count} files {action} successfully."
                if errors > 0:
                    msg += f"\n⚠️ {errors} files failed."
                
                self.root.after(0, lambda: self.show_result(True, msg))
        
        except Exception as e:
            self.root.after(0, lambda: self.show_result(False, f"❌ Error: {str(e)}"))
    
    def show_result(self, success, message):
        self.progress.stop()
        self.progress_frame.pack_forget()
        self.is_processing = False
        self.action_btn.config(state="normal")
        
        if success:
            messagebox.showinfo("Success", message)
            self.password.set("")
            self.confirm_password.set("")
        else:
            messagebox.showerror("Error", message)

if __name__ == "__main__":
    root = tk.Tk()
    app = EncryptionApp(root)
    root.mainloop()