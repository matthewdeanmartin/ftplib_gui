"""Session logs stay available on disk and follow the current GUI sink."""

import logging
from pathlib import Path

from ftplib_gui import logging_utils


def test_reconfiguring_session_log_replaces_previous_sink(tmp_path, monkeypatch):
    logger = logging.getLogger("test.ftp.session")
    monkeypatch.setattr(logging_utils, "LOGGER_NAME", logger.name)
    monkeypatch.setattr(logging_utils, "_GUI_HANDLER", None)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    first: list[str] = []
    second: list[str] = []
    try:
        logging_utils.configure_logging(debug=True)
        logging_utils.attach_gui_sink(first.append)
        logger.debug("Opening local folder")
        logging_utils.attach_gui_sink(second.append)
        logger.info("Transfer completed")
        assert len(first) == len(second) == 1
        assert "Opening local folder" in first[0]
        assert "Transfer completed" in second[0]
        saved = logging_utils.log_file_path().read_text(encoding="utf-8")
        assert "Opening local folder" in saved and "Transfer completed" in saved
    finally:
        for handler in logger.handlers[:]:
            logger.removeHandler(handler)
            handler.close()
