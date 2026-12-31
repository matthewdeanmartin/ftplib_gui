"""Desktop workflows with real Tk bindings and isolated local and remote data."""

from pathlib import Path
from tkinter import TclError, ttk
from unittest.mock import Mock

import pytest

from ftplib_gui.app import AppController
from ftplib_gui.local_files import LocalFileService
from ftplib_gui.models import ConnectionProfile, RemoteEntry, UIEvent
from ftplib_gui.profiles import ProfileStore
from ftplib_gui.ui.main_window import ReplaceDialog


@pytest.fixture
def desktop(tmp_path, monkeypatch):
    store = ProfileStore(tmp_path / "profiles.json")
    monkeypatch.setattr("ftplib_gui.app.ProfileStore", lambda: store)
    monkeypatch.setattr(LocalFileService, "home", lambda self: tmp_path)
    monkeypatch.setattr("ftplib_gui.app.server_is_available", lambda: True)
    monkeypatch.setattr("ftplib_gui.app.attach_gui_sink", Mock())
    try:
        app = AppController()
    except TclError as exc:
        if "display" in str(exc):
            pytest.skip(f"Tk requires a display: {exc}")
        raise
    app.window.root.geometry("1024x650")
    app.window.root.update()
    yield app
    app.window.root.destroy()


def test_connection_editor_and_profile_picker(desktop, monkeypatch):
    app = desktop
    profile = ConnectionProfile(name="Studio", host="example.test", protocol="ftps", default_remote_dir="/reports")
    monkeypatch.setattr(app.profile_store, "load", lambda: [profile])
    win = app.window
    editor = win.connection_bar
    win.refresh_profiles()
    win.profile_picker.current(0)
    win.profile_picker.event_generate("<<ComboboxSelected>>")
    assert editor.get_profile() == profile
    editor.settings_btn.invoke()
    assert editor.settings.winfo_manager() == "grid"
    editor.anonymous_check.invoke()
    assert editor.user_entry.instate(["disabled"])
    assert editor.verify_check.instate(["!disabled"])
    editor.protocol_var.set("ftp")
    assert editor.verify_check.instate(["disabled"])
    editor.port_var.set("invalid")
    error = Mock()
    monkeypatch.setattr("ftplib_gui.ui.connection_bar.messagebox.showerror", error)
    editor.connect_btn.invoke()
    error.assert_called_once()
    editor.port_var.set("2121")
    editor.settings_btn.invoke()
    assert not editor.settings.winfo_manager()
    ftp = Mock()
    ftp.pwd.return_value = "/reports"
    ftp.listdir.return_value = []
    app.ftp_service = ftp
    editor.connect_btn.invoke()
    app._ftp_jobs.get_nowait()()
    app._handle_event(app._ui_queue.get_nowait())
    ftp.cwd.assert_called_once_with("/reports")
    assert win.profile_picker.instate(["disabled"])
    editor.disconnect_btn.invoke()
    app._ftp_jobs.get_nowait()()
    app._handle_event(app._ui_queue.get_nowait())
    assert editor.host_entry.instate(["!disabled"])
    assert win.profile_picker.instate(["!disabled"])


