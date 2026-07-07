"""
Automated Document and Record Management System
Backend: Flask + SQLite (built-in database, no server install required)
"""

import os
import sqlite3
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory, g
from flask_cors import CORS
from werkzeug.utils import secure_filename

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
DATABASE = os.path.join(BASE_DIR, "records.db")
ALLOWED_EXTENSIONS = {"pdf", "doc", "docx", "txt", "xlsx", "xls", "png", "jpg", "jpeg", "csv"}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

app = Flask(__name__)
CORS(app)  # allows the frontend (opened separately) to call this API
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024  # 25 MB upload limit


# ---------------------------------------------------------------------------
# Database helpers (SQLite is part of Python's standard library -> "inbuilt")
# ---------------------------------------------------------------------------
def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    with app.app_context():
        db = get_db()
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT,
                filename TEXT NOT NULL,
                original_name TEXT NOT NULL,
                uploaded_at TEXT NOT NULL
            )
            """
        )
        db.commit()


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def row_to_dict(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "category": row["category"],
        "description": row["description"],
        "original_name": row["original_name"],
        "uploaded_at": row["uploaded_at"],
    }


# ---------------------------------------------------------------------------
# API Routes
# ---------------------------------------------------------------------------

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "message": "Backend is running"})


@app.route("/api/documents", methods=["GET"])
def get_documents():
    """List all documents, optionally filtered by a search term or category."""
    search = request.args.get("search", "").strip()
    category = request.args.get("category", "").strip()

    db = get_db()
    query = "SELECT * FROM documents WHERE 1=1"
    params = []

    if search:
        query += " AND (title LIKE ? OR description LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])

    if category:
        query += " AND category = ?"
        params.append(category)

    query += " ORDER BY uploaded_at DESC"
    rows = db.execute(query, params).fetchall()
    return jsonify([row_to_dict(r) for r in rows])


@app.route("/api/documents/<int:doc_id>", methods=["GET"])
def get_document(doc_id):
    db = get_db()
    row = db.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
    if row is None:
        return jsonify({"error": "Document not found"}), 404
    return jsonify(row_to_dict(row))

from flask import send_from_directory
import os

FRONTEND_DIR = os.path.join(os.path.dirname(__file__), '..', 'frontend')

@app.route('/')
def serve_index():
    return send_from_directory(FRONTEND_DIR, 'index.html')

@app.route('/<path:filename>')
def serve_static(filename):
    return send_from_directory(FRONTEND_DIR, filename)



@app.route("/api/documents", methods=["POST"])
def upload_document():
    """Add a new document record + save the uploaded file to disk."""
    title = request.form.get("title", "").strip()
    category = request.form.get("category", "").strip()
    description = request.form.get("description", "").strip()
    file = request.files.get("file")

    if not title or not category:
        return jsonify({"error": "Title and category are required"}), 400

    if not file or file.filename == "":
        return jsonify({"error": "A file must be uploaded"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "File type not allowed"}), 400

    original_name = file.filename
    safe_name = secure_filename(original_name)
    timestamp = datetime.now().strftime("%Y%m%d%H%M%S%f")
    stored_name = f"{timestamp}_{safe_name}"
    file.save(os.path.join(app.config["UPLOAD_FOLDER"], stored_name))

    db = get_db()
    cursor = db.execute(
        """
        INSERT INTO documents (title, category, description, filename, original_name, uploaded_at)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (title, category, description, stored_name, original_name,
         datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
    )
    db.commit()

    new_row = db.execute("SELECT * FROM documents WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return jsonify(row_to_dict(new_row)), 201


@app.route("/api/documents/<int:doc_id>", methods=["PUT"])
def update_document(doc_id):
    """Update metadata (title/category/description) of an existing record."""
    db = get_db()
    row = db.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
    if row is None:
        return jsonify({"error": "Document not found"}), 404

    data = request.get_json(force=True) or {}
    title = data.get("title", row["title"])
    category = data.get("category", row["category"])
    description = data.get("description", row["description"])

    db.execute(
        "UPDATE documents SET title = ?, category = ?, description = ? WHERE id = ?",
        (title, category, description, doc_id),
    )
    db.commit()

    updated = db.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
    return jsonify(row_to_dict(updated))


@app.route("/api/documents/<int:doc_id>", methods=["DELETE"])
def delete_document(doc_id):
    db = get_db()
    row = db.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
    if row is None:
        return jsonify({"error": "Document not found"}), 404

    file_path = os.path.join(app.config["UPLOAD_FOLDER"], row["filename"])
    if os.path.exists(file_path):
        os.remove(file_path)

    db.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
    db.commit()
    return jsonify({"message": "Document deleted successfully"})


@app.route("/api/documents/<int:doc_id>/download", methods=["GET"])
def download_document(doc_id):
    db = get_db()
    row = db.execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
    if row is None:
        return jsonify({"error": "Document not found"}), 404
    return send_from_directory(
        app.config["UPLOAD_FOLDER"],
        row["filename"],
        as_attachment=True,
        download_name=row["original_name"],
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    init_db()
    print("Database ready at:", DATABASE)
    print("Uploads folder:", UPLOAD_FOLDER)
    app.run(debug=True, port=5000)
