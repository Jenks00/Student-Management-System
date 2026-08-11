"""Main application window: student record table + manage/search panels.

Behaviour matches the original single-file version (login roles, CRUD,
search, CSV/PDF export, dark mode) but the UI is rebuilt with ttk widgets,
a grid layout that resizes properly, a sortable/striped data table, and
user-facing validation instead of silent failures.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from app import database, export, validators
from app.theme import apply_theme

COLUMNS = ("roll", "name", "email", "gender", "contact", "dob", "address", "username")
COLUMN_LABELS = {
    "roll": "Roll No", "name": "Name", "email": "Email", "gender": "Gender",
    "contact": "Contact", "dob": "D.O.B", "address": "Address", "username": "Username",
}
COLUMN_WIDTHS = {
    "roll": 90, "name": 150, "email": 190, "gender": 90,
    "contact": 120, "dob": 100, "address": 220, "username": 130,
}


class Dashboard:
    def __init__(self, root, user_role, username):
        self.root = root
        self.role = user_role.lower()
        self.username = username
        self.dark_mode = False
        self.sort_state = {}  # column -> ascending bool

        self.root.title(f"{self.role.capitalize()} Dashboard - Student Management System")
        self.root.geometry("1440x760")
        self.root.minsize(1080, 620)

        self.colors = apply_theme(self.root, dark_mode=False)

        self.root.columnconfigure(0, weight=3)
        self.root.columnconfigure(1, weight=2)
        self.root.rowconfigure(2, weight=1)

        self._build_header()
        self._build_search_and_table()
        self._build_manage_panel()
        self._apply_role_restrictions()

        self.fetch_data()

    # ------------------------ Layout ------------------------
    def _build_header(self):
        header = ttk.Frame(self.root, style="HeaderBar.TFrame", padding=(20, 14))
        header.grid(row=0, column=0, columnspan=2, sticky="ew")
        header.columnconfigure(0, weight=1)

        ttk.Label(header, text="Student Management System", style="Header.TLabel").grid(
            row=0, column=0, sticky="w")

        self.theme_btn = ttk.Button(header, text="Dark Mode", style="Secondary.TButton",
                                     command=self.toggle_theme)
        self.theme_btn.grid(row=0, column=1, sticky="e")

        sub = ttk.Frame(self.root, style="Page.TFrame", padding=(20, 10, 20, 4))
        sub.grid(row=1, column=0, columnspan=2, sticky="ew")
        ttk.Label(sub, text=f"Signed in as {self.username}  ({self.role.capitalize()})",
                  style="Sub.TLabel").pack(anchor="w")

    def _build_search_and_table(self):
        left = ttk.Frame(self.root, style="Page.TFrame", padding=(20, 10, 10, 20))
        left.grid(row=2, column=0, sticky="nsew")
        left.rowconfigure(1, weight=1)
        left.columnconfigure(0, weight=1)

        # --- search bar ---
        search_card = ttk.Frame(left, style="Card.TFrame", padding=12)
        search_card.grid(row=0, column=0, sticky="ew", pady=(0, 12))
        search_card.columnconfigure(1, weight=1)

        self.search_by = tk.StringVar(value="roll_no")
        self.search_txt = tk.StringVar()

        ttk.Label(search_card, text="Search by", style="Field.TLabel").grid(row=0, column=0, padx=(0, 8))
        ttk.Combobox(search_card, textvariable=self.search_by,
                     values=database.SEARCHABLE_FIELDS, state="readonly", width=12).grid(
            row=0, column=1, sticky="w")
        entry = ttk.Entry(search_card, textvariable=self.search_txt)
        entry.grid(row=0, column=2, sticky="ew", padx=8)
        search_card.columnconfigure(2, weight=1)
        entry.bind("<Return>", lambda _e: self.search_student())

        ttk.Button(search_card, text="Search", style="Accent.TButton",
                   command=self.search_student).grid(row=0, column=3, padx=(0, 6))
        ttk.Button(search_card, text="Reset", style="Secondary.TButton",
                   command=self.fetch_data).grid(row=0, column=4)

        # --- table ---
        table_card = ttk.Frame(left, style="Card.TFrame", padding=8)
        table_card.grid(row=1, column=0, sticky="nsew")
        table_card.rowconfigure(0, weight=1)
        table_card.columnconfigure(0, weight=1)

        self.student_table = ttk.Treeview(table_card, columns=COLUMNS, show="headings")
        for col in COLUMNS:
            self.student_table.heading(col, text=COLUMN_LABELS[col],
                                        command=lambda c=col: self.sort_by(c))
            self.student_table.column(col, width=COLUMN_WIDTHS[col], anchor="w")
        self.student_table.grid(row=0, column=0, sticky="nsew")

        vsb = ttk.Scrollbar(table_card, orient="vertical", command=self.student_table.yview)
        vsb.grid(row=0, column=1, sticky="ns")
        self.student_table.configure(yscrollcommand=vsb.set)

        self.student_table.tag_configure("oddrow", background=self.colors["row_alt"])
        self.student_table.tag_configure("evenrow", background=self.colors["row"])
        self.student_table.bind("<<TreeviewSelect>>", self.get_cursor)

    def _build_manage_panel(self):
        right = ttk.Frame(self.root, style="Page.TFrame", padding=(10, 10, 20, 20))
        right.grid(row=2, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)

        panel = ttk.Frame(right, style="Card.TFrame", padding=20)
        panel.grid(row=0, column=0, sticky="new")
        panel.columnconfigure(1, weight=1)

        ttk.Label(panel, text="Manage Students", style="SectionTitle.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 14))

        self.roll_no_var = tk.StringVar()
        self.name_var = tk.StringVar()
        self.email_var = tk.StringVar()
        self.gender_var = tk.StringVar(value="Male")
        self.contact_var = tk.StringVar()
        self.dob_var = tk.StringVar()
        self.username_var = tk.StringVar()

        self._row = 1

        def add_row(label, widget):
            ttk.Label(panel, text=label, style="Field.TLabel").grid(
                row=self._row, column=0, sticky="w", padx=(0, 10), pady=6)
            widget.grid(row=self._row, column=1, sticky="ew", pady=6)
            self._row += 1

        add_row("Roll No", ttk.Entry(panel, textvariable=self.roll_no_var))
        add_row("Name", ttk.Entry(panel, textvariable=self.name_var))
        add_row("Email", ttk.Entry(panel, textvariable=self.email_var))

        gender_combo = ttk.Combobox(panel, textvariable=self.gender_var,
                                     values=("Male", "Female", "Other"), state="readonly")
        gender_combo.current(0)
        add_row("Gender", gender_combo)

        add_row("Contact", ttk.Entry(panel, textvariable=self.contact_var))
        add_row("D.O.B (YYYY-MM-DD)", ttk.Entry(panel, textvariable=self.dob_var))

        self.uname_entry = ttk.Entry(panel, textvariable=self.username_var)
        add_row("Username (link)", self.uname_entry)

        ttk.Label(panel, text="Address", style="Field.TLabel").grid(
            row=self._row, column=0, sticky="nw", padx=(0, 10), pady=6)
        self.address_txt = tk.Text(panel, height=4, wrap="word", relief="flat",
                                    bg=self.colors["surface"], fg=self.colors["text"],
                                    insertbackground=self.colors["text"], font=("Segoe UI", 10))
        self.address_txt.grid(row=self._row, column=1, sticky="ew", pady=6)
        self._row += 1

        if self.role == "student":
            self.username_var.set(self.username)
            self.uname_entry.config(state="disabled")

        btn_frame = ttk.Frame(panel, style="Card.TFrame")
        btn_frame.grid(row=self._row, column=0, columnspan=2, pady=(16, 0), sticky="w")
        self._row += 1

        col = 0
        if self.role in ("admin", "staff"):
            self.btn_add = ttk.Button(btn_frame, text="Add", style="Success.TButton",
                                       command=self.add_student)
            self.btn_add.grid(row=0, column=col, padx=4, pady=4); col += 1

            self.btn_update = ttk.Button(btn_frame, text="Update", style="Primary.TButton",
                                          command=self.update_student)
            self.btn_update.grid(row=0, column=col, padx=4, pady=4); col += 1

            self.btn_delete = ttk.Button(btn_frame, text="Delete", style="Danger.TButton",
                                          command=self.delete_student)
            self.btn_delete.grid(row=0, column=col, padx=4, pady=4); col += 1

            self.btn_clear = ttk.Button(btn_frame, text="Clear", style="Secondary.TButton",
                                         command=self.clear_fields)
            self.btn_clear.grid(row=0, column=col, padx=4, pady=4); col += 1

        self.btn_csv = ttk.Button(btn_frame, text="Export CSV", style="Warning.TButton",
                                   command=self.export_csv)
        self.btn_csv.grid(row=1, column=0, padx=4, pady=4)

        self.btn_pdf = ttk.Button(btn_frame, text="Export PDF", style="Warning.TButton",
                                   command=self.export_pdf)
        self.btn_pdf.grid(row=1, column=1, padx=4, pady=4)

        if self.role == "admin":
            self.btn_add_user = ttk.Button(btn_frame, text="Add User", style="Accent.TButton",
                                            command=self.open_add_user_popup)
            self.btn_add_user.grid(row=1, column=2, padx=4, pady=4)

    def _apply_role_restrictions(self):
        if self.role == "student":
            for attr in ("btn_add", "btn_update", "btn_delete", "btn_clear", "btn_add_user"):
                if hasattr(self, attr):
                    getattr(self, attr).config(state="disabled")
        if self.role == "staff" and hasattr(self, "btn_add_user"):
            self.btn_add_user.config(state="disabled")

    # ------------------------ CRUD ------------------------
    def add_student(self):
        errors = validators.validate_student_form(
            self.roll_no_var.get(), self.name_var.get(), self.email_var.get(),
            self.contact_var.get(), self.dob_var.get())
        if errors:
            messagebox.showerror("Please fix the following", "\n".join(f"- {e}" for e in errors))
            return

        address = self.address_txt.get("1.0", tk.END).strip()
        try:
            database.add_student(
                self.roll_no_var.get().strip(), self.name_var.get().strip(),
                self.email_var.get().strip(), self.gender_var.get().strip(),
                self.contact_var.get().strip(), self.dob_var.get().strip(),
                address, self.username_var.get())
            messagebox.showinfo("Success", "Student added successfully.")
            self.clear_fields()
            self.fetch_data()
        except database.DuplicateError as e:
            messagebox.showerror("Error", str(e))

    def update_student(self):
        if not self.roll_no_var.get():
            messagebox.showerror("Error", "Select a student from the list first.")
            return

        errors = validators.validate_student_form(
            self.roll_no_var.get(), self.name_var.get(), self.email_var.get(),
            self.contact_var.get(), self.dob_var.get())
        if errors:
            messagebox.showerror("Please fix the following", "\n".join(f"- {e}" for e in errors))
            return

        address = self.address_txt.get("1.0", tk.END).strip()
        try:
            updated = database.update_student(
                self.roll_no_var.get().strip(), self.name_var.get().strip(),
                self.email_var.get().strip(), self.gender_var.get().strip(),
                self.contact_var.get().strip(), self.dob_var.get().strip(),
                address, self.username_var.get())
            if not updated:
                messagebox.showwarning("Not Found", "No student with that Roll No exists.")
                return
            messagebox.showinfo("Updated", "Student record updated.")
            self.fetch_data()
            self.clear_fields()
        except database.DuplicateError as e:
            messagebox.showerror("Error", str(e))

    def delete_student(self):
        if not self.roll_no_var.get():
            messagebox.showerror("Error", "Select a student from the list first.")
            return
        if not messagebox.askyesno("Confirm", "Delete this student record?"):
            return

        deleted = database.delete_student(self.roll_no_var.get().strip())
        if not deleted:
            messagebox.showwarning("Not Found", "No student with that Roll No exists.")
            return
        messagebox.showinfo("Deleted", "Student record deleted.")
        self.fetch_data()
        self.clear_fields()

    def get_cursor(self, _event):
        sel = self.student_table.focus()
        vals = self.student_table.item(sel, "values")
        if not vals:
            return
        self.roll_no_var.set(vals[0])
        self.name_var.set(vals[1])
        self.email_var.set(vals[2])
        self.gender_var.set(vals[3] or "Male")
        self.contact_var.set(vals[4])
        self.dob_var.set(vals[5])
        self.address_txt.delete("1.0", tk.END)
        self.address_txt.insert(tk.END, vals[6])
        if self.role != "student":
            self.username_var.set(vals[7] if len(vals) > 7 else "")

    def clear_fields(self):
        self.roll_no_var.set("")
        self.name_var.set("")
        self.email_var.set("")
        self.gender_var.set("Male")
        self.contact_var.set("")
        self.dob_var.set("")
        self.username_var.set("" if self.role != "student" else self.username)
        self.address_txt.delete("1.0", tk.END)

    # ------------------------ Search & Load ------------------------
    def _populate(self, rows):
        self.student_table.delete(*self.student_table.get_children())
        for i, r in enumerate(rows):
            tag = "evenrow" if i % 2 == 0 else "oddrow"
            # Tk's Treeview stringifies values via Tcl, turning a Python
            # None (e.g. an unlinked student's username) into the literal
            # text "None". Store "" instead so it round-trips correctly
            # when a row is re-read for editing.
            clean = tuple("" if v is None else v for v in r)
            self.student_table.insert("", tk.END, values=clean, tags=(tag,))

    def fetch_data(self):
        self._populate(database.fetch_students(self.role, self.username))

    def search_student(self):
        val = self.search_txt.get().strip()
        if not val:
            messagebox.showerror("Error", "Enter a value to search for.")
            return
        rows = database.search_students(self.role, self.username, self.search_by.get(), val)
        self._populate(rows)
        if not rows:
            messagebox.showinfo("No Results", "No matching student records were found.")

    def sort_by(self, column):
        ascending = self.sort_state.get(column, True)
        items = [(self.student_table.set(k, column), k) for k in self.student_table.get_children("")]
        items.sort(key=lambda t: t[0].lower(), reverse=not ascending)
        for index, (_, k) in enumerate(items):
            self.student_table.move(k, "", index)
        for index, (_, k) in enumerate(items):
            tag = "evenrow" if index % 2 == 0 else "oddrow"
            self.student_table.item(k, tags=(tag,))
        self.sort_state[column] = not ascending

    # ------------------------ Export ------------------------
    def export_csv(self):
        rows = self.student_table.get_children()
        if not rows:
            messagebox.showwarning("No Data", "No data to export.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv",
                                             filetypes=[("CSV files", "*.csv")], title="Save CSV")
        if not path:
            return
        data = [self.student_table.item(r)["values"] for r in rows]
        try:
            export.export_csv(data, path)
            messagebox.showinfo("Exported", f"CSV saved to:\n{path}")
        except OSError as e:
            messagebox.showerror("Export Failed", f"Could not write file:\n{e}")

    def export_pdf(self):
        rows = self.student_table.get_children()
        if not rows:
            messagebox.showwarning("No Data", "No data to export.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".pdf",
                                             filetypes=[("PDF files", "*.pdf")], title="Save PDF")
        if not path:
            return
        data = [self.student_table.item(r)["values"] for r in rows]
        try:
            export.export_pdf(data, path)
            messagebox.showinfo("Exported", f"PDF saved to:\n{path}")
        except ImportError as e:
            messagebox.showerror("Missing Dependency", str(e))
        except OSError as e:
            messagebox.showerror("Export Failed", f"Could not write file:\n{e}")

    # ------------------------ Admin: Add User ------------------------
    def open_add_user_popup(self):
        win = tk.Toplevel(self.root)
        win.title("Add New User")
        win.geometry("380x300")
        win.resizable(False, False)
        win.configure(bg=self.colors["bg"])
        win.transient(self.root)
        win.grab_set()

        frm = ttk.Frame(win, style="Card.TFrame", padding=20)
        frm.pack(fill="both", expand=True, padx=16, pady=16)
        frm.columnconfigure(1, weight=1)

        ttk.Label(frm, text="Add New User", style="SectionTitle.TLabel").grid(
            row=0, column=0, columnspan=2, pady=(0, 14), sticky="w")

        ttk.Label(frm, text="Username", style="Field.TLabel").grid(row=1, column=0, sticky="w", pady=6)
        uname = ttk.Entry(frm)
        uname.grid(row=1, column=1, sticky="ew", pady=6)

        ttk.Label(frm, text="Password", style="Field.TLabel").grid(row=2, column=0, sticky="w", pady=6)
        pwd = ttk.Entry(frm, show="*")
        pwd.grid(row=2, column=1, sticky="ew", pady=6)

        ttk.Label(frm, text="Role", style="Field.TLabel").grid(row=3, column=0, sticky="w", pady=6)
        role_var = tk.StringVar(value="student")
        ttk.Combobox(frm, textvariable=role_var, values=list(database.VALID_ROLES),
                     state="readonly").grid(row=3, column=1, sticky="ew", pady=6)

        def save_user():
            u, p, r = uname.get(), pwd.get(), role_var.get()
            errors = validators.validate_new_user(u, p)
            if errors:
                messagebox.showerror("Please fix the following",
                                      "\n".join(f"- {e}" for e in errors), parent=win)
                return
            try:
                database.add_user(u.strip(), p, r)
                messagebox.showinfo("Success", f"User '{u.strip()}' added as {r}.", parent=win)
                win.destroy()
            except database.DuplicateError as e:
                messagebox.showerror("Error", str(e), parent=win)

        ttk.Button(frm, text="Add User", style="Success.TButton",
                   command=save_user).grid(row=4, column=0, columnspan=2, pady=(16, 0), sticky="ew")

    # ------------------------ Theme ------------------------
    def toggle_theme(self):
        self.dark_mode = not self.dark_mode
        self.colors = apply_theme(self.root, dark_mode=self.dark_mode)
        self.theme_btn.config(text="Light Mode" if self.dark_mode else "Dark Mode")
        self.address_txt.config(bg=self.colors["surface"], fg=self.colors["text"],
                                 insertbackground=self.colors["text"])
        self.student_table.tag_configure("oddrow", background=self.colors["row_alt"])
        self.student_table.tag_configure("evenrow", background=self.colors["row"])
