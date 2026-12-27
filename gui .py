"""Tkinter desktop client for the FastAPI user-management API."""

import tkinter as tk
from tkinter import messagebox, ttk

import requests

BASE_URL = "http://127.0.0.1:8000"


class UserGUI:
    def __init__(self, root):
        self.root = root
        root.title("User Manager")
        root.geometry("800x540")
        root.minsize(650, 430)

        self.user_id = tk.StringVar()
        self.name = tk.StringVar()
        self.email = tk.StringVar()
        self.roll = tk.StringVar()
        self.status = tk.StringVar(value="Ready")

        container = ttk.Frame(root, padding=16)
        container.pack(fill="both", expand=True)

        form = ttk.LabelFrame(container, text="User Details", padding=12)
        form.pack(fill="x")
        form.columnconfigure(1, weight=1)
        form.columnconfigure(3, weight=1)

        fields = (
            ("User ID", self.user_id, 0, 0),
            ("Name", self.name, 0, 2),
            ("Email", self.email, 1, 0),
            ("Roll", self.roll, 1, 2),
        )
        for label, variable, row, column in fields:
            ttk.Label(form, text=label).grid(
                row=row, column=column, sticky="w", padx=(0, 8), pady=6
            )
            ttk.Entry(form, textvariable=variable).grid(
                row=row, column=column + 1, sticky="ew", padx=(0, 10), pady=6
            )

        buttons = ttk.Frame(container, padding=(0, 12))
        buttons.pack(fill="x")
        for label, command in (
            ("Add", self.add_user),
            ("Find by ID", self.find_user),
            ("Update", self.update_user),
            ("Delete", self.delete_user),
            ("Refresh", self.load_users),
            ("Clear", self.clear_form),
        ):
            ttk.Button(buttons, text=label, command=command).pack(
                side="left", padx=(0, 6)
            )

        table_frame = ttk.Frame(container)
        table_frame.pack(fill="both", expand=True)

        columns = ("id", "name", "email", "roll")
        self.tree = ttk.Treeview(
            table_frame, columns=columns, show="headings", selectmode="browse"
        )
        for column, heading, width in (
            ("id", "ID", 55),
            ("name", "Name", 170),
            ("email", "Email", 240),
            ("roll", "Roll", 130),
        ):
            self.tree.heading(column, text=heading)
            self.tree.column(column, width=width, minwidth=45, stretch=column != "id")

        scrollbar = ttk.Scrollbar(
            table_frame, orient="vertical", command=self.tree.yview
        )
        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self.select_user)

        ttk.Label(container, textvariable=self.status).pack(anchor="w", pady=(10, 0))
        root.after(100, self.load_users)

    def api_request(self, method, endpoint, data=None):
        """Send a request and report API or connection errors."""
        try:
            response = requests.request(
                method, f"{BASE_URL}{endpoint}", json=data, timeout=5
            )
        except requests.RequestException as exc:
            self.status.set("Could not connect to the API.")
            messagebox.showerror("Connection Error", str(exc))
            return None

        try:
            result = response.json()
        except ValueError:
            result = None

        if not response.ok:
            detail = (
                result.get("detail", response.reason)
                if isinstance(result, dict)
                else response.reason
            )
            if isinstance(detail, list):
                detail = "\n".join(
                    str(item.get("msg", item)) if isinstance(item, dict) else str(item)
                    for item in detail
                )
            self.status.set(f"Request failed: HTTP {response.status_code}")
            messagebox.showerror("API Error", str(detail))
            return None

        if isinstance(result, dict) and "error" in result:
            self.status.set(str(result["error"]))
            messagebox.showerror("API Error", str(result["error"]))
            return None

        if result is None:
            self.status.set("Unexpected API response.")
            messagebox.showerror("API Error", "The API did not return JSON.")
            return None

        return result

    def get_form_data(self):
        data = {
            "name": self.name.get().strip(),
            "email": self.email.get().strip(),
            "roll": self.roll.get().strip(),
        }
        if not all(data.values()):
            messagebox.showwarning("Missing Information", "Enter a name, email and roll.")
            return None
        return data

    def get_user_id(self):
        try:
            user_id = int(self.user_id.get())
            if user_id <= 0:
                raise ValueError
            return user_id
        except ValueError:
            messagebox.showwarning("Invalid ID", "Enter a positive integer user ID.")
            return None

    def load_users(self):
        users = self.api_request("GET", "/users/")
        if users is None:
            return

        for item in self.tree.get_children():
            self.tree.delete(item)

        for user in users:
            self.tree.insert(
                "", "end", iid=str(user["id"]),
                values=(user["id"], user["name"], user["email"], user.get("roll") or "")
            )
        self.status.set(f"{len(users)} user(s) loaded.")

    def populate_form(self, user_id, name, email, roll):
        self.user_id.set(user_id)
        self.name.set(name)
        self.email.set(email)
        self.roll.set(roll or "")

    def select_user(self, event=None):
        selection = self.tree.selection()
        if selection:
            values = self.tree.item(selection[0], "values")
            self.populate_form(*values)

    def find_user(self):
        user_id = self.get_user_id()
        if user_id is None:
            return

        user = self.api_request("GET", f"/users/{user_id}")
        if user is not None:
            if self.tree.exists(str(user_id)):
                self.tree.selection_set(str(user_id))
                self.tree.see(str(user_id))
            self.populate_form(
                user["id"], user["name"], user["email"], user.get("roll")
            )
            self.status.set(f"User {user_id} found.")

    def add_user(self):
        data = self.get_form_data()
        if data is None:
            return

        if self.api_request("POST", "/users/", data) is not None:
            self.clear_form()
            self.load_users()

    def update_user(self):
        user_id = self.get_user_id()
        if user_id is None:
            return
        data = self.get_form_data()
        if data is None:
            return

        # Your FastAPI update endpoint uses /user/ (singular).
        if self.api_request("PUT", f"/user/{user_id}", data) is not None:
            self.clear_form()
            self.load_users()

    def delete_user(self):
        user_id = self.get_user_id()
        if user_id is None:
            return

        if not messagebox.askyesno("Confirm Delete", f"Delete user {user_id}?"):
            return

        if self.api_request("DELETE", f"/users/{user_id}") is not None:
            self.clear_form()
            self.load_users()

    def clear_form(self):
        for variable in (self.user_id, self.name, self.email, self.roll):
            variable.set("")
        selection = self.tree.selection()
        if selection:
            self.tree.selection_remove(*selection)


if __name__ == "__main__":
    root = tk.Tk()
    UserGUI(root)
    root.mainloop()
