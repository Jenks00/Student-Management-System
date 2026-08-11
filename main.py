"""Entry point for the Student Management System.

Run with:
    python main.py
"""

import tkinter as tk

from app import database
from app.login_window import LoginWindow


import utils.transport
import utils.session
def main():
    database.init_db()
    root = tk.Tk()
    LoginWindow(root)
    root.mainloop()


if __name__ == "__main__":
    main()
