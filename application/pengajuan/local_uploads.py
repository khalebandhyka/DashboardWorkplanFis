from pathlib import Path
from uuid import uuid4


PROJECT_ROOT = Path(__file__).resolve().parents[2]
UPLOAD_ROOT = PROJECT_ROOT / 'uploads'

CATEGORY_DIRECTORIES = {
    'FLOWCHART': 'Flowchart',
    'DATA_PENDUKUNG': 'Data Pendukung',
}

ALLOWED_EXTENSIONS = {
    'FLOWCHART': {'.pdf', '.png', '.jpg', '.jpeg'},
    'DATA_PENDUKUNG': {'.xls', '.xlsx', '.csv'},
}


def save_uploaded_file(category, original_name, contents):
    if category not in CATEGORY_DIRECTORIES:
        raise ValueError('Kategori file tidak valid.')
    if not isinstance(contents, bytes):
        raise TypeError('Konten file harus berupa bytes.')

    extension = Path(original_name).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS[category]:
        raise ValueError('Ekstensi file tidak valid untuk kategori tersebut.')

    relative_path = (
        Path('uploads') / CATEGORY_DIRECTORIES[category] /
        '{}{}'.format(uuid4().hex, extension)
    )
    destination = PROJECT_ROOT / relative_path
    destination.parent.mkdir(parents=True, exist_ok=True)
    created = False
    try:
        with destination.open('xb') as uploaded_file:
            created = True
            uploaded_file.write(contents)
    except OSError:
        if created and destination.exists():
            destination.unlink()
        raise
    return relative_path.as_posix()


def resolve_uploaded_file(relative_path):
    if not isinstance(relative_path, str) or not relative_path.strip():
        raise ValueError('Path file lokal tidak valid.')

    relative = Path(relative_path)
    if relative.is_absolute():
        raise ValueError('Path file lokal harus relatif.')

    resolved = (PROJECT_ROOT / relative).resolve()
    try:
        resolved.relative_to(UPLOAD_ROOT.resolve())
    except ValueError as error:
        raise ValueError('Path file berada di luar folder uploads.') from error

    return resolved if resolved.is_file() else None


def delete_uploaded_file(relative_path):
    path = resolve_uploaded_file(relative_path)
    if path is None:
        return False
    path.unlink()
    return True
