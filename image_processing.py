from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

import cv2
import numpy as np


ShapeInfo = Tuple[str, Tuple[int, int]]


def process_image_to_guide(input_path: Path, output_dir: Path) -> Tuple[str, List[str], str]:
    """
    Load an image, find simplified geometric shapes, and generate a drawing guide image + text steps.
    Returns the guide image filename, a list of textual steps, and a short summary.
    """
    image = cv2.imread(str(input_path))
    if image is None:
        raise ValueError("Could not read image")

    resized = _resize_for_display(image, max_size=900)
    h, w = resized.shape[:2]

    gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)
    blurred = cv2.GaussianBlur(gray, (5, 5), 0)
    edges = cv2.Canny(blurred, 40, 120)

    contours, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

    # White canvas where we draw only construction shapes,
    # similar to how artists block in a drawing.
    guide = np.full_like(resized, 255)
    shapes: List[ShapeInfo] = []

    # Focus on the biggest, most important shapes first.
    contours = sorted(contours, key=cv2.contourArea, reverse=True)
    min_area = 0.003 * h * w  # ignore tiny details a bit less aggressively
    max_shapes = 40  # allow more construction shapes on complex subjects

    color_map = {
        "circle": (66, 133, 244),    # blue
        "ellipse": (59, 130, 246),   # softer blue
        "rectangle": (52, 211, 153), # green
        "square": (34, 197, 94),     # stronger green
        "triangle": (249, 115, 22),  # orange
        "pentagon": (168, 85, 247),  # purple
        "polygon": (148, 163, 184),  # neutral
    }

    for contour in contours:
        if cv2.contourArea(contour) < min_area:
            continue
        if len(shapes) >= max_shapes:
            break

        peri = cv2.arcLength(contour, True)
        approx = cv2.approxPolyDP(contour, 0.02 * peri, True)

        shape_type = _classify_shape(approx)
        if not shape_type:
            # Fallback: treat as a generic polygon if it has enough points
            if len(approx) >= 3:
                shape_type = "polygon"
            else:
                continue

        color = color_map.get(shape_type, (15, 23, 42))

        # Draw very simple blocking shapes that artists would actually use.
        if shape_type in ("circle", "ellipse"):
            if len(contour) >= 5:
                # Ellipse fit gives a nice "artist construction" feel
                ellipse = cv2.fitEllipse(contour)
                cv2.ellipse(guide, ellipse, color, 3, lineType=cv2.LINE_AA)
                cx, cy = int(ellipse[0][0]), int(ellipse[0][1])
            else:
                (x, y), radius = cv2.minEnclosingCircle(contour)
                center = (int(x), int(y))
                radius = int(radius)
                cv2.circle(guide, center, radius, color, 3, lineType=cv2.LINE_AA)
                cx, cy = center
        elif shape_type in ("rectangle", "square"):
            rect = cv2.minAreaRect(contour)
            box = cv2.boxPoints(rect)
            box = np.intp(box)
            cv2.drawContours(guide, [box], 0, color, 3, lineType=cv2.LINE_AA)
            M = cv2.moments(box)
            if M["m00"] == 0:
                continue
            cx = int(M["m10"] / M["m00"])
            cy = int(M["m01"] / M["m00"])
        else:
            cv2.drawContours(guide, [approx], -1, color, 3, lineType=cv2.LINE_AA)
            M = cv2.moments(approx)
            if M["m00"] == 0:
                continue
            cx = int(M["m10"] / M["m00"])
            cy = int(M["m01"] / M["m00"])

        cv2.putText(
            guide,
            shape_type,
            (cx - 25, cy),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (55, 65, 81),
            2,
            cv2.LINE_AA,
        )
        shapes.append((shape_type, (cx, cy)))

    guide_filename = f"guide_{input_path.stem}.png"
    output_path = output_dir / guide_filename
    cv2.imwrite(str(output_path), guide)

    steps = _build_steps(shapes)
    summary = _build_summary(shapes)
    return guide_filename, steps, summary


def _resize_for_display(image: np.ndarray, max_size: int = 900) -> np.ndarray:
    h, w = image.shape[:2]
    scale = min(max_size / float(h), max_size / float(w), 1.0)
    if scale == 1.0:
        return image
    new_w = int(w * scale)
    new_h = int(h * scale)
    return cv2.resize(image, (new_w, new_h), interpolation=cv2.INTER_AREA)


