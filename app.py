import os
import uuid
from pathlib import Path

from flask import Flask, render_template, request, redirect, url_for, send_from_directory, flash

from image_processing import process_image_to_guide


BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
GUIDE_DIR = BASE_DIR / "generated"

UPLOAD_DIR.mkdir(exist_ok=True)
GUIDE_DIR.mkdir(exist_ok=True)


def create_app() -> Flask:
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.environ.get("SKETCHEASY_SECRET_KEY", "change-me-in-production")
    app.config["UPLOAD_FOLDER"] = str(UPLOAD_DIR)
    app.config["GUIDE_FOLDER"] = str(GUIDE_DIR)
    app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB

    @app.route("/", methods=["GET", "POST"])
    def index():
        if request.method == "POST":
            file = request.files.get("image")
            if not file or file.filename == "":
                flash("Please choose an image file to upload.")
                return redirect(request.url)

            filename = secure_filename_with_uuid(file.filename)
            upload_path = UPLOAD_DIR / filename
            file.save(upload_path)

            try:
                guide_filename, steps, summary = process_image_to_guide(upload_path, GUIDE_DIR)
            except Exception as exc:  # noqa: BLE001
                # In a real app you would log this
                flash("Sorry, something went wrong while analyzing your image.")
                return redirect(request.url)

            return render_template(
                "result.html",
                original_image=url_for("uploaded_file", filename=filename),
                guide_image=url_for("guide_file", filename=guide_filename),
                steps=steps,
                summary=summary,
            )

        return render_template("index.html")

    @app.route("/uploads/<path:filename>")
    def uploaded_file(filename: str):
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    @app.route("/guides/<path:filename>")
    def guide_file(filename: str):
        return send_from_directory(app.config["GUIDE_FOLDER"], filename)

    return app


def secure_filename_with_uuid(filename: str) -> str:
    """
    Very small helper to avoid collisions and strip dangerous characters.
    """
    name, ext = os.path.splitext(filename)
    safe_name = "".join(ch for ch in name if ch.isalnum() or ch in ("-", "_")).strip("._")
    if not safe_name:
        safe_name = "image"
    return f"{safe_name}-{uuid.uuid4().hex}{ext.lower()}"


if __name__ == "__main__":
    flask_app = create_app()
    debug_flag = os.environ.get("SKETCHEASY_DEBUG", "1") == "1"
    flask_app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)), debug=debug_flag)

