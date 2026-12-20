from pathlib import Path

import pytest

from pdf_uploads import PdfUploadState, UploadAccessError, UploadInProgressError


def test_same_filename_uploads_stay_with_their_owners_and_cleanup_isolated(tmp_path):
    page_a = PdfUploadState(tmp_path)
    page_b = PdfUploadState(tmp_path)

    destination_a = tmp_path / page_a.begin(101, "notes.pdf")
    destination_b = tmp_path / page_b.begin(202, "notes.pdf")
    assert destination_a != destination_b
    destination_a.write_bytes(b"contenido privado de A")
    destination_b.write_bytes(b"contenido privado de B")

    assert page_a.resolve(101, "notes.pdf").read_bytes() == b"contenido privado de A"
    assert page_b.resolve(202, "notes.pdf").read_bytes() == b"contenido privado de B"

    with pytest.raises(UploadAccessError):
        page_a.resolve(202, "notes.pdf")
    with pytest.raises(UploadAccessError):
        page_a.finish(202)
    assert destination_a.exists()
    assert destination_b.exists()

    page_a.finish(101)
    assert not destination_a.exists()
    assert destination_b.read_bytes() == b"contenido privado de B"

    page_b.finish(202)
    assert not destination_b.exists()


def test_page_rejects_second_upload_until_current_upload_is_cleaned(tmp_path):
    page = PdfUploadState(tmp_path)
    page.begin(101, "notes.pdf")

    with pytest.raises(UploadInProgressError):
        page.begin(101, "notes.pdf")

    path = page.resolve(101, "notes.pdf")
    path.write_bytes(b"contenido")
    page.finish(101)
    assert not path.exists()


def test_original_filename_is_never_used_as_upload_path(tmp_path):
    page = PdfUploadState(tmp_path)
    relative_path = Path(page.begin(101, "..\\other-user\\notes.pdf"))

    assert relative_path.name == "upload.pdf"
    assert ".." not in relative_path.parts