def test_selection_direction_conflicts_and_history(desktop, tmp_path, monkeypatch):
    app = desktop
    win = app.window
    source = tmp_path / "report.txt"
    source.write_bytes(b"contents")
    win.local_browser.refresh()
    remote = RemoteEntry("report.txt", "/incoming/report.txt", False, 8)
    app._handle_event(UIEvent("connected", {"cwd": "/incoming", "entries": [remote]}))
    for button in (win.upload_btn, win.download_btn):
        assert button.instate(["disabled"])
    win.local_browser.tree.selection_set(str(source))
    win.remote_browser.tree.selection_set(remote.path)
    win.root.update()
    assert win.upload_btn.instate(["!disabled"])
    assert win.download_btn.instate(["!disabled"])
    decision = Mock(return_value=Mock(result=False))
    monkeypatch.setattr("ftplib_gui.app.ReplaceDialog", decision)
    win.upload_btn.invoke()
    win.download_btn.invoke()
    assert decision.call_count == 2
    assert not app.transfer_manager.jobs()
    decision.return_value.result = True
    win.upload_btn.invoke()
    win.download_btn.invoke()
    upload, download = app.transfer_manager.jobs()
    assert (upload.source, upload.destination) == (str(source), remote.path)
    assert (download.source, download.destination) == (remote.path, str(source))
    assert upload.replace_existing and download.replace_existing
    while not app._ui_queue.empty():
        app._handle_event(app._ui_queue.get_nowait())
    win.transfer_view.tree.selection_set(download.id)
    win.transfer_view._cancel_selected()
    app._handle_event(app._ui_queue.get_nowait())
    assert win.transfer_view.tree.set(download.id, "status") == "cancelled"
    win.transfer_view._retry_selected()
    assert len(app.transfer_manager.jobs()) == 3
    app.action_clear_completed()
    assert not win.transfer_view.tree.exists(download.id)


def test_local_browser_navigation_and_keyboard(desktop, tmp_path):
    win = desktop.window
    folder = tmp_path / "exports"
    folder.mkdir()
    (folder / ".hidden").touch()
    browser = win.local_browser
    browser.refresh()
    browser.tree.selection_set(str(folder))
    browser.tree.focus_force()
    win.root.update()
    browser.tree.event_generate("<Return>")
    assert browser.cwd == folder
    win.show_hidden_var.set(True)
    win._toggle_hidden()
    assert browser.tree.exists(str(folder / ".hidden"))
    browser.go_up()
    assert browser.cwd == tmp_path
    assert not win.show_log_var.get()
    win.show_log_var.set(True)
    win._toggle_log()
    win.log_panel.append("Transfer complete")
    assert "Transfer complete" in win.log_panel.text.get("1.0", "end")
    win.log_panel.clear()
    win.show_log_var.set(False)
    win._toggle_log()
    assert str(win.log_panel) not in win.main_paned.panes()


def test_local_server_account_to_client(desktop, tmp_path, monkeypatch):
    win = desktop.window
    tab = win.server_tab
    assert tab is not None
    win.notebook.select(tab)
    answers = iter(["studio", "demo-password"])
    monkeypatch.setattr("ftplib_gui.ui.server_tab.simpledialog.askstring", lambda *a, **k: next(answers))
    monkeypatch.setattr("ftplib_gui.ui.server_tab.filedialog.askdirectory", lambda **k: str(tmp_path))
    tab._add_user()
    tab.users_tree.selection_set("studio")
    tab._use_in_client()
    assert win.notebook.index("current") == 0
    editor = win.connection_bar
    assert editor.user_var.get() == "studio"
    assert editor.password_var.get() == "demo-password"
    backend = Mock()
    desktop.embedded_server = backend
    tab._click_start()
    config = backend.start.call_args.args[0]
    assert config.host == "127.0.0.1"
    assert Path(config.users[0].homedir) == tmp_path
    assert tab.start_btn.instate(["disabled"])
    desktop._handle_event(UIEvent("server_log", {"message": "Listening"}))
    assert "Listening" in tab.log_text.get("1.0", "end")
    tab._click_stop()
    backend.stop.assert_called_once()
    assert tab.start_btn.instate(["!disabled"])
    tab._remove_user()
    assert not tab.users_tree.get_children()


