from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash
from config import Config
from db import get_db_connection
from utils import login_required, role_required

app = Flask(__name__)
app.secret_key = Config.SECRET_KEY

# -------------- AUTH --------------
@app.route('/login', methods=['GET','POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']
        conn = get_db_connection()
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT * FROM users WHERE username=%s", (username,))
        user = cur.fetchone()
        cur.close()
        conn.close()
        if user and user['password'] == password:

            session['user_id'] = user['id']
            session['role'] = user['role']
            session['username'] = user['username']
            flash('Logged in successfully.', 'success')
            if user['role'] == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user['role'] == 'teacher':
                return redirect(url_for('teacher_dashboard'))
            else:
                return redirect(url_for('student_dashboard'))
        else:
            flash('Invalid credentials.', 'danger')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/')
def home():
    role = session.get('role')
    if role == 'admin':
        return redirect(url_for('admin_dashboard'))
    if role == 'teacher':
        return redirect(url_for('teacher_dashboard'))
    if role == 'student':
        return redirect(url_for('student_dashboard'))
    return redirect(url_for('login'))

# -------------- ADMIN --------------
@app.route('/admin/dashboard')
@login_required
@role_required('admin')
def admin_dashboard():
    return render_template('admin/dashboard_admin.html')

# Students CRUD
@app.route('/admin/students')
@login_required
@role_required('admin')
def manage_students():
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute('''
        SELECT s.id, s.name, s.email, s.dob, c.course_name, s.course_id
        FROM students s
        LEFT JOIN courses c ON s.course_id=c.id
        ORDER BY s.id DESC
    ''')
    students = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('admin/manage_students.html', students=students)

@app.route('/admin/students/add', methods=['GET','POST'])
@login_required
@role_required('admin')
def add_student():
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        dob = request.form['dob'] or None
        course_id = request.form['course_id'] or None

        cur.execute("INSERT INTO students (user_id, name, email, dob, course_id) VALUES (NULL,%s,%s,%s,%s)",
                    (name, email, dob, course_id))
        conn.commit()
        flash('Student added.', 'success')
        cur.close()
        conn.close()
        return redirect(url_for('manage_students'))

    cur.execute("SELECT id, course_name FROM courses ORDER BY course_name")
    courses = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('admin/add_student.html', courses=courses)

@app.route('/admin/students/edit/<int:student_id>', methods=['GET','POST'])
@login_required
@role_required('admin')
def edit_student(student_id):
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        dob = request.form['dob'] or None
        course_id = request.form['course_id'] or None
        cur.execute("UPDATE students SET name=%s, email=%s, dob=%s, course_id=%s WHERE id=%s",
                    (name, email, dob, course_id, student_id))
        conn.commit()
        flash('Student updated.', 'success')
        cur.close()
        conn.close()
        return redirect(url_for('manage_students'))

    cur.execute("SELECT * FROM students WHERE id=%s", (student_id,))
    student = cur.fetchone()
    cur.execute("SELECT id, course_name FROM courses ORDER BY course_name")
    courses = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('admin/edit_student.html', student=student, courses=courses)

@app.route('/admin/students/delete/<int:student_id>')
@login_required
@role_required('admin')
def delete_student(student_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM students WHERE id=%s", (student_id,))
    conn.commit()
    cur.close()
    conn.close()
    flash('Student deleted.', 'info')
    return redirect(url_for('manage_students'))

# Courses CRUD
@app.route('/admin/courses', methods=['GET','POST'])
@login_required
@role_required('admin')
def manage_courses():
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    if request.method == 'POST':
        name = request.form['course_name']
        cur.execute("INSERT INTO courses (course_name) VALUES (%s)", (name,))
        conn.commit()
        flash('Course added.', 'success')
    cur.execute("SELECT * FROM courses ORDER BY course_name")
    courses = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('admin/manage_courses.html', courses=courses)

@app.route('/admin/courses/delete/<int:course_id>')
@login_required
@role_required('admin')
def delete_course(course_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM courses WHERE id=%s", (course_id,))
    conn.commit()
    cur.close()
    conn.close()
    flash('Course deleted.', 'info')
    return redirect(url_for('manage_courses'))

# Subjects CRUD
@app.route('/admin/subjects', methods=['GET','POST'])
@login_required
@role_required('admin')
def manage_subjects():
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    if request.method == 'POST':
        subject_name = request.form['subject_name']
        course_id = request.form['course_id']
        teacher_id = request.form['teacher_id'] or None
        cur.execute("INSERT INTO subjects (subject_name, course_id, teacher_id) VALUES (%s,%s,%s)",
                    (subject_name, course_id, teacher_id))
        conn.commit()
        flash('Subject added.', 'success')
    cur.execute("SELECT * FROM subjects ORDER BY id DESC")
    subjects = cur.fetchall()
    cur.execute("SELECT id, course_name FROM courses ORDER BY course_name")
    courses = cur.fetchall()
    cur.execute("SELECT id, name FROM teachers ORDER BY name")
    teachers = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('admin/manage_subjects.html', subjects=subjects, courses=courses, teachers=teachers)

@app.route('/admin/subjects/delete/<int:subject_id>')
@login_required
@role_required('admin')
def delete_subject(subject_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("DELETE FROM subjects WHERE id=%s", (subject_id,))
    conn.commit()
    cur.close()
    conn.close()
    flash('Subject deleted.', 'info')
    return redirect(url_for('manage_subjects'))

# -------------- TEACHER --------------
@app.route('/teacher/dashboard')
@login_required
@role_required('teacher')
def teacher_dashboard():
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute('''
        SELECT sub.id, sub.subject_name, c.course_name
        FROM subjects sub
        LEFT JOIN teachers t ON sub.teacher_id=t.id
        LEFT JOIN courses c ON sub.course_id=c.id
        WHERE t.user_id=%s
        ORDER BY sub.subject_name
    ''', (session['user_id'],))
    subjects = cur.fetchall()
    cur.close()
    conn.close()
    return render_template('teacher/dashboard_teacher.html', subjects=subjects)

@app.route('/teacher/attendance/<int:subject_id>', methods=['GET','POST'])
@login_required
@role_required('teacher')
def take_attendance(subject_id):
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    if request.method == 'POST':
        date = request.form['date']
        cur.execute("DELETE FROM attendance WHERE subject_id=%s AND date=%s", (subject_id, date))
        for key, val in request.form.items():
            if key.startswith('student_'):
                student_id = int(key.split('_')[1])
                status = val
                cur.execute("INSERT INTO attendance (student_id, subject_id, date, status) VALUES (%s,%s,%s,%s)",
                            (student_id, subject_id, date, status))
        conn.commit()
        flash('Attendance saved.', 'success')
    cur.execute("SELECT course_id FROM subjects WHERE id=%s", (subject_id,))
    row = cur.fetchone()
    course_id = row['course_id'] if row else None
    cur.execute("SELECT id, name FROM students WHERE course_id=%s ORDER BY name", (course_id,))
    students = cur.fetchall()
    cur.execute("SELECT subject_name FROM subjects WHERE id=%s", (subject_id,))
    subj = cur.fetchone()
    subject_name = subj['subject_name'] if subj else 'Subject'
    cur.close()
    conn.close()
    return render_template('teacher/attendance.html', students=students, subject_id=subject_id, subject_name=subject_name)

@app.route('/teacher/marks/<int:subject_id>', methods=['GET','POST'])
@login_required
@role_required('teacher')
def enter_marks(subject_id):
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    if request.method == 'POST':
        cur.execute("DELETE FROM marks WHERE subject_id=%s", (subject_id,))
        for key, val in request.form.items():
            if key.startswith('mark_'):
                student_id = int(key.split('_')[1])
                if val.strip() != "":
                    cur.execute("INSERT INTO marks (student_id, subject_id, marks) VALUES (%s,%s,%s)",
                                (student_id, subject_id, int(val)))
        conn.commit()
        flash('Marks saved.', 'success')
    cur.execute("SELECT course_id FROM subjects WHERE id=%s", (subject_id,))
    row = cur.fetchone()
    course_id = row['course_id'] if row else None
    cur.execute("SELECT id, name FROM students WHERE course_id=%s ORDER BY name", (course_id,))
    students = cur.fetchall()
    cur.execute("SELECT subject_name FROM subjects WHERE id=%s", (subject_id,))
    subj = cur.fetchone()
    subject_name = subj['subject_name'] if subj else 'Subject'
    cur.close()
    conn.close()
    return render_template('teacher/marks.html', students=students, subject_id=subject_id, subject_name=subject_name)

# -------------- STUDENT --------------
@app.route('/student/dashboard')
@login_required
@role_required('student')
def student_dashboard():
    user_id = session['user_id']
    conn = get_db_connection()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT * FROM students WHERE user_id=%s", (user_id,))
    student = cur.fetchone()
    if not student:
        flash('Student profile not linked. Contact admin.', 'warning')
        return redirect(url_for('logout'))
    student_id = student['id']

    cur.execute('''
        SELECT sub.subject_name,
               SUM(CASE WHEN a.status='Present' THEN 1 ELSE 0 END) AS presents,
               COUNT(*) AS total
        FROM subjects sub
        LEFT JOIN attendance a ON a.subject_id=sub.id AND a.student_id=%s
        WHERE sub.course_id=%s
        GROUP BY sub.id
    ''', (student_id, student['course_id']))
    attendance = cur.fetchall()

    cur.execute('''
        SELECT sub.subject_name, m.marks
        FROM subjects sub
        LEFT JOIN marks m ON m.subject_id=sub.id AND m.student_id=%s
        WHERE sub.course_id=%s
        ORDER BY sub.subject_name
    ''', (student_id, student['course_id']))
    marks = cur.fetchall()

    cur.close()
    conn.close()
    return render_template('student/dashboard_student.html', student=student, attendance=attendance, marks=marks)

if __name__ == '__main__':
    app.run(debug=True)

