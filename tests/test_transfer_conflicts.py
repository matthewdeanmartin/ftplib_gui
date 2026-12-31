"""Regression tests for interrupted writes and queued destination conflicts."""

import ftplib
import queue
import threading
from pathlib import Path
from unittest.mock import Mock

import pytest

from ftplib_gui.ftp_client import FTPClientService, TransferCancelled
from ftplib_gui.models import RemoteEntry
from ftplib_gui.transfers import TransferManager


@pytest.mark.parametrize("outcome", ["cancel", "error", "replace", "new-conflict", "new-file"])
def test_download_publishes_only_completed_bytes(tmp_path: Path, outcome: str) -> None:
    destination = tmp_path / "report.txt"
    if outcome not in {"new-conflict", "new-file"}:
        destination.write_bytes(b"original")
    cancel = threading.Event()
    service = FTPClientService()
    service._ftp = Mock()

    def retrieve(command, callback, **kwargs):
        assert command == "RETR /report"
        callback(b"first")
        if outcome == "error":
            raise OSError("lost connection")
        if outcome == "cancel":
            cancel.set()
        if outcome == "new-conflict":
            destination.write_bytes(b"original")
        callback(b"second")

    service._ftp.retrbinary.side_effect = retrieve
    args = ("/report", str(destination), lambda _: None, cancel)
    failure = {"cancel": TransferCancelled, "error": OSError, "new-conflict": FileExistsError}.get(outcome)
    if failure:
        with pytest.raises(failure):
            service.download_file(*args, replace_existing=outcome != "new-conflict")
        assert destination.read_bytes() == b"original"
    else:
        service.download_file(*args, replace_existing=outcome == "replace")
        assert destination.read_bytes() == b"firstsecond"
    assert list(tmp_path.iterdir()) == [destination]


def test_upload_rechecks_remote_listing_before_writing(tmp_path: Path) -> None:
    service = Mock()
    manager = TransferManager(service, queue.Queue())
    source = tmp_path / "report.txt"
    source.write_bytes(b"sample")
    job = manager.enqueue_upload(source, "/incoming/report.txt", replace_existing=False)
    service.listdir.return_value = [RemoteEntry("report.txt", job.destination, False)]
    manager._run_job(job)
    service.listdir.assert_called_once_with("/incoming", require_complete=True)
    service.upload_file.assert_not_called()
    assert job.status == "failed"
    assert job.error is not None and job.destination in job.error
    retry = manager.retry(job.id)
    assert retry is not None and not retry.replace_existing
    service.listdir.return_value = []
    manager._run_job(retry)
    assert retry.status == "completed"


def test_upload_preflight_requires_a_readable_listing(tmp_path: Path) -> None:
    service = FTPClientService()
    connection = Mock()
    service._ftp = connection
    connection.mlsd.side_effect = ftplib.error_perm("MLSD unavailable")
    connection.retrlines.side_effect = lambda cmd, callback: callback("unknown server listing format")
    connection.nlst.side_effect = ftplib.error_perm("listing denied")
    source = tmp_path / "sample.txt"
    source.write_bytes(b"sample")
    manager = TransferManager(service, queue.Queue())
    job = manager.enqueue_upload(source, "/sample.txt", replace_existing=False)
    manager._run_job(job)
    assert job.status == "failed"
    assert job.error is not None and "Cannot check existing files" in job.error
    connection.storbinary.assert_not_called()


def test_fallback_name_listing_identifies_remote_conflict() -> None:
    service = FTPClientService()
    connection = Mock()
    service._ftp = connection
    connection.mlsd.side_effect = ftplib.error_perm("MLSD unavailable")
    connection.retrlines.side_effect = lambda cmd, callback: callback("unknown server listing format")
    connection.nlst.return_value = ["/archive/.", "/archive/file.txt"]
    assert [entry.path for entry in service.listdir("/archive", require_complete=True)] == ["/archive/file.txt"]
