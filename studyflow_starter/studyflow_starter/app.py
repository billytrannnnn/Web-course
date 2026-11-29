import os
import sqlite3
from functools import wraps
from contextlib import contextmanager
from flask import Flask, render_template, request, redirect, url_for, session, flash

app = Flask(__name__)
app.secret_key = 'studyflow-classroom-secret'

DATABASE = os.path.join(os.path.dirname(__file__), 'studyflow.db')


# DATABASE CONNECTION

@contextmanager
def get_db():
    db = sqlite3.connect(DATABASE)
    db.row_factory = sqlite3.Row
    db.execute('PRAGMA foreign_keys = ON')

    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


# LOGIN REQUIRED

def login_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return function(*args, **kwargs)
    return wrapper


# HOME

@app.route('/')
def home():
    if 'user_id' in session:
        return redirect(url_for('subjects'))
    return redirect(url_for('login'))


# USER ACCOUNT

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        full_name = request.form.get('full_name', '').strip()

        if not all([username, email, password, full_name]):
            flash('Please enter all information.')
        else:
            try:
                with get_db() as db:
                    db.execute('''
                        INSERT INTO users
                        (username, email, password, full_name)
                        VALUES (?, ?, ?, ?)
                    ''', (username, email, password, full_name))

                return redirect(url_for('login'))

            except sqlite3.IntegrityError:
                flash('Username or email already exists.')

    return render_template('register.html')


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')

        with get_db() as db:
            user = db.execute('''
                SELECT * FROM users
                WHERE email = ? AND password = ?
            ''', (email, password)).fetchone()

        if user:
            session.clear()
            session['user_id'] = user['user_id']
            session['full_name'] = user['full_name']
            return redirect(url_for('subjects'))

        flash('Incorrect email or password.')

    return render_template('login.html')


@app.route('/logout', methods=['POST'])
@login_required
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.route('/account', methods=['GET', 'POST'])
@login_required
def account():
    user_id = session['user_id']

    with get_db() as db:
        if request.method == 'POST':
            username = request.form.get('username', '').strip()
            email = request.form.get('email', '').strip()
            full_name = request.form.get('full_name', '').strip()
            password = request.form.get('password', '')

            if not all([username, email, full_name]):
                flash('Please enter all required information.')
            else:
                try:
                    if password:
                        db.execute('''
                            UPDATE users
                            SET username=?, email=?, full_name=?, password=?
                            WHERE user_id=?
                        ''', (username, email, full_name, password, user_id))
                    else:
                        db.execute('''
                            UPDATE users
                            SET username=?, email=?, full_name=?
                            WHERE user_id=?
                        ''', (username, email, full_name, user_id))

                    session['full_name'] = full_name
                    flash('Account updated successfully.')

                except sqlite3.IntegrityError:
                    flash('Username or email already exists.')

        user = db.execute(
            'SELECT * FROM users WHERE user_id=?',
            (user_id,)
        ).fetchone()

    return render_template('account.html', user=user)


# SUBJECT MANAGEMENT

@app.route('/subjects')
@login_required
def subjects():
    with get_db() as db:
        items = db.execute('''
            SELECT * FROM subjects
            WHERE user_id=?
            ORDER BY subject_id DESC
        ''', (session['user_id'],)).fetchall()

    return render_template('subjects.html', subjects=items)


@app.route('/subjects/add', methods=['GET', 'POST'])
@login_required
def add_subject():
    if request.method == 'POST':
        name = request.form.get('subject_name', '').strip()
        teacher = request.form.get('teacher', '').strip()
        description = request.form.get('description', '').strip()

        if not name:
            flash('Subject name cannot be empty.')
        else:
            with get_db() as db:
                db.execute('''
                    INSERT INTO subjects
                    (user_id, subject_name, teacher, description)
                    VALUES (?, ?, ?, ?)
                ''', (session['user_id'], name, teacher, description))

            return redirect(url_for('subjects'))

    return render_template('subject_form.html', subject=None)


def find_subject(subject_id):
    with get_db() as db:
        return db.execute('''
            SELECT * FROM subjects
            WHERE subject_id=? AND user_id=?
        ''', (subject_id, session['user_id'])).fetchone()


@app.route('/subjects/<int:subject_id>')
@login_required
def subject_detail(subject_id):
    subject = find_subject(subject_id)

    if subject is None:
        return 'Subject not found.', 404

    return render_template('subject_detail.html', subject=subject)


