from flask import Flask, render_template, request, redirect, url_for
import sqlite3

app = Flask(__name__)

DATABASE = "youtube.db"

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

# Create table and seed data
@app.before_request
def create_tables():
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS videos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT NOT NULL,
        channel TEXT,
        views INTEGER DEFAULT 0,
        likes INTEGER DEFAULT 0,
        dislikes INTEGER DEFAULT 0
    )
    """)

    cursor.execute("SELECT COUNT(*) FROM videos")
    count = cursor.fetchone()[0]

    if count == 0:
        cursor.execute("""
        INSERT INTO videos (title, channel, views)
        VALUES ('Python for Beginners', 'Code Master', 1200)
        """)
        cursor.execute("""
        INSERT INTO videos (title, channel, views)
        VALUES ('Top 10 Football Goals', 'Football TV', 5400)
        """)
        cursor.execute("""
        INSERT INTO videos (title, channel, views)
        VALUES ('Minecraft Survival Episode 1', 'Gaming World', 8900)
        """)
        conn.commit()
    conn.close()


# Home
@app.route("/")
def home():
    return render_template("home.html")


# Video list
@app.route("/videos")
def video_list():
    conn = get_db_connection()
    videos = conn.execute("SELECT * FROM videos").fetchall()
    conn.close()
    return render_template("videos.html", videos=videos)


# Video detail
@app.route("/videos/<int:video_id>", methods=["GET", "POST"])
def video_detail(video_id):
    conn = get_db_connection()
    if request.method == "POST":
        action = request.form.get("action")
        if action == "like":
            conn.execute(
                "UPDATE videos SET likes = likes + 1 WHERE id = ?",
                (video_id,)
            )
        if action == "dislike":
            conn.execute(
                "UPDATE videos SET dislikes = dislikes + 1 WHERE id = ?",
                (video_id,)
            )
        conn.commit()
    else:
        # increase views
        conn.execute(
            "UPDATE videos SET views = views + 1 WHERE id = ?",
            (video_id,)
        )
        conn.commit()

    video = conn.execute(
        "SELECT * FROM videos WHERE id = ?",
        (video_id,)
    ).fetchone()

    conn.close()

    return render_template("video_detail.html", video=video)


# Add video
@app.route("/add", methods=["GET", "POST"])
def add_video():
    if request.method == "POST":
        title = request.form.get("title")
        channel = request.form.get("channel")
        conn = get_db_connection()
        conn.execute(
            """
            INSERT INTO videos (title, channel, views, likes, dislikes)
            VALUES (?, ?, 0, 0, 0)
            """,
            (title, channel)
        )
        conn.commit()
        conn.close()
        return redirect(url_for("video_list"))
    return render_template("add_video.html")


# Edit video
@app.route("/<int:video_id>/edit", methods=["GET", "POST"])
def edit_video(video_id):
    conn = get_db_connection()
    if request.method == "POST":
        title = request.form.get("title")
        channel = request.form.get("channel")

        conn.execute(
            """
            UPDATE videos
            SET title = ?, channel = ?
            WHERE id = ?
            """,
            (title, channel, video_id)
        )
        conn.commit()
        conn.close()
        return redirect(url_for("video_detail", video_id=video_id))

    video = conn.execute(
        "SELECT * FROM videos WHERE id = ?",
        (video_id,)
    ).fetchone()
    conn.close()
    return render_template("edit_video.html", video=video)


# Delete video
@app.route("/<int:video_id>/delete", methods=["POST"])
def delete_video(video_id):
    conn = get_db_connection()
    conn.execute(
        "DELETE FROM videos WHERE id = ?",
        (video_id,)
    )
    conn.commit()
    conn.close()
    return redirect(url_for("video_list"))


if __name__ == "__main__":
    app.run(debug=True)






# # Cách 1
# videos = [
#     {
#         "id": 1,
#         "title": "Python for Beginners",
#         "channel": "Code Master",
#         "views": 1200,
#         "likes": 0,
#         "dislikes": 0,
#         "liked": False   # logic giả: user đã like chưa
#     },
#     {
#         "id": 2,
#         "title": "Top 10 Football Goals",
#         "channel": "Football TV",
#         "views": 5400,
#         "likes": 0,
#         "dislikes": 0,
#         "liked": False
#     }
# ]

# @app.route("/videos")
# def video_list():
#     return render_template("videos.html", videos=videos)


# # Cách 2
# @app.route("/videos")
# def video_list():
#     videos = Video.query.all()
#     return render_template("videos.html", videos=videos)


# # Cách 3
# @app.route("/videos")
# def video_list():
#     conn = get_db_connection()
#     videos = conn.execute("SELECT * FROM videos").fetchall()
#     conn.close()
#     return render_template("videos.html", videos=videos)