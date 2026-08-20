import os
import uuid
from datetime import date
from werkzeug.utils import secure_filename
from config import Config


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in Config.ALLOWED_IMAGE_EXT


def save_photo(file_storage, subfolder):
    """Save an uploaded photo into static/uploads/<subfolder>/ and return the relative path
    (relative to /static/) or None if no valid file was supplied."""
    if not file_storage or file_storage.filename == "":
        return None
    if not allowed_file(file_storage.filename):
        return None

    ext = file_storage.filename.rsplit(".", 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    folder = os.path.join(Config.UPLOAD_FOLDER, subfolder)
    os.makedirs(folder, exist_ok=True)
    filepath = os.path.join(folder, filename)
    file_storage.save(filepath)
    return f"uploads/{subfolder}/{filename}"


def delete_photo(relative_path):
    if not relative_path:
        return
    full_path = os.path.join(os.path.dirname(Config.UPLOAD_FOLDER), relative_path)
    try:
        if os.path.exists(full_path):
            os.remove(full_path)
    except OSError:
        pass


def autofit_columns(ws, min_width=10, padding=2):
    """Auto-size column widths for an openpyxl worksheet, safely skipping
    merged cells (which raise AttributeError on .column_letter)."""
    from openpyxl.cell.cell import MergedCell
    from openpyxl.utils import get_column_letter

    widths = {}
    for row in ws.iter_rows():
        for cell in row:
            if isinstance(cell, MergedCell):
                continue
            if cell.value is None:
                continue
            col_idx = cell.column
            length = len(str(cell.value))
            if length > widths.get(col_idx, 0):
                widths[col_idx] = length

    for col_idx, length in widths.items():
        ws.column_dimensions[get_column_letter(col_idx)].width = max(min_width, length + padding)


def add_years(d: date, years: int) -> date:
    """Add whole years to a date, handling Feb 29 safely."""
    try:
        return d.replace(year=d.year + years)
    except ValueError:
        # handles Feb 29 -> Feb 28
        return d.replace(month=2, day=28, year=d.year + years)
