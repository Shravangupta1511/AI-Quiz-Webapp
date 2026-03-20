from flask import Flask, render_template, request, redirect, url_for, session, send_file
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from quiz_ai import generate_quiz
import json
from reportlab.pdfgen import canvas
from io import BytesIO

app = Flask(__name__)
app.secret_key = "secretkey123"
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///database.db'
db = SQLAlchemy(app)

PASS_PERCENTAGE = 50  # Passing criteria

# -------------------- Database --------------------
class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True)
    password = db.Column(db.String(200))

class Score(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50))
    score = db.Column(db.Integer)
    total = db.Column(db.Integer)

with app.app_context():
    db.create_all()


# -------------------- Routes --------------------
@app.route("/")
def home():
    if "user" in session:
        return render_template("home.html", username=session["user"])
    return redirect(url_for("login"))

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method=="POST":
        username = request.form["username"]
        password = generate_password_hash(request.form["password"])
        if User.query.filter_by(username=username).first():
            return "Username already exists!"
        new_user = User(username=username, password=password)
        db.session.add(new_user)
        db.session.commit()
        return redirect(url_for("login"))
    return render_template("register.html")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        username = request.form["username"]
        password = request.form["password"]
        user = User.query.filter_by(username=username).first()
        if user and check_password_hash(user.password, password):
            session["user"] = username
            return redirect(url_for("home"))
        else:
            return "Invalid credentials"
    return render_template("login.html")

@app.route("/logout")
def logout():
    session.pop("user", None)
    return redirect(url_for("login"))

# -------------------- Trainer / Quiz --------------------
@app.route("/trainer", methods=["GET","POST"])
def trainer():

    if "user" not in session:
        return redirect(url_for("login"))

    if request.method=="POST":

        topic = request.form["topic"]
        questions = int(request.form["questions"])
        timer = int(request.form["timer"])

        quiz_data = generate_quiz(topic, questions)


        return render_template("quiz.html", quiz=quiz_data, timer=timer)

    return render_template("trainer.html")

# -------------------- Result / Certificate --------------------
@app.route("/result", methods=["POST"])
def result():

    score = int(request.form["score"])
    total = int(request.form.get("total", score))

    passed = (score / total * 100) >= PASS_PERCENTAGE

    # Save score in database
    new_score = Score(username=session["user"], score=score, total=total)
    db.session.add(new_score)
    db.session.commit()

    return render_template("result.html", score=score, total=total, passed=passed)

@app.route("/dashboard")
def dashboard():

    if "user" not in session:
        return redirect(url_for("login"))

    scores = Score.query.filter_by(username=session["user"]).all()

    return render_template("dashboard.html", scores=scores)

@app.route("/leaderboard")
def leaderboard():

    top_scores = Score.query.order_by(Score.score.desc()).limit(10).all()

    return render_template("leaderboard.html", scores=top_scores)

@app.route("/delete_score/<int:id>")
def delete_score(id):

    if "user" not in session:
        return redirect(url_for("login"))

    score = Score.query.get(id)

    # Only owner can delete
    if score and score.username == session["user"]:
        db.session.delete(score)
        db.session.commit()

    return redirect(url_for("dashboard"))

@app.route("/certificate", methods=["POST"])
def certificate():
    score = int(request.form["score"])
    total = int(request.form["total"])
    passed = (score / total * 100) >= PASS_PERCENTAGE

    if not passed:
        return "You cannot download certificate. Please pass first."

    buffer = BytesIO()
    c = canvas.Canvas(buffer)
    c.setFont("Helvetica-Bold", 24)
    c.drawString(100, 500, "Certificate of Achievement")
    c.setFont("Helvetica", 18)
    c.drawString(100, 450, f"Congratulations! You passed the quiz.")
    c.drawString(100, 420, f"Score: {score} / {total}")
    c.save()
    buffer.seek(0)
    return send_file(buffer, as_attachment=True, download_name="certificate.pdf", mimetype="application/pdf")

# -------------------- Run --------------------
if __name__=="__main__":
    app.run(debug=True)