@pytest.mark.parametrize("side", ["local", "remote"])
def test_create_rename_and_delete_from_focused_browser(desktop, tmp_path, monkeypatch, side):
    app = desktop
    win = app.window
    ftp = Mock()
    app.ftp_service = ftp
    ftp.pwd.return_value = "/studio"
    ftp.listdir.return_value = []
    app._handle_event(UIEvent("connected", {"cwd": "/studio", "entries": []}))
    browser = win.remote_browser if side == "remote" else win.local_browser
    browser.tree.focus_force()
    win.root.update()
    names = iter(["incoming", "reviewed"])
    monkeypatch.setattr("ftplib_gui.app.simpledialog.askstring", lambda *a, **k: next(names))
    monkeypatch.setattr("ftplib_gui.app.messagebox.askyesno", lambda *a, **k: True)

    def reflect_remote(name=None):
        ftp.listdir.return_value = [RemoteEntry(name, f"/studio/{name}", True)] if name else []
        app._ftp_jobs.get_nowait()()
        app._handle_event(app._ui_queue.get_nowait())

    app.action_new_folder()
    if side == "remote":
        reflect_remote("incoming")
        ftp.mkdir.assert_called_once_with("/studio/incoming")
    else:
        assert (tmp_path / "incoming").is_dir()
    item = browser.tree.get_children()[0]
    browser.tree.selection_set(item)
    win.root.update()
    app.action_rename()
    if side == "remote":
        reflect_remote("reviewed")
        ftp.rename.assert_called_once_with("/studio/incoming", "/studio/reviewed")
    else:
        assert (tmp_path / "reviewed").is_dir()
    browser.tree.selection_set(browser.tree.get_children()[0])
    win.root.update()
    app.action_delete()
    if side == "remote":
        reflect_remote()
        ftp.rmdir.assert_called_once_with("/studio/reviewed")
    assert not browser.tree.get_children()


def test_server_navigation_and_errors(desktop, monkeypatch):
    app = desktop
    win = app.window
    app.ftp_service = Mock()
    app.ftp_service.pwd.return_value = "/albums"
    app.ftp_service.listdir.return_value = []
    folder = RemoteEntry("albums", "/albums", True)
    app._handle_event(UIEvent("connected", {"cwd": "/", "entries": [folder]}))
    remote = win.remote_browser
    remote.tree.selection_set(folder.path)
    remote.tree.focus_force()
    win.root.update()
    remote.tree.event_generate("<Return>")
    app._ftp_jobs.get_nowait()()
    app._handle_event(app._ui_queue.get_nowait())
    assert remote.cwd == "/albums"
    app.ftp_service.cwd.assert_called_once_with("/albums")
    app.ftp_service.cwd.side_effect = OSError("Access denied")
    error = Mock()
    monkeypatch.setattr("ftplib_gui.app.messagebox.showerror", error)
    remote.go_up()
    app._ftp_jobs.get_nowait()()
    app._handle_event(app._ui_queue.get_nowait())
    error.assert_called_once_with("Error", "Access denied")
    assert remote.cwd == "/albums"


def test_save_and_reopen_connection(desktop, monkeypatch):
    app = desktop
    editor = app.window.connection_bar
    monkeypatch.setattr(app.profile_store, "keyring_available", lambda: False)
    monkeypatch.setattr(app.profile_store, "_delete_password", lambda p: None)
    monkeypatch.setattr("ftplib_gui.app.simpledialog.askstring", lambda *a, **k: "Remote studio")
    editor.host_var.set("files.example.test")
    editor.port_var.set("2021")
    editor.password_var.set("session-only-value")
    app.action_save_profile()
    assert "session-only-value" not in app.profile_store.path.read_text(encoding="utf-8")
    app.action_new_connection()
    assert not editor.host_var.get()
    app.select_profile("Remote studio")
    assert (editor.host_var.get(), editor.port_var.get()) == ("files.example.test", "2021")
    assert not editor.password_var.get()


@pytest.mark.parametrize("label,expected", [("Replace", True), ("Skip", False)])
def test_overwrite_dialog_choice(desktop, label, expected):
    root = desktop.window.root

    def choose():
        dialog = next(w for w in root.winfo_children() if isinstance(w, ReplaceDialog))
        for frame in dialog.winfo_children():
            for widget in frame.winfo_children():
                if isinstance(widget, ttk.Button) and widget.cget("text") == label:
                    widget.invoke()
                    return
        pytest.fail(f"Missing {label} action")

    root.after(50, choose)
    assert bool(ReplaceDialog(root, "/demo/report.csv").result) is expected
