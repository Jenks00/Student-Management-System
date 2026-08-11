"""Centralized ttk styling for a consistent, modern look across the app."""

from tkinter import ttk

# ---- Palette ----
LIGHT = {
    "bg": "#f4f6f9",
    "surface": "#ffffff",
    "border": "#d7dde5",
    "text": "#1f2933",
    "muted": "#5f6b7a",
    "header_bg": "#1f2d3d",
    "header_fg": "#ffffff",
    "primary": "#2563eb",
    "primary_fg": "#ffffff",
    "success": "#15803d",
    "danger": "#b91c1c",
    "warning": "#c2650a",
    "accent": "#6d28d9",
    "row_alt": "#eef2f8",
    "row": "#ffffff",
}

DARK = {
    "bg": "#111827",
    "surface": "#1a2333",
    "border": "#2c3a52",
    "text": "#e5e9f0",
    "muted": "#9aa7b8",
    "header_bg": "#0b1220",
    "header_fg": "#ffffff",
    "primary": "#3b82f6",
    "primary_fg": "#ffffff",
    "success": "#22c55e",
    "danger": "#ef4444",
    "warning": "#f59e0b",
    "accent": "#a78bfa",
    "row_alt": "#202b40",
    "row": "#1a2333",
}

FONT_FAMILY = "Segoe UI"


def palette(dark_mode: bool):
    return DARK if dark_mode else LIGHT


def apply_theme(root, dark_mode: bool = False):
    """Configure ttk.Style with a custom themed look. Returns the palette used."""
    colors = palette(dark_mode)
    style = ttk.Style(root)
    style.theme_use("clam")

    root.configure(bg=colors["bg"])

    style.configure(".", font=(FONT_FAMILY, 10), background=colors["bg"], foreground=colors["text"])

    style.configure("Header.TLabel", font=(FONT_FAMILY, 18, "bold"),
                     background=colors["header_bg"], foreground=colors["header_fg"])
    style.configure("HeaderBar.TFrame", background=colors["header_bg"])

    style.configure("Sub.TLabel", font=(FONT_FAMILY, 11),
                     background=colors["bg"], foreground=colors["muted"])

    style.configure("SectionTitle.TLabel", font=(FONT_FAMILY, 13, "bold"),
                     background=colors["surface"], foreground=colors["text"])

    style.configure("Card.TFrame", background=colors["surface"], relief="flat")
    style.configure("Page.TFrame", background=colors["bg"])

    style.configure("TLabel", background=colors["surface"], foreground=colors["text"])
    style.configure("Field.TLabel", background=colors["surface"], foreground=colors["muted"],
                     font=(FONT_FAMILY, 10))

    style.configure("TEntry", fieldbackground=colors["surface"], foreground=colors["text"],
                     bordercolor=colors["border"], lightcolor=colors["border"],
                     darkcolor=colors["border"], padding=6)
    style.configure("TCombobox", fieldbackground=colors["surface"], foreground=colors["text"],
                     padding=6)

    # Buttons
    style.configure("TButton", font=(FONT_FAMILY, 10, "bold"), padding=(14, 8), borderwidth=0)

    style.configure("Primary.TButton", background=colors["primary"], foreground=colors["primary_fg"])
    style.map("Primary.TButton", background=[("active", colors["primary"]), ("disabled", colors["border"])])

    style.configure("Success.TButton", background=colors["success"], foreground="#ffffff")
    style.map("Success.TButton", background=[("active", colors["success"]), ("disabled", colors["border"])])

    style.configure("Danger.TButton", background=colors["danger"], foreground="#ffffff")
    style.map("Danger.TButton", background=[("active", colors["danger"]), ("disabled", colors["border"])])

    style.configure("Warning.TButton", background=colors["warning"], foreground="#ffffff")
    style.map("Warning.TButton", background=[("active", colors["warning"]), ("disabled", colors["border"])])

    style.configure("Accent.TButton", background=colors["accent"], foreground="#ffffff")
    style.map("Accent.TButton", background=[("active", colors["accent"]), ("disabled", colors["border"])])

    style.configure("Secondary.TButton", background=colors["border"], foreground=colors["text"])
    style.map("Secondary.TButton", background=[("active", colors["border"])])

    # Treeview (data table)
    style.configure("Treeview",
                     background=colors["row"], fieldbackground=colors["row"],
                     foreground=colors["text"], rowheight=26, borderwidth=0)
    style.configure("Treeview.Heading",
                     font=(FONT_FAMILY, 10, "bold"),
                     background=colors["header_bg"], foreground=colors["header_fg"],
                     relief="flat", padding=6)
    style.map("Treeview.Heading", background=[("active", colors["header_bg"])])
    style.map("Treeview",
              background=[("selected", colors["primary"])],
              foreground=[("selected", colors["primary_fg"])])

    return colors