def _classify_shape(approx: np.ndarray) -> str | None:
    vertices = len(approx)
    if vertices == 3:
        return "triangle"
    if vertices == 4:
        # Distinguish square vs rectangle
        (x, y, w, h) = cv2.boundingRect(approx)
        aspect_ratio = w / float(h) if h != 0 else 0
        if 0.9 <= aspect_ratio <= 1.1:
            return "square"
        return "rectangle"
    if vertices == 5:
        return "pentagon"

    # Many-sided: circle/ellipse or generic polygon
    if vertices >= 6:
        # The drawing stage will fit an ellipse; we keep a label for nicer instructions.
        return "ellipse"

    return None


def _build_steps(shapes: List[ShapeInfo]) -> List[str]:
    if not shapes:
        return [
            "We could not detect clear shapes in your image.",
            "Try using a picture with strong contrast and simple objects.",
        ]

    counts = {}
    for shape_type, _ in shapes:
        counts[shape_type] = counts.get(shape_type, 0) + 1

    steps: List[str] = []
    step_idx = 1

    # 1. Construction pass – build from big to small
    steps.append(
        f"Step {step_idx}: Start with a light construction pass using a pencil or light pen setting. "
        "You are only searching for simple circles, ellipses, rectangles and triangles here, not details."
    )
    step_idx += 1

    if "circle" in counts:
        steps.append(
            f"Step {step_idx}: Lightly sketch the main circles that define the big round parts of your subject "
            f"(there are about {counts['circle']} circle-based areas in this guide). Focus on overall size and placement, not perfection."
        )
        step_idx += 1
    if "ellipse" in counts:
        steps.append(
            f"Step {step_idx}: Use ellipses for tilted or stretched round forms such as heads, cylinders or wheels "
            f"(around {counts['ellipse']} ellipse shapes). Think of them as circles seen in perspective."
        )
        step_idx += 1
    if "rectangle" in counts:
        steps.append(
            f"Step {step_idx}: Add rectangles to block in straight-edged areas like bodies, tables or boxes "
            f"(around {counts['rectangle']} rectangle shapes). Keep the lines straight and very light."
        )
        step_idx += 1
    if "square" in counts:
        steps.append(
            f"Step {step_idx}: Use squares where you see almost perfectly even boxes (about {counts['square']} in this guide); "
            "they help you keep proportions even on both sides."
        )
        step_idx += 1
    if "triangle" in counts:
        steps.append(
            f"Step {step_idx}: Use triangles to mark any pointy parts such as noses, ears, roofs or limbs "
            f"(roughly {counts['triangle']} triangle forms). Let them overlap your circles and rectangles."
        )
        step_idx += 1
    if "pentagon" in counts:
        steps.append(
            f"Step {step_idx}: For more complex parts, use pentagons or multi‑sided shapes "
            f"(about {counts['pentagon']} in this guide) to suggest the overall volume."
        )
        step_idx += 1
    if "polygon" in counts:
        steps.append(
            f"Step {step_idx}: Any remaining complex areas can be simplified into generic polygons "
            f"(roughly {counts['polygon']}). Keep these light—they are guides, not final lines."
        )
        step_idx += 1

    # 2. Connection pass – turn shapes into a silhouette
    steps.append(
        f"Step {step_idx}: Once the basic shapes feel balanced, lightly connect their outer edges to trace the overall silhouette of the subject."
    )
    step_idx += 1
    steps.append(
        f"Step {step_idx}: Soften any sharp corners that should feel round, and straighten any wobbly edges that should feel structural."
    )
    step_idx += 1

    # 3. Details and cleanup
    steps.append(
        f"Step {step_idx}: Add only the most important details on top of your construction (eyes, main folds, key features), "
        "still drawing lightly so you can adjust."
    )
    step_idx += 1
    steps.append(
        f"Step {step_idx}: Erase or fade the original construction shapes, keeping only the clean outline and key details."
    )
    step_idx += 1
    steps.append(
        f"Step {step_idx}: Finally, darken your final lines and, if you like, add simple shading to show light and shadow."
    )

    return steps


def _build_summary(shapes: List[ShapeInfo]) -> str:
    if not shapes:
        return "No clear shapes were detected. Try a simpler, higher-contrast image."

    counts = {}
    for shape_type, _ in shapes:
        counts[shape_type] = counts.get(shape_type, 0) + 1

    parts = [f"{count} {shape_type}{'s' if count > 1 else ''}" for shape_type, count in counts.items()]
    return "This guide breaks your drawing into " + ", ".join(parts) + "."

