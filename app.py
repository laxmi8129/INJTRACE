import hashlib
import os
import uuid
from werkzeug.utils import secure_filename
from flask import Flask, render_template, request, redirect, url_for, flash, session
from database import get_db_connection
from werkzeug.security import generate_password_hash, check_password_hash

app = Flask(__name__)
app.secret_key = "injtrace_secret_key_2026"
# RAM DUMP UPLOAD SETTINGS

UPLOAD_FOLDER = os.path.join(app.root_path, "secure_uploads")

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024 * 1024

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {"raw", "dmp", "mem"}

# HOME PAGE
@app.route("/")
def home():
    return render_template("index.html")


# USER REGISTRATION
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        if password != confirm_password:
            flash("Passwords do not match!")
            return redirect(url_for("register"))

        hashed_password = generate_password_hash(password)

        db = get_db_connection()

        if db is None:
            flash("Database connection failed!")
            return redirect(url_for("register"))

        cursor = db.cursor()

        try:
            query = """
                INSERT INTO users (name, email, password, role)
                VALUES (%s, %s, %s, %s)
            """

            cursor.execute(
                query,
                (name, email, hashed_password, "Investigator")
            )

            db.commit()

            flash("Registration successful! Please login.")
            return redirect(url_for("login"))

        except Exception as error:
            db.rollback()
            print("Registration error:", error)
            flash("Email already registered or registration failed.")

        finally:
            cursor.close()
            db.close()

    return render_template("register.html")


# USER LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        db = get_db_connection()

        if db is None:
            flash("Database connection failed!")
            return redirect(url_for("login"))

        cursor = db.cursor()

        try:
            cursor.execute(
                """
                SELECT user_id, name, password, role
                FROM users
                WHERE email = %s
                """,
                (email,)
            )

            user = cursor.fetchone()

            if user and check_password_hash(user[2], password):

                session["user_id"] = user[0]
                session["name"] = user[1]
                session["role"] = user[3]

                if user[3] == "Admin":
                    return redirect(url_for("admin_dashboard"))

                elif user[3] == "Investigator":
                    return redirect(url_for("investigator_dashboard"))

                elif user[3] == "Analyst":
                    return redirect(url_for("analyst_dashboard"))

            flash("Invalid email or password!")

        finally:
            cursor.close()
            db.close()

    return render_template("login.html")


# ADMIN DASHBOARD
@app.route("/admin_dashboard")
def admin_dashboard():

    if "user_id" not in session or session["role"] != "Admin":
        return redirect(url_for("login"))

    return render_template("admin_dashboard.html")


# INVESTIGATOR DASHBOARD
@app.route("/investigator_dashboard")
def investigator_dashboard():

    if "user_id" not in session or session["role"] != "Investigator":
        return redirect(url_for("login"))

    return render_template("investigator_dashboard.html")


# ANALYST DASHBOARD
@app.route("/analyst_dashboard")
def analyst_dashboard():

    if "user_id" not in session or session["role"] != "Analyst":
        return redirect(url_for("login"))

    return render_template("analyst_dashboard.html")


# USER LOGOUT
@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# RAM DUMP UPLOAD ROUTE

@app.route("/upload_dump", methods=["GET", "POST"])
def upload_dump():

    if "user_id" not in session or session.get("role") != "Investigator":
        return redirect(url_for("login"))

    if request.method == "POST":

        file = request.files.get("dump_file")

        if not file or file.filename == "":
            flash("Please select a RAM dump file.")
            return redirect(url_for("upload_dump"))

        filename = secure_filename(file.filename)

        if "." not in filename:
            flash("Invalid file format.")
            return redirect(url_for("upload_dump"))

        extension = filename.rsplit(".", 1)[1].lower()

        if extension not in ALLOWED_EXTENSIONS:
            flash("Only RAW, DMP and MEM files are allowed.")
            return redirect(url_for("upload_dump"))

        stored_filename = f"{uuid.uuid4().hex}.{extension}"

        file_path = os.path.join(
            app.config["UPLOAD_FOLDER"],
            stored_filename
        )

        file.save(file_path)

        # SHA-256 HASH GENERATION
        sha256_hash = hashlib.sha256()

        with open(file_path, "rb") as uploaded_file:
            for chunk in iter(lambda: uploaded_file.read(4096), b""):
                sha256_hash.update(chunk)

        file_hash = sha256_hash.hexdigest()

        flash("RAM dump uploaded successfully!")
        flash("SHA-256 Hash: " + file_hash)

        return redirect(url_for("upload_dump"))

    return render_template("upload_dump.html")



# RUN APPLICATION
if __name__ == "__main__":
    app.run(debug=True)