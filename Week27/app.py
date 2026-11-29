from flask import flask

app = Flask(__name__)

videos = [
    {"id": 1, "title": "How to learn english?", "channel": "Tuong Vy Official", "views": 15000000}
    {"id": 2, "title": "Full scene Jin Kazama vs Kaguya Mishima", "channel": "MKIceandFire", "views": 4200000}
    {"id": 3, "title": "Khi ban nam giu toan bo bi mat cua lanh dao nha truong", "channel": "MoiNgayMotHai", "views": 5400}
]

@app.route("/")
def home():
    return"<h1>Youtube Backend Simulator</h1><a href='/videos'>Go to videos</a>"

@app.route("/videos")
def video_list():
    html = "<h2>Video List</h2><ul>"
    for video in videos:
        html += f"<li><a href='/videos/{video['id']}'>{video['title']}</a></li>"
    html += "</ul>"
    return html

@app.route("/videos/<int:video_id>")
def video_detail(video_id):
    for video in videos:
        if video["id"] == video_id:
            return f"""
            <h2>{video['title']}</h2>
            <p>Channel: {video['channel']}</p>
            <p>Views: {video['views']}</p>
            <a href="/videos">Back</a>
            """
    return "Video not found", 404

if __name__ == "__main__":
    app.run(debug=True)