@app.route('/subjects/<int:subject_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_subject(subject_id):
    subject = find_subject(subject_id)

    if subject is None:
        return 'Subject not found.', 404

    if request.method == 'POST':
        name = request.form.get('subject_name', '').strip()
        teacher = request.form.get('teacher', '').strip()
        description = request.form.get('description', '').strip()

        if not name:
            flash('Subject name cannot be empty.')
        else:
            with get_db() as db:
                db.execute('''
                    UPDATE subjects
                    SET subject_name=?, teacher=?, description=?
                    WHERE subject_id=? AND user_id=?
                ''', (
                    name, teacher, description,
                    subject_id, session['user_id']
                ))

            return redirect(url_for('subject_detail', subject_id=subject_id))

    return render_template('subject_form.html', subject=subject)


@app.route('/subjects/<int:subject_id>/delete', methods=['POST'])
@login_required
def delete_subject(subject_id):
    with get_db() as db:
        db.execute('''
            DELETE FROM subjects
            WHERE subject_id=? AND user_id=?
        ''', (subject_id, session['user_id']))

    return redirect(url_for('subjects'))


# ASSIGNMENT MANAGEMENT

@app.route('/assignments')
@login_required
def assignments():
    with get_db() as db:
        items = db.execute('''
            SELECT assignments.*, subjects.subject_name
            FROM assignments
            JOIN subjects
                ON assignments.subject_id = subjects.subject_id
            WHERE assignments.user_id=?
            ORDER BY assignments.due_date ASC
        ''', (session['user_id'],)).fetchall()

        subjects_list = db.execute('''
            SELECT * FROM subjects
            WHERE user_id=?
        ''', (session['user_id'],)).fetchall()

    return render_template(
        'assignments.html',
        assignments=items,
        subjects=subjects_list
    )


@app.route('/assignments/add', methods=['GET', 'POST'])
@login_required
def add_assignment():
    with get_db() as db:
        subjects_list = db.execute('''
            SELECT * FROM subjects WHERE user_id=?
        ''', (session['user_id'],)).fetchall()

        if request.method == 'POST':
            title = request.form.get('title', '').strip()
            subject_id = request.form.get('subject_id')
            description = request.form.get('description', '').strip()
            due_date = request.form.get('due_date', '')
            priority = request.form.get('priority', 'Medium')
            status = request.form.get('status', 'Not Started')

            subject = db.execute('''
                SELECT * FROM subjects
                WHERE subject_id=? AND user_id=?
            ''', (subject_id, session['user_id'])).fetchone()

            if not title or not subject:
                flash('Please enter a title and select a subject.')
            elif priority not in ['Low', 'Medium', 'High']:
                flash('Invalid priority.')
            elif status not in ['Not Started', 'In Progress', 'Completed']:
                flash('Invalid status.')
            else:
                db.execute('''
                    INSERT INTO assignments
                    (user_id, subject_id, title, description,
                     due_date, priority, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                ''', (
                    session['user_id'], subject_id, title,
                    description, due_date, priority, status
                ))

                return redirect(url_for('assignments'))

    return render_template(
        'assignment_form.html',
        assignment=None,
        subjects=subjects_list
    )


@app.route('/assignments/<int:assignment_id>/edit', methods=['GET', 'POST'])
@login_required
def edit_assignment(assignment_id):
    with get_db() as db:
        assignment = db.execute('''
            SELECT * FROM assignments
            WHERE assignment_id=? AND user_id=?
        ''', (assignment_id, session['user_id'])).fetchone()

        if assignment is None:
            return 'Assignment not found.', 404

        subjects_list = db.execute('''
            SELECT * FROM subjects WHERE user_id=?
        ''', (session['user_id'],)).fetchall()

        if request.method == 'POST':
            title = request.form.get('title', '').strip()
            subject_id = request.form.get('subject_id')
            description = request.form.get('description', '').strip()
            due_date = request.form.get('due_date', '')
            priority = request.form.get('priority', 'Medium')
            status = request.form.get('status', 'Not Started')

            subject = db.execute('''
                SELECT * FROM subjects
                WHERE subject_id=? AND user_id=?
            ''', (subject_id, session['user_id'])).fetchone()

            if not title or not subject:
                flash('Please enter a title and select a subject.')
            elif priority not in ['Low', 'Medium', 'High']:
                flash('Invalid priority.')
            elif status not in ['Not Started', 'In Progress', 'Completed']:
                flash('Invalid status.')
            else:
                db.execute('''
                    UPDATE assignments
                    SET subject_id=?, title=?, description=?,
                        due_date=?, priority=?, status=?
                    WHERE assignment_id=? AND user_id=?
                ''', (
                    subject_id, title, description, due_date,
                    priority, status, assignment_id, session['user_id']
                ))

                return redirect(url_for('assignments'))

    return render_template(
        'assignment_form.html',
        assignment=assignment,
        subjects=subjects_list
    )


@app.route('/assignments/<int:assignment_id>/delete', methods=['POST'])
@login_required
def delete_assignment(assignment_id):
    with get_db() as db:
        db.execute('''
            DELETE FROM assignments
            WHERE assignment_id=? AND user_id=?
        ''', (assignment_id, session['user_id']))

    return redirect(url_for('assignments'))


# CALENDAR & DEADLINE

@app.route('/calendar')
@login_required
def calendar():
    with get_db() as db:
        assignments_list = db.execute('''
            SELECT assignments.*, subjects.subject_name
            FROM assignments
            JOIN subjects ON assignments.subject_id = subjects.subject_id
            WHERE assignments.user_id=?
              AND assignments.due_date IS NOT NULL
              AND assignments.due_date != ''
            ORDER BY assignments.due_date ASC
        ''', (session['user_id'],)).fetchall()

        exams_list = db.execute('''
            SELECT exams.*, subjects.subject_name
            FROM exams
            JOIN subjects ON exams.subject_id = subjects.subject_id
            WHERE exams.user_id=?
              AND date(exams.exam_date) >= date('now')
            ORDER BY exams.exam_date ASC
        ''', (session['user_id'],)).fetchall()

        events_list = db.execute('''
            SELECT calendar_events.*, subjects.subject_name
            FROM calendar_events
            LEFT JOIN subjects
                ON calendar_events.subject_id = subjects.subject_id
            WHERE calendar_events.user_id=?
            ORDER BY calendar_events.start_time ASC
        ''', (session['user_id'],)).fetchall()

        subjects_list = db.execute('''
            SELECT * FROM subjects WHERE user_id=?
        ''', (session['user_id'],)).fetchall()

    return render_template(
        'calendar.html',
        assignments=assignments_list,
        exams=exams_list,
        events=events_list,
        subjects=subjects_list
    )


@app.route('/calendar/add', methods=['POST'])
@login_required
def add_calendar_event():
    title = request.form.get('title', '').strip()
    subject_id = request.form.get('subject_id') or None
    start_time = request.form.get('start_time', '')
    end_time = request.form.get('end_time', '')
    description = request.form.get('description', '').strip()

    if not title or not start_time or not end_time:
        flash('Please enter all required information.')
        return redirect(url_for('calendar'))

    if end_time <= start_time:
        flash('End time must be after start time.')
        return redirect(url_for('calendar'))

    with get_db() as db:
        if subject_id:
            subject = db.execute('''
                SELECT * FROM subjects
                WHERE subject_id=? AND user_id=?
            ''', (subject_id, session['user_id'])).fetchone()

            if subject is None:
                flash('Invalid subject.')
                return redirect(url_for('calendar'))

        db.execute('''
            INSERT INTO calendar_events
            (user_id, subject_id, title, start_time, end_time, description)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            session['user_id'], subject_id, title,
            start_time, end_time, description
        ))

    flash('Event added successfully.')
    return redirect(url_for('calendar'))


@app.route('/calendar/delete/<int:calendar_id>', methods=['POST'])
@login_required
def delete_calendar_event(calendar_id):
    with get_db() as db:
        db.execute('''
            DELETE FROM calendar_events
            WHERE calendar_id=? AND user_id=?
        ''', (calendar_id, session['user_id']))

    flash('Event deleted.')
    return redirect(url_for('calendar'))


# GRADE MANAGEMENT

@app.route('/grades')
@login_required
def grade_management():
    with get_db() as db:
        grades = db.execute('''
            SELECT grades.*, subjects.subject_name, exams.exam_name
            FROM grades
            JOIN subjects ON grades.subject_id = subjects.subject_id
            LEFT JOIN exams ON grades.exam_id = exams.exam_id
            WHERE grades.user_id=?
            ORDER BY grades.grade_id DESC
        ''', (session['user_id'],)).fetchall()

        averages = db.execute('''
            SELECT
                subjects.subject_id,
                subjects.subject_name,
                ROUND(AVG(grades.score), 2) AS average_score,
                COUNT(grades.grade_id) AS total_grades
            FROM subjects
            LEFT JOIN grades
                ON subjects.subject_id = grades.subject_id
                AND grades.user_id=?
            WHERE subjects.user_id=?
            GROUP BY subjects.subject_id, subjects.subject_name
            ORDER BY subjects.subject_name
        ''', (session['user_id'], session['user_id'])).fetchall()

        subjects_list = db.execute('''
            SELECT * FROM subjects WHERE user_id=?
        ''', (session['user_id'],)).fetchall()

        exams_list = db.execute('''
            SELECT exams.*, subjects.subject_name
            FROM exams
            JOIN subjects ON exams.subject_id = subjects.subject_id
            WHERE exams.user_id=?
            ORDER BY exams.exam_date
        ''', (session['user_id'],)).fetchall()

    return render_template(
        'grades.html',
        grades=grades,
        averages=averages,
        subjects=subjects_list,
        exams=exams_list
    )


@app.route('/grades/add', methods=['POST'])
@login_required
def add_grade():
    subject_id = request.form.get('subject_id')
    exam_id = request.form.get('exam_id') or None
    score_text = request.form.get('score', '').strip()

    try:
        score = float(score_text)
    except (ValueError, TypeError):
        flash('Please enter a valid score.')
        return redirect(url_for('grade_management'))

    if not 0 <= score <= 10:
        flash('Score must be between 0 and 10.')
        return redirect(url_for('grade_management'))

    with get_db() as db:
        subject = db.execute('''
            SELECT * FROM subjects
            WHERE subject_id=? AND user_id=?
        ''', (subject_id, session['user_id'])).fetchone()

        if subject is None:
            flash('Please select a valid subject.')
            return redirect(url_for('grade_management'))

        if exam_id:
            exam = db.execute('''
                SELECT * FROM exams
                WHERE exam_id=? AND user_id=? AND subject_id=?
            ''', (exam_id, session['user_id'], subject_id)).fetchone()

            if exam is None:
                flash('Invalid exam.')
                return redirect(url_for('grade_management'))

        db.execute('''
            INSERT INTO grades (user_id, subject_id, exam_id, score)
            VALUES (?, ?, ?, ?)
        ''', (session['user_id'], subject_id, exam_id, score))

    flash('Grade added successfully.')
    return redirect(url_for('grade_management'))


@app.route('/grades/<int:grade_id>/delete', methods=['POST'])
@login_required
def delete_grade(grade_id):
    with get_db() as db:
        db.execute('''
            DELETE FROM grades
            WHERE grade_id=? AND user_id=?
        ''', (grade_id, session['user_id']))

    flash('Grade deleted.')
    return redirect(url_for('grade_management'))


# STUDY STATISTICS

@app.route('/statistics')
@login_required
def statistics():

    with get_db() as db:

        # 1. Assignment Statistics
        assignments = db.execute('''
            SELECT
                COUNT(*) AS total,
                COUNT(CASE WHEN status='Completed' THEN 1 END) AS completed,
                COUNT(CASE WHEN status='In Progress' THEN 1 END) AS in_progress,
                COUNT(CASE WHEN status='Not Started' THEN 1 END) AS not_started
            FROM assignments
            WHERE user_id=?
        ''', (session['user_id'],)).fetchone()

        total = assignments['total']
        completed = assignments['completed']
        in_progress = assignments['in_progress']
        not_started = assignments['not_started']

        # 2. Completion Rate
        if total > 0:
            progress = round(completed / total * 100, 1)
        else:
            progress = 0

        # 3. Average Grade
        grade = db.execute('''
            SELECT AVG(score) AS average
            FROM grades
            WHERE user_id=?
        ''', (session['user_id'],)).fetchone()

        if grade['average'] is not None:
            average = round(grade['average'], 2)
        else:
            average = 0

        # 4. Average Grade by Subject
        subjects = db.execute('''
            SELECT
                subjects.subject_name,
                AVG(grades.score) AS average
            FROM subjects
            JOIN grades
                ON subjects.subject_id = grades.subject_id
            WHERE subjects.user_id=?
              AND grades.user_id=?
            GROUP BY subjects.subject_id, subjects.subject_name
            ORDER BY subjects.subject_name
        ''', (session['user_id'], session['user_id'])).fetchall()

        subject_names = [row['subject_name'] for row in subjects]

        subject_scores = [
            round(row['average'], 2) for row in subjects
        ]

    return render_template(
        'statistics.html',
        total=total,
        completed=completed,
        in_progress=in_progress,
        not_started=not_started,
        progress=progress,
        average=average,
        subject_names=subject_names,
        subject_scores=subject_scores
    )

# RUN WEBSITE

if __name__ == '__main__':
    app.run(debug=True)