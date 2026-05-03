import os
import sqlite3
from flask import Flask, render_template, request, redirect, session

app = Flask(__name__)
# Change this to a very long random string for security!
app.secret_key = "journalism_data_pro_2026_secret"

# Ensure the database path works on both Windows and Linux (Cloud)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "tasks.db")


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # This allows accessing columns by name
    return conn

def init_db():
    with get_db() as conn:
        # User Table
        conn.execute('''CREATE TABLE IF NOT EXISTS users 
                        (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                         username TEXT UNIQUE, 
                         password TEXT)''')
        # Tasks Table with Priority
        conn.execute('''CREATE TABLE IF NOT EXISTS tasks 
                        (id INTEGER PRIMARY KEY AUTOINCREMENT, 
                         user_id INTEGER, 
                         name TEXT, 
                         status TEXT, 
                         priority TEXT DEFAULT 'Medium')''')
        
        # Check if priority column exists (for upgrading old local DBs)
        try:
            conn.execute("ALTER TABLE tasks ADD COLUMN priority TEXT DEFAULT 'Medium'")
        except:
            pass 
        conn.commit()

@app.route("/")
def index():
    if "user_id" not in session:
        return redirect("/login")
    
    conn = get_db()
    # Sort by Status (Pending first), then by Priority (High -> Low)
    query = """
        SELECT id, name, status, priority 
        FROM tasks 
        WHERE user_id = ? 
        ORDER BY 
            CASE WHEN status = 'pending' THEN 0 ELSE 1 END,
            CASE WHEN priority = 'High' THEN 0 WHEN priority = 'Medium' THEN 1 ELSE 2 END,
            id DESC
    """
    tasks = conn.execute(query, (session["user_id"],)).fetchall()
    conn.close()
    return render_template("index.html", tasks=tasks)

@app.route("/add", methods=["POST"])
def add():
    if "user_id" in session:
        task_name = request.form.get("task")
        priority = request.form.get("priority", "Medium")
        if task_name:
            with get_db() as conn:
                conn.execute("INSERT INTO tasks (user_id, name, status, priority) VALUES (?, ?, ?, ?)",
                             (session["user_id"], task_name, 'pending', priority))
        return redirect("/")
    return redirect("/login")

@app.route("/done/<int:task_id>")
def done(task_id):
    with get_db() as conn:
        conn.execute("UPDATE tasks SET status = 'done' WHERE id = ? AND user_id = ?", 
                     (task_id, session["user_id"]))
    return redirect("/")

@app.route("/delete/<int:task_id>")
def delete(task_id):
    with get_db() as conn:
        conn.execute("DELETE FROM tasks WHERE id = ? AND user_id = ?", 
                     (task_id, session["user_id"]))
    return redirect("/")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        conn = get_db()
        user = conn.execute("SELECT * FROM users WHERE username = ? AND password = ?", 
                            (username, password)).fetchone()
        conn.close()
        if user:
            session["user_id"] = user["id"]
            return redirect("/")
    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")
        try:
            with get_db() as conn:
                conn.execute("INSERT INTO users (username, password) VALUES (?, ?)", (username, password))
            return redirect("/login")
        except:
            return "Username already exists!"
    return render_template("register.html")

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

try:
    init_db()
except Exception as e:
    print(f"Database init error: {e}")

if __name__ == "__main__":
    
    # Cloud-friendly port selection
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)