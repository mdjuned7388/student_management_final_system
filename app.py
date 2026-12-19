from flask import Flask, render_template, request, redirect, session
import mysql.connector
import os

app = Flask(__name__)

# ================= SECRET KEY =================

app.secret_key = "student_management_secret_2026"


# ================= MYSQL CONNECTION =================

db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="12345",
    database="student_management"
)


# ================= UPLOAD FOLDER =================

UPLOAD_FOLDER = "static/uploads"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# ================= LOGIN =================

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get("username")
        password = request.form.get("password")

        # Login details
        if username == "admin" and password == "admin123":

            session["logged_in"] = True
            session["username"] = username

            return redirect("/")

        else:

            return render_template(
                "login.html",
                error="Invalid username or password"
            )

    return render_template("login.html")


# ================= LOGOUT =================

@app.route("/logout")
def logout():

    session.clear()

    return redirect("/login")


# ================= HOME / DASHBOARD =================

@app.route("/")
def home():

    # Login check
    if not session.get("logged_in"):
        return redirect("/login")

    cursor = db.cursor(dictionary=True)

    # Get all students
    cursor.execute(
        "SELECT * FROM students ORDER BY id DESC"
    )

    students = cursor.fetchall()

    # Total students
    cursor.execute(
        "SELECT COUNT(*) AS total FROM students"
    )

    total_result = cursor.fetchone()

    total_students = total_result["total"]

    # Total courses
    cursor.execute(
        """
        SELECT COUNT(DISTINCT course) AS total
        FROM students
        WHERE course IS NOT NULL
        AND course != ''
        """
    )

    course_result = cursor.fetchone()

    total_courses = course_result["total"]

    # Course statistics
    cursor.execute(
        """
        SELECT
            course,
            COUNT(*) AS student_count
        FROM students
        WHERE course IS NOT NULL
        AND course != ''
        GROUP BY course
        ORDER BY student_count DESC
        """
    )

    course_stats = cursor.fetchall()

    cursor.close()

    return render_template(
        "index.html",
        students=students,
        total_students=total_students,
        total_courses=total_courses,
        course_stats=course_stats,
        username=session.get("username")
    )


# ================= ADD STUDENT =================

@app.route("/add", methods=["POST"])
def add_student():

    if not session.get("logged_in"):
        return redirect("/login")

    name = request.form.get("name")
    email = request.form.get("email")
    phone = request.form.get("phone")
    course = request.form.get("course")
    age = request.form.get("age")

    cursor = db.cursor()

    sql = """
        INSERT INTO students
        (name, email, phone, course, age)
        VALUES (%s, %s, %s, %s, %s)
    """

    values = (
        name,
        email,
        phone,
        course,
        age
    )

    cursor.execute(sql, values)

    db.commit()

    cursor.close()

    return redirect("/")


# ================= STUDENT PROFILE =================

@app.route("/profile/<int:id>")
def profile(id):

    if not session.get("logged_in"):
        return redirect("/login")

    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM students WHERE id = %s",
        (id,)
    )

    student = cursor.fetchone()

    cursor.close()

    if student is None:
        return "Student not found"

    # Check student photo
    photo = None

    extensions = [
        ".jpg",
        ".jpeg",
        ".png",
        ".webp"
    ]

    for extension in extensions:

        filename = str(id) + extension

        filepath = os.path.join(
            UPLOAD_FOLDER,
            filename
        )

        if os.path.exists(filepath):

            photo = filename

            break

    return render_template(
        "profile.html",
        student=student,
        photo=photo
    )


# ================= UPLOAD PHOTO =================

@app.route(
    "/upload_photo/<int:id>",
    methods=["POST"]
)
def upload_photo(id):

    if not session.get("logged_in"):
        return redirect("/login")

    if "photo" not in request.files:
        return redirect("/profile/" + str(id))

    photo = request.files["photo"]

    if photo.filename == "":
        return redirect("/profile/" + str(id))

    # Allowed image types
    allowed_extensions = {
        "jpg",
        "jpeg",
        "png",
        "webp"
    }

    original_name = photo.filename

    if "." not in original_name:
        return redirect("/profile/" + str(id))

    extension = (
        original_name
        .rsplit(".", 1)[1]
        .lower()
    )

    if extension not in allowed_extensions:
        return redirect("/profile/" + str(id))

    # Delete old photo
    old_extensions = [
        ".jpg",
        ".jpeg",
        ".png",
        ".webp"
    ]

    for old_extension in old_extensions:

        old_file = os.path.join(
            UPLOAD_FOLDER,
            str(id) + old_extension
        )

        if os.path.exists(old_file):
            os.remove(old_file)

    # New filename
    filename = str(id) + "." + extension

    filepath = os.path.join(
        UPLOAD_FOLDER,
        filename
    )

    photo.save(filepath)

    return redirect(
        "/profile/" + str(id)
    )


# ================= DELETE STUDENT =================

@app.route("/delete/<int:id>")
def delete_student(id):

    if not session.get("logged_in"):
        return redirect("/login")

    cursor = db.cursor()

    cursor.execute(
        "DELETE FROM students WHERE id = %s",
        (id,)
    )

    db.commit()

    cursor.close()

    # Delete student's photo
    extensions = [
        ".jpg",
        ".jpeg",
        ".png",
        ".webp"
    ]

    for extension in extensions:

        filepath = os.path.join(
            UPLOAD_FOLDER,
            str(id) + extension
        )

        if os.path.exists(filepath):
            os.remove(filepath)

    return redirect("/")


# ================= EDIT STUDENT =================

@app.route("/edit/<int:id>")
def edit_student(id):

    if not session.get("logged_in"):
        return redirect("/login")

    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM students WHERE id = %s",
        (id,)
    )

    student = cursor.fetchone()

    cursor.close()

    if student is None:
        return "Student not found"

    return render_template(
        "edit.html",
        student=student
    )


# ================= UPDATE STUDENT =================

@app.route(
    "/update/<int:id>",
    methods=["POST"]
)
def update_student(id):

    if not session.get("logged_in"):
        return redirect("/login")

    name = request.form.get("name")
    email = request.form.get("email")
    phone = request.form.get("phone")
    course = request.form.get("course")
    age = request.form.get("age")

    cursor = db.cursor()

    sql = """
        UPDATE students
        SET
            name = %s,
            email = %s,
            phone = %s,
            course = %s,
            age = %s
        WHERE id = %s
    """

    values = (
        name,
        email,
        phone,
        course,
        age,
        id
    )

    cursor.execute(
        sql,
        values
    )

    db.commit()

    cursor.close()

    return redirect("/")


# ================= RUN APPLICATION =================

if __name__ == "__main__":

    app.run(
        debug=True
    )