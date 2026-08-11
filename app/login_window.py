"""Login screen: authenticates against the users table and hands off
control to the main dashboard on success."""

import tkinter as tk
from tkinter import ttk, messagebox

from app import database
from app.theme import apply_theme


class LoginWindow:
    def __init__(self, root):
        self.root = root
        self.root.title("Student Management System - Login")
        self.root.geometry("1000x620")
        self.root.minsize(760, 520)

        self.colors = apply_theme(root, dark_mode=False)

        self.username = tk.StringVar()
        self.password = tk.StringVar()
        self.show_password = tk.BooleanVar(value=False)

        outer = ttk.Frame(root, style="Page.TFrame")
        outer.pack(fill="both", expand=True)
        outer.rowconfigure(0, weight=1)
        outer.columnconfigure(0, weight=1)

        card = ttk.Frame(outer, style="Card.TFrame", padding=36)
        card.place(relx=0.5, rely=0.5, anchor="center", width=420)

        ttk.Label(card, text="Student Management System", style="SectionTitle.TLabel",
                  font=("Segoe UI", 16, "bold")).pack(pady=(0, 4))
        ttk.Label(card, text="Sign in to continue", style="Field.TLabel").pack(pady=(0, 20))

        ttk.Label(card, text="Username", style="Field.TLabel").pack(anchor="w")
        ttk.Entry(card, textvariable=self.username, width=34).pack(fill="x", pady=(2, 14))

        ttk.Label(card, text="Password", style="Field.TLabel").pack(anchor="w")
        self.password_entry = ttk.Entry(card, textvariable=self.password, width=34, show="*")
        self.password_entry.pack(fill="x", pady=(2, 6))

        ttk.Checkbutton(card, text="Show password", variable=self.show_password,
                         command=self.toggle_password).pack(anchor="w", pady=(0, 18))

        ttk.Button(card, text="Login", style="Primary.TButton",
                   command=self.login).pack(fill="x", pady=(0, 10))

        ttk.Label(card, text="Default admin login: admin / admin123",
                  style="Field.TLabel").pack(pady=(6, 0))

        self.password_entry.bind("<Return>", lambda _e: self.login())
        self.root.bind("<Return>", lambda _e: self.login())

    def toggle_password(self):
        self.password_entry.config(show="" if self.show_password.get() else "*")

    def login(self):
        user = self.username.get().strip()
        pwd = self.password.get()

        if not user or not pwd:
            messagebox.showerror("Error", "Enter username and password.")
            return

        role = database.verify_login(user, pwd)

        if role:
            self.root.destroy()
            main_root = tk.Tk()
            # Imported here to avoid a circular import (dashboard imports theme only).
            from app.dashboard import Dashboard
            Dashboard(main_root, user_role=role, username=user)
            main_root.mainloop()
        else:
            messagebox.showerror("Access Denied", "Invalid username or password.")
