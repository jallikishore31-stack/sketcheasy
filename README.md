# SketchEasy

SketchEasy is a small web application that turns any image into a simple drawing guide using basic geometric shapes. It uses **Flask** for the backend and **OpenCV** + **NumPy** for image analysis.

## Features

- **Upload an image** via a clean, single-page interface.
- **OpenCV analysis** to find strong contours in the image.
- **Simplified shape overlay**: circles, rectangles, triangles, and other polygons.
- **Beginner-friendly drawing steps** automatically generated from the detected shapes.

## Project structure

- `app.py` – Flask application entry point.
- `image_processing.py` – OpenCV logic to simplify an image into shapes and build a guide.
- `templates/` – HTML templates (`base.html`, `index.html`, `result.html`).
- `static/css/style.css` – Modern UI styling.
- `static/js/main.js` – Small enhancements (file name display, simple loading state).
- `uploads/` – Uploaded images (created at runtime).
- `generated/` – Generated guide images (created at runtime).

## Getting started (local development)

1. **Create a virtual environment (optional but recommended):**

   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   # or
   source .venv/bin/activate  # macOS / Linux
   ```

2. **Install dependencies:**

   ```bash
   pip install -r requirements.txt
   ```

3. **Run the development server:**

   ```bash
   python app.py
   ```

4. **Open the app in your browser:**

   Visit `http://127.0.0.1:5000/` and upload an image.

## Deploying to production

The project is ready to run behind a production WSGI server such as **Gunicorn**.

1. **Install dependencies (on your server):**

   ```bash
   pip install -r requirements.txt
   ```

2. **Run with Gunicorn (basic example):**

   ```bash
   gunicorn wsgi:app --bind 0.0.0.0:8000 --workers 3 --timeout 120
   ```

3. **Optional: Use the provided `Procfile`**

   Some PaaS providers (like Render/Heroku-compatible platforms) will automatically use the `Procfile`:

   ```text
   web: gunicorn wsgi:app --timeout 120 --workers 3
   ```

4. **Set environment variables:**

   - `SKETCHEASY_SECRET_KEY` – a long random string for session security.
   - `PORT` – the port your platform expects (many PaaS providers set this automatically).
   - `SKETCHEASY_DEBUG` – set to `0` in production to disable Flask debug mode (Gunicorn ignores it but local runs will respect it).

## Notes

- The analysis works best on images with clear contrast and simple subjects.
- This project is for educational and prototyping purposes; do not expose it directly to the internet without adding proper security, validation, and logging.

