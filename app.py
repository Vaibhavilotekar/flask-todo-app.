from flask import Flask, render_template, request, redirect, session, url_for
from werkzeug.security import generate_password_hash, check_password_hash
import os
import json
from datetime import datetime

app = Flask(__name__)
app.secret_key = "your_secret_key_here"  # change this to a strong secret

USERS_FILE = "users.json"

# Helper functions to load and save users
def load_users():
    if not os.path.exists(USERS_FILE):
        return {}
    with open(USERS_FILE, "r") as f:
        return json.load(f)

def save_users(users):
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=4)

# Task file per user
def get_task_file():
    return f"tasks_{session['username']}.json"

def load_tasks():
    task_file = get_task_file()
    if not os.path.exists(task_file):
        return []
    with open(task_file, "r") as f:
        return json.load(f)

def save_tasks(tasks):
    task_file = get_task_file()
    with open(task_file, "w") as f:
        json.dump(tasks, f, indent=4)

# Routes

@app.route("/")
def home():
    if "username" in session:
        return redirect(url_for("tasks"))
    return redirect(url_for("login"))

# Signup
@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        users = load_users()
        username = request.form["username"].strip()
        password = request.form["password"]

        if username in users:
            return "Username already exists! Please choose another.", 400
        if len(password) < 4:
            return "Password must be at least 4 characters.", 400

        hashed = generate_password_hash(password)
        users[username] = hashed
        save_users(users)
        return redirect(url_for("login"))
    return render_template("signup.html")

# Login
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        users = load_users()
        username = request.form["username"].strip()
        password = request.form["password"]

        if username not in users or not check_password_hash(users[username], password):
            return "Invalid username or password.", 400

        session["username"] = username
        return redirect(url_for("tasks"))
    return render_template("login.html")

# Logout
@app.route("/logout")
def logout():
    session.pop("username", None)
    return redirect(url_for("login"))

# Tasks page (list, add)
@app.route("/tasks", methods=["GET", "POST"])
def tasks():
    if "username" not in session:
        return redirect(url_for("login"))

    tasks = load_tasks()

    if request.method == "POST":
        text = request.form["item"].strip()
        deadline_str = request.form["deadline"]

        if not text:
            return "Task name cannot be empty.", 400

        try:
            deadline_time = datetime.strptime(deadline_str, "%Y-%m-%dT%H:%M")
        except:
            return "Invalid deadline format.", 400

        if deadline_time <= datetime.now():
            return "Deadline cannot be in the past.", 400

        tasks.append({
            "text": text,
            "created": datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
            "deadline": deadline_str,
            "status": "Pending"
        })
        save_tasks(tasks)
        return redirect(url_for("tasks"))

    return render_template("tasks.html", tasks=tasks, username=session["username"])
@app.route("/toggle_status/<int:index>")
def toggle_status(index):
    if "username" not in session:
        return redirect(url_for("login"))

    tasks = load_tasks()
    if 0 <= index < len(tasks):
        # Set default status if missing (for older tasks)
        if "status" not in tasks[index]:
            tasks[index]["status"] = "Pending"
            
        current = tasks[index]["status"]
        tasks[index]["status"] = "Completed" if current == "Pending" else "Pending"
        save_tasks(tasks)
    return redirect(url_for("tasks"))


# Delete task
@app.route("/delete/<int:index>")
def delete(index):
    if "username" not in session:
        return redirect(url_for("login"))

    tasks = load_tasks()
    if 0 <= index < len(tasks):
        tasks.pop(index)
        save_tasks(tasks)
    return redirect(url_for("tasks"))

# Edit task
@app.route("/edit/<int:index>", methods=["GET", "POST"])
def edit(index):
    if "username" not in session:
        return redirect(url_for("login"))

    tasks = load_tasks()

    if index < 0 or index >= len(tasks):
        return "Invalid task index.", 400

    if request.method == "POST":
        text = request.form["item"].strip()
        deadline_str = request.form["deadline"]

        if not text:
            return "Task name cannot be empty.", 400

        try:
            deadline_time = datetime.strptime(deadline_str, "%Y-%m-%dT%H:%M")
        except:
            return "Invalid deadline format.", 400

        if deadline_time <= datetime.now():
            return "Deadline cannot be in the past.", 400

        tasks[index]["text"] = text
        tasks[index]["deadline"] = deadline_str
        save_tasks(tasks)
        return redirect(url_for("tasks"))

    return render_template("edit.html", task=tasks[index])

# Profile & change password
@app.route("/profile", methods=["GET", "POST"])
def profile():
    if "username" not in session:
        return redirect(url_for("login"))

    users = load_users()
    username = session["username"]

    if request.method == "POST":
        current_password = request.form["current_password"]
        new_password = request.form["new_password"]
        confirm_password = request.form["confirm_password"]

        if not check_password_hash(users[username], current_password):
            return "Current password incorrect.", 400

        if new_password != confirm_password:
            return "New passwords do not match.", 400

        if len(new_password) < 4:
            return "Password must be at least 4 characters.", 400

        users[username] = generate_password_hash(new_password)
        save_users(users)
        return "Password updated successfully!"

    return render_template("profile.html", username=username)

if __name__ == "__main__":
    app.run(debug=False)
