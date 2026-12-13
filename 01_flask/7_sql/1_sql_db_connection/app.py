import os
from pathlib import Path
from urllib.parse import quote_plus
from dotenv import load_dotenv
from flask import Flask, jsonify, request
from sqlalchemy.exc import IntegrityError

from extensions import db
from models import User

# Load .env from the exact folder where app.py lives
BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-key")

# Read MySQL credentials from .env
db_user = os.getenv("DB_USER", "root")
db_password = quote_plus(os.getenv("DB_PASSWORD", ""))  # Safely encodes special chars like @, #, $
db_host = os.getenv("DB_HOST", "localhost")
db_port = os.getenv("DB_PORT", "3306")
db_name = os.getenv("DB_NAME", "flask_mysql_db")

# Configure MySQL connection URI
app.config["SQLALCHEMY_DATABASE_URI"] = (
    f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
)
app.config["SQLALCHEMY_ECHO"] = True  # Logs generated SQL queries in terminal

# Bind SQLAlchemy to the Flask app
db.init_app(app)

# Automatically create tables in MySQL if they do not exist
with app.app_context():
    db.create_all()

# ----------------------------------------------------
# CRUD API Routes
# ----------------------------------------------------
@app.route("/users", methods=["POST"])
def create_user():
    data = request.get_json(silent=True) or {}
    if not data.get("username") or not data.get("email"):
        return jsonify({"error": "username and email are required"}), 400

    new_user = User(username=data["username"], email=data["email"])
    try:
        db.session.add(new_user)
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Username or email already exists"}), 409

    return jsonify(new_user.to_dict()), 201

@app.route("/users", methods=["GET"])
def get_users():
    users = db.session.execute(db.select(User)).scalars().all()
    return jsonify([u.to_dict() for u in users]), 200

@app.route("/users/<int:user_id>", methods=["GET"])
def get_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404
    return jsonify(user.to_dict()), 200

@app.route("/users/<int:user_id>", methods=["PUT"])
def update_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    data = request.get_json(silent=True) or {}
    user.username = data.get("username", user.username)
    user.email = data.get("email", user.email)

    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Username or email already exists"}), 409

    return jsonify(user.to_dict()), 200
@app.route("/", methods=["GET"])
def home():
    return jsonify({"message": "Flask + MySQL API is running", "endpoints": ["/users"]}), 200

@app.route("/users/<int:user_id>", methods=["DELETE"])
def delete_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return jsonify({"error": "User not found"}), 404

    db.session.delete(user)
    db.session.commit()
    return jsonify({"status": "deleted", "user_id": user_id}), 200

if __name__ == "__main__":
    app.run(debug=True, port=5000)