from flask import Flask, render_template, request, redirect, url_for
import sqlite3
import os

app = Flask(__name__)
DB_PATH = "youtube.db"

# =========================================================
# PHẦN 1: KẾT NỐI DATABASE
# =========================================================

def get_db():
    """Kết nối đến database SQLite"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # Trả về dict thay vì tuple
    return conn

def init_db():
    """Tạo bảng và thêm dữ liệu mẫu nếu database chưa tồn tại"""
    if os.path.exists(DB_PATH):
        return

    conn = get_db()
    cursor = conn.cursor()

    cursor.executescript("""
        CREATE TABLE IF NOT EXISTS Users (
            UserID   TEXT PRIMARY KEY,
            UserName VARCHAR(255) NOT NULL,
            Age      INTEGER
        );
        CREATE TABLE IF NOT EXISTS Channels (
            ChannelID       TEXT PRIMARY KEY,
            SubscriberCount INTEGER,
            Name            VARCHAR(255) NOT NULL
        );
        CREATE TABLE IF NOT EXISTS Videos (
            VideoID     TEXT PRIMARY KEY,
            ChannelID   TEXT REFERENCES Channels(ChannelID),
            Title       VARCHAR(100) NOT NULL,
            ViewerCount INTEGER,
            PublishDay  DATETIME
        );
        CREATE TABLE IF NOT EXISTS Subscriptions (
            UserID         TEXT REFERENCES Users(UserID),
            ChannelID      TEXT REFERENCES Channels(ChannelID),
            SubscriberDate DATETIME
        );
        CREATE TABLE IF NOT EXISTS WatchHistory (
            UserID    TEXT REFERENCES Users(UserID),
            VideoID   TEXT REFERENCES Videos(VideoID),
            WatchTime TIME
        );
    """)

    cursor.executescript("""
        INSERT INTO Users VALUES ('u1', 'Nam Nguyen', 16);
        INSERT INTO Users VALUES ('u2', 'Linh Tran',  14);
        INSERT INTO Users VALUES ('u3', 'Minh Le',    17);

        INSERT INTO Channels VALUES ('c1', 1200000, 'Spicy Tech');
        INSERT INTO Channels VALUES ('c2',  850000, 'Code With Me');
        INSERT INTO Channels VALUES ('c3',  430000, 'Daily Science');
        INSERT INTO Channels VALUES ('c4',  210000, 'Game Central');

        INSERT INTO Videos VALUES ('v1', 'c1', 'Python trong 10 phút',       980000, '2024-11-01');
        INSERT INTO Videos VALUES ('v2', 'c1', 'AI có thể thay thế dev?',   1540000, '2024-12-15');
        INSERT INTO Videos VALUES ('v3', 'c2', 'HTML cho người mới bắt đầu', 620000, '2024-10-20');
        INSERT INTO Videos VALUES ('v4', 'c2', 'CSS Grid vs Flexbox',        410000, '2025-01-05');
        INSERT INTO Videos VALUES ('v5', 'c3', 'Tại sao trời lại xanh?',     310000, '2024-09-18');
        INSERT INTO Videos VALUES ('v6', 'c3', 'Black hole là gì?',          870000, '2025-02-01');
        INSERT INTO Videos VALUES ('v7', 'c4', 'Top game free-to-play 2025', 720000, '2025-03-10');
        INSERT INTO Videos VALUES ('v8', 'c4', 'Review PS5 Pro',            1100000, '2024-11-25');

        INSERT INTO Subscriptions VALUES ('u1', 'c1', '2024-06-01');
        INSERT INTO Subscriptions VALUES ('u1', 'c2', '2024-07-15');
        INSERT INTO Subscriptions VALUES ('u2', 'c1', '2024-08-20');
        INSERT INTO Subscriptions VALUES ('u2', 'c3', '2024-09-01');
        INSERT INTO Subscriptions VALUES ('u3', 'c4', '2024-10-05');

        INSERT INTO WatchHistory VALUES ('u1', 'v1', '00:08:42');
        INSERT INTO WatchHistory VALUES ('u1', 'v2', '00:12:30');
        INSERT INTO WatchHistory VALUES ('u1', 'v5', '00:05:10');
        INSERT INTO WatchHistory VALUES ('u2', 'v3', '00:15:00');
        INSERT INTO WatchHistory VALUES ('u2', 'v6', '00:09:50');
        INSERT INTO WatchHistory VALUES ('u3', 'v7', '00:20:00');
        INSERT INTO WatchHistory VALUES ('u3', 'v8', '00:18:35');
    """)

    conn.commit()
    conn.close()
    print("✅ Database đã được tạo và thêm dữ liệu mẫu!")


# =========================================================
# PHẦN 2: CÁC ROUTE — mỗi route render 1 trang HTML riêng
# =========================================================

@app.route("/")
def index():
    """
    Trang chủ: hiển thị tất cả video
    SQL dùng: SELECT ... JOIN
    """
    keyword = request.args.get("q", "")
    conn = get_db()

    if keyword:
        videos = conn.execute("""
            SELECT  v.VideoID, v.Title, v.ViewerCount, v.PublishDay,
                    c.Name AS ChannelName, c.ChannelID
            FROM    Videos v
            JOIN    Channels c ON v.ChannelID = c.ChannelID
            WHERE   v.Title LIKE ?
            ORDER BY v.ViewerCount DESC
        """, (f"%{keyword}%",)).fetchall()
    else:
        videos = conn.execute("""
            SELECT  v.VideoID, v.Title, v.ViewerCount, v.PublishDay,
                    c.Name AS ChannelName, c.ChannelID
            FROM    Videos v
            JOIN    Channels c ON v.ChannelID = c.ChannelID
            ORDER BY v.ViewerCount DESC
        """).fetchall()

    conn.close()
    return render_template("index.html", videos=videos, keyword=keyword)


@app.route("/channels")
def channels():
    """
    Trang danh sách kênh
    SQL dùng: SELECT ... LEFT JOIN ... GROUP BY ... COUNT
    """
    conn = get_db()
    channels = conn.execute("""
        SELECT  c.ChannelID, c.Name, c.SubscriberCount,
                COUNT(v.VideoID) AS VideoCount
        FROM    Channels c
        LEFT JOIN Videos v ON c.ChannelID = v.ChannelID
        GROUP BY c.ChannelID
        ORDER BY c.SubscriberCount DESC
    """).fetchall()
    conn.close()
    return render_template("channels.html", channels=channels)


@app.route("/channels/<channel_id>")
def channel_detail(channel_id):
    """
    Trang chi tiết 1 kênh: hiển thị video của kênh đó
    SQL dùng: SELECT ... JOIN ... WHERE
    """
    conn = get_db()
    channel = conn.execute("""
        SELECT * FROM Channels WHERE ChannelID = ?
        """, (channel_id,)
    ).fetchone()

    videos = conn.execute("""
        SELECT v.VideoID, v.Title, v.ViewerCount, v.PublishDay, c.Name AS ChannelName
        FROM Videos v
        JOIN Channels c ON v.ChannelID = c.ChannelID
        WHERE c.ChannelID = ?
        ORDER BY v.PublishDay DESC
    """, (channel_id,)).fetchall()
    conn.close()

    if channel is None:
        return "Kênh không tồn tại", 404
    return render_template("channel_detail.html", channel=channel, videos=videos)


@app.route("/users")
def users():
    """
    Trang danh sách người dùng
    SQL dùng: SELECT *
    """
    conn = get_db()
    users = conn.excute("""SELECT * FROM Users""").fetchall()
    conn.close()
    return render_template("users.html", users=users)


@app.route("/users/<user_id>/history")
def watch_history(user_id):
    """
    Trang lịch sử xem của 1 user
    SQL dùng: SELECT ... JOIN ... JOIN ... WHERE (3 bảng)
    """
    


@app.route("/users/<user_id>/subscriptions")
def subscriptions(user_id):
    """
    Trang kênh đã đăng ký của 1 user
    SQL dùng: SELECT ... JOIN ... WHERE
    """
    


# =========================================================
# PHẦN 3: KHỞI ĐỘNG ỨNG DỤNG
# =========================================================

if __name__ == "__main__":
    init_db()
    app.run(debug=True)
