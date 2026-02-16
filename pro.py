from flask import Flask, request, redirect, render_template_string
from flask_sqlalchemy import SQLAlchemy
import boto3

app = Flask(__name__)

# ------------------ CONFIG ------------------
DB_USER = "admin"
DB_PASS = "password"
DB_HOST = "your-rds-endpoint.amazonaws.com"
DB_NAME = "blogdb"

app.config["SQLALCHEMY_DATABASE_URI"] = f"mysql+pymysql://{DB_USER}:{DB_PASS}@{DB_HOST}/{DB_NAME}"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

S3_BUCKET = "your-bucket-name"
AWS_ACCESS_KEY = "YOUR_KEY"
AWS_SECRET_KEY = "YOUR_SECRET"
AWS_REGION = "ap-south-1"

# ------------------ INIT ------------------
db = SQLAlchemy(app)

s3 = boto3.client(
    "s3",
    aws_access_key_id=AWS_ACCESS_KEY,
    aws_secret_access_key=AWS_SECRET_KEY,
    region_name=AWS_REGION
)

# ------------------ MODEL ------------------
class Post(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200))
    content = db.Column(db.Text)
    image_url = db.Column(db.String(500))

# ------------------ HTML TEMPLATES ------------------
INDEX_HTML = """
<h1>AWS Blog App</h1>
<a href="/create">Create Post</a>
<hr>
{% for post in posts %}
    <h2>{{post.title}}</h2>
    <p>{{post.content}}</p>
    {% if post.image_url %}
        <img src="{{post.image_url}}" width="200"><br>
    {% endif %}
    <hr>
{% endfor %}
"""

CREATE_HTML = """
<h1>Create Post</h1>
<form method="POST" enctype="multipart/form-data">
Title:<br>
<input name="title"><br><br>

Content:<br>
<textarea name="content"></textarea><br><br>

Image:<br>
<input type="file" name="image"><br><br>

<button type="submit">Post</button>
</form>
"""

# ------------------ ROUTES ------------------
@app.route("/")
def index():
    posts = Post.query.all()
    return render_template_string(INDEX_HTML, posts=posts)

@app.route("/create", methods=["GET","POST"])
def create():
    if request.method == "POST":
        title = request.form["title"]
        content = request.form["content"]
        file = request.files["image"]

        image_url = None
        if file and file.filename != "":
            filename = file.filename
            s3.upload_fileobj(file, S3_BUCKET, filename)
            image_url = f"https://{S3_BUCKET}.s3.amazonaws.com/{filename}"

        post = Post(title=title, content=content, image_url=image_url)
        db.session.add(post)
        db.session.commit()

        return redirect("/")

    return render_template_string(CREATE_HTML)

# ------------------ RUN ------------------
if __name__ == "__main__":
    with app.app_context():
        db.create_all()
    app.run(host="0.0.0.0", port=5000)
