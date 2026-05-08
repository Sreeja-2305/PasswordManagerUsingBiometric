from flask import Flask, render_template, request, redirect, url_for, session, flash
from models import db, User, Credential
from crypto_utils import encrypt_text, decrypt_text
from face_auth import register_face, authenticate_face
import os

app = Flask(__name__)
app.secret_key = "your_secret_key_change_this"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///passwords.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["UPLOAD_FOLDER"] = "fingerprints"

db.init_app(app)

with app.app_context():
    db.create_all()

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"].strip()
        email = request.form["email"].strip()
        phone = request.form["phone"].strip()
        gender = request.form["gender"].strip()
        address = request.form["address"].strip()
        password = request.form["password"]
        confirm_password = request.form["confirm_password"]

        fingerprint_file = request.files.get("fingerprint")

        if password != confirm_password:
            flash("Passwords do not match")
            return redirect(url_for("register"))

        existing_user = User.query.filter(
            (User.username == username) | (User.email == email)
        ).first()

        if existing_user:
            flash("Username or email already exists")
            return redirect(url_for("register"))

        fingerprint_path = None
        if fingerprint_file and fingerprint_file.filename != "":
            safe_name = username.replace(" ", "_").lower()
            fingerprint_path = os.path.join(app.config["UPLOAD_FOLDER"], f"{safe_name}.jpg")
            fingerprint_file.save(fingerprint_path)

        face_path = register_face(username)
        if not face_path:
            flash("Face registration cancelled or failed")
            return redirect(url_for("register"))

        new_user = User(
            username=username,
            email=email,
            phone=phone,
            gender=gender,
            address=address,
            fingerprint_image=fingerprint_path,
            face_path=face_path
        )
        new_user.set_password(password)

        db.session.add(new_user)
        db.session.commit()

        flash("Registration successful. Please login.")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"]

        user = User.query.filter_by(username=username).first()

        if not user:
            flash("User not found")
            return redirect(url_for("login"))

        if not user.check_password(password):
            flash("Wrong password")
            return redirect(url_for("login"))

        if not authenticate_face(user.face_path):
            flash("Face not matched")
            return redirect(url_for("login"))

        session["user_id"] = user.id
        session["username"] = user.username
        session["email"] = user.email

        flash("Login successful")
        return redirect(url_for("dashboard"))

    return render_template("login.html")


@app.route("/dashboard", methods=["GET", "POST"])
def dashboard():
    if "user_id" not in session:
        flash("Please login first")
        return redirect(url_for("login"))

    user_id = session["user_id"]

    if request.method == "POST":
        website = request.form["website"].strip()
        account_username = request.form["account_username"].strip()
        password = request.form["password"].strip()

        encrypted_password = encrypt_text(password)

        new_credential = Credential(
            website=website,
            account_username=account_username,
            password=encrypted_password,
            user_id=user_id
        )

        db.session.add(new_credential)
        db.session.commit()

        flash("Credential saved successfully")
        return redirect(url_for("dashboard"))

    user_credentials = Credential.query.filter_by(user_id=user_id).all()

    records = []
    for item in user_credentials:
        try:
            decrypted_password = decrypt_text(item.password)
        except Exception:
            decrypted_password = "Unable to decrypt"

        records.append({
            "id": item.id,
            "website": item.website,
            "account_username": item.account_username,
            "password": decrypted_password
        })

    return render_template(
        "dashboard.html",
        username=session["username"],
        records=records
    )


@app.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        email = request.form["email"].strip()
        new_password = request.form["new_password"]
        confirm_password = request.form["confirm_password"]

        if new_password != confirm_password:
            flash("Passwords do not match")
            return redirect(url_for("forgot_password"))

        user = User.query.filter_by(email=email).first()

        if not user:
            flash("User not found")
            return redirect(url_for("forgot_password"))

        user.set_password(new_password)
        db.session.commit()

        flash("Password reset successful")
        return redirect(url_for("login"))

    return render_template("forgot_password.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Logged out successfully")
    return redirect(url_for("home"))


if __name__ == "__main__":
    app.run(debug=True)