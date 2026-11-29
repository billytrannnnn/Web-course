from flask import Flask, render_template, request, redirect, url_for
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)

# Database config
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///youtube.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

# Database Model
class Video(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    channel = db.Column(db.String(100))
    views = db.Column(db.Integer, default=0)
    likes = db.Column(db.Integer, default=0)
    dislikes = db.Column(db.Integer, default=0)


# Create database and seed data
@app.before_request
def create_tables():
    db.create_all()
    if Video.query.count() == 0:
        sample_videos = [
            Video(title="Python for Beginners", channel="Code Master", views=1200),
            Video(title="Top 10 Football Goals", channel="Football TV", views=5400),
            Video(title="Minecraft Survival Episode 1", channel="Gaming World", views=8900),
        ]
        db.session.add_all(sample_videos)
        db.session.commit()

# Home page
@app.route("/")
def home():
    return render_template("home.html")

# Video list
@app.route("/videos")
def video_list():
    videos = Video.query.all()
    return render_template("videos.html", videos=videos)

# Video detail
@app.route("/videos/<int:video_id>", methods=["GET", "POST"])
def video_detail(video_id):
    video = Video.query.get_or_404(video_id)
    if request.method == "POST":
        action = request.form.get("action")
        if action == "like":
            video.likes += 1
        if action == "dislike":
            video.dislikes += 1
        db.session.commit()
    else:
        # increase views when user opens page
        video.views += 1
        db.session.commit()
    return render_template("video_detail.html", video=video)

@app.route("/add", methods=["GET", "POST"])
def add_video():
    if request.method == "POST":
        title = request.form.get("title")
        channel = request.form.get("channel")
        new_video = Video(
            title=title,
            channel=channel,
            views=0,
            likes=0,
            dislikes=0
        )
        db.session.add(new_video)
        db.session.commit()
        return redirect(url_for("video_list"))
    return render_template("add_video.html")

@app.route("/videos/<int:video_id>/edit", methods=["GET", "POST"])
def edit_video(video_id):
    video = Video.query.get_or_404(video_id)
    if request.method == "POST":
        video.title = request.form.get("title")
        video.channel = request.form.get("channel")
        db.session.commit()
        return redirect(url_for("video_detail", video_id=video.id))
    return render_template("edit_video.html", video=video)

@app.route("/videos/<int:video_id>/delete", methods=["POST"])
def delete_video(video_id):
    video = Video.query.get_or_404(video_id)
    db.session.delete(video)
    db.session.commit()
    return redirect(url_for("video_list"))

if __name__ == "__main__":
    app.run(debug=True)