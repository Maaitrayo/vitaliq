import pytest

from backend.app.ingestion import input as export_input


@pytest.fixture
def export_folder(tmp_path):
    folder = tmp_path / "inbox" / "dated-export"
    folder.mkdir(parents=True)
    return folder


def test_selects_primary_xml_only(export_folder):
    (export_folder / "export.xml").write_bytes(b"<HealthData/>")
    (export_folder / "export_cda.xml").write_bytes(b"ignored")

    with export_input.open_export_xml(export_folder.parent, export_folder) as source:
        assert source.read() == b"<HealthData/>"


def test_sidecar_cannot_replace_missing_primary_xml(export_folder):
    (export_folder / "export_cda.xml").write_bytes(b"ignored")

    with pytest.raises(FileNotFoundError):
        with export_input.open_export_xml(export_folder.parent, export_folder):
            pytest.fail("Opened an export without export.xml")


@pytest.mark.parametrize("content", [b"", b"12345"])
def test_rejects_empty_or_oversized_primary_xml(export_folder, monkeypatch, content):
    monkeypatch.setattr(export_input, "MAX_XML_BYTES", 4)
    (export_folder / "export.xml").write_bytes(content)

    with pytest.raises(export_input.ExportInputError, match="nonempty regular file"):
        with export_input.open_export_xml(export_folder.parent, export_folder):
            pytest.fail("Opened a file outside the size limit")


def test_rejects_folder_outside_inbox(export_folder):
    outside = export_folder.parent.parent / "outside"
    outside.mkdir()
    (outside / "export.xml").write_bytes(b"<HealthData/>")
    traversal = export_folder.parent / ".." / outside.name

    with pytest.raises(export_input.ExportInputError, match="inside the Apple Health inbox"):
        with export_input.open_export_xml(export_folder.parent, traversal):
            pytest.fail("Opened an export outside the inbox")


def test_rejects_link_to_sidecar(export_folder):
    sidecar = export_folder / "export_cda.xml"
    sidecar.write_bytes(b"ignored")
    try:
        (export_folder / "export.xml").symlink_to(sidecar)
    except OSError as error:
        if getattr(error, "winerror", None) == 1314:
            pytest.skip("Windows does not grant symlink creation to this process")
        raise

    with pytest.raises(export_input.ExportInputError, match="directly inside"):
        with export_input.open_export_xml(export_folder.parent, export_folder):
            pytest.fail("Opened a linked sidecar")


def test_rejects_xml_modified_during_read(export_folder):
    path = export_folder / "export.xml"
    path.write_bytes(b"<HealthData/>")

    with pytest.raises(export_input.ExportInputError, match="changed during reading"):
        with export_input.open_export_xml(export_folder.parent, export_folder) as source:
            assert source.read() == b"<HealthData/>"
            with path.open("ab") as writer:
                writer.write(b"\n")
