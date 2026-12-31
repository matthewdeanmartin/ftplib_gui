"""Top-level Tk window that composes all of the UI panels."""

from __future__ import annotations

import contextlib
import tkinter as tk
from tkinter import simpledialog, ttk
from typing import TYPE_CHECKING, Callable

from ftplib_gui.ui.connection_bar import ConnectionBar
from ftplib_gui.ui.file_browser import LocalBrowser, RemoteBrowser
from ftplib_gui.ui.log_panel import LogPanel
from ftplib_gui.ui.server_tab import ServerTab
from ftplib_gui.ui.transfer_queue import TransferQueueView

if TYPE_CHECKING:
    from ftplib_gui.app import AppController


class ReplaceDialog(simpledialog.Dialog):
    """Choose what to do with an existing transfer destination."""

    def __init__(self, parent: tk.Misc, destination: str) -> None:
        self.destination = destination
        super().__init__(parent, title="File already exists")

    def body(self, master: tk.Misc) -> None:
        ttk.Label(master, text="Replace the existing file?", style="Section.TLabel").pack(anchor="w")
        ttk.Label(master, text=self.destination, wraplength=450, padding=(0, 10)).pack(anchor="w")

    def buttonbox(self) -> None:
        buttons = ttk.Frame(self, padding=8)
        buttons.pack(fill="x")
        ttk.Button(buttons, text="Replace", command=self.ok).pack(side="right")
        skip = ttk.Button(buttons, text="Skip", command=self.cancel)
        skip.pack(side="right", padx=6)
        self.initial_focus = skip
        self.bind("<Escape>", self.cancel)

    def apply(self) -> None:
        self.result = True


class MainWindow:
    """Owns the root Tk window and forwards menu/keyboard actions to the controller."""

    def __init__(self, controller: AppController) -> None:
        self.controller = controller
        self.root = tk.Tk()
        self.root.title("FTPLib GUI")
        self.root.geometry("1120x720")
        self._style()

        self._build_menu()
        self._build_layout()
        self._bind_shortcuts()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------------
    def _style(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(".", background="#f2f5fa", foreground="#172c44", font="TkDefaultFont")
        style.configure(
            "TButton",
            padding=(9, 5),
            background="#ffffff",
            bordercolor="#bdcad8",
            lightcolor="#ffffff",
            darkcolor="#ffffff",
            relief="flat",
        )
        style.map("TButton", background=[("active", "#e2edf6")])
        style.configure("Accent.TButton", background="#145683", foreground="white")
        style.map(
            "Accent.TButton",
            background=[("disabled", "#dde4ec"), ("active", "#0b426a")],
            foreground=[("disabled", "#50627a")],
        )
        style.configure("Title.TLabel", background="#142e48", foreground="white", font=("Segoe UI", 17, "bold"))
        style.configure("Banner.TFrame", background="#142e48")
        style.configure("Banner.TLabel", background="#142e48", foreground="#c5d8e7")
        style.configure("Section.TLabel", font=("Segoe UI", 12, "bold"))
        style.configure("Field.TLabel", foreground="#435970", padding=(0, 0, 0, 3))
        style.configure("Treeview", rowheight=27, background="white", fieldbackground="white")
        style.configure("Treeview", bordercolor="#ccd6e0", lightcolor="white", darkcolor="white")
        style.configure(
            "Treeview.Heading",
            background="#e8eef5",
            foreground="#34516e",
            bordercolor="#d8e1eb",
            lightcolor="#e8eef5",
            darkcolor="#e8eef5",
            relief="flat",
            padding=(3, 5),
            font=("Segoe UI", 9, "bold"),
        )
        style.configure("TEntry", bordercolor="#afbecf", padding=4)
        style.configure("TCombobox", bordercolor="#afbecf", padding=3)
        style.configure("Big.TNotebook.Tab", background="#e0e7f0", bordercolor="#c3cfdd")
        style.map("Big.TNotebook.Tab", background=[("selected", "#ffffff")])
        style.map("Treeview", background=[("selected", "#185b88")], foreground=[("selected", "white")])

    def _build_menu(self) -> None:
        menubar = tk.Menu(self.root)

        file_menu = tk.Menu(menubar, tearoff=0)
        file_menu.add_command(label="New Connection", command=self.controller.action_new_connection)
        file_menu.add_command(label="Open Connection Profile…", command=self.controller.action_open_profile)
        file_menu.add_command(label="Save Current Profile…", command=self.controller.action_save_profile)
        file_menu.add_separator()
        file_menu.add_command(label="Disconnect", command=self.controller.action_disconnect)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self._on_close, accelerator="Ctrl+Q")
        menubar.add_cascade(label="File", menu=file_menu)

        edit_menu = tk.Menu(menubar, tearoff=0)
        edit_menu.add_command(label="Rename", command=self.controller.action_rename, accelerator="F2")
        edit_menu.add_command(label="Delete", command=self.controller.action_delete, accelerator="Del")
        edit_menu.add_command(label="New Folder", command=self.controller.action_new_folder)
        edit_menu.add_command(label="Refresh", command=self.controller.action_refresh, accelerator="F5")
        menubar.add_cascade(label="Edit", menu=edit_menu)

        transfer_menu = tk.Menu(menubar, tearoff=0)
        transfer_menu.add_command(label="Upload Selected", command=self.controller.action_upload, accelerator="Ctrl+U")
        transfer_menu.add_command(
            label="Download Selected", command=self.controller.action_download, accelerator="Ctrl+D"
        )
        transfer_menu.add_command(label="Cancel Selected Transfer", command=self.controller.action_cancel_transfer)
        transfer_menu.add_command(label="Clear Completed Transfers", command=self.controller.action_clear_completed)
        menubar.add_cascade(label="Transfer", menu=transfer_menu)

        view_menu = tk.Menu(menubar, tearoff=0)
        self.show_log_var = tk.BooleanVar(value=False)
        view_menu.add_checkbutton(
            label="Show Log Panel",
            variable=self.show_log_var,
            command=self._toggle_log,
        )
        self.show_hidden_var = tk.BooleanVar(value=False)
        view_menu.add_checkbutton(
            label="Show Hidden Files",
            variable=self.show_hidden_var,
            command=self._toggle_hidden,
        )
        view_menu.add_command(label="Refresh Local", command=self.controller.action_refresh_local)
        view_menu.add_command(label="Refresh Remote", command=self.controller.action_refresh_remote)
        menubar.add_cascade(label="View", menu=view_menu)

        help_menu = tk.Menu(menubar, tearoff=0)
        help_menu.add_command(label="About", command=self.controller.action_about)
        help_menu.add_command(label="Python ftplib Documentation", command=self.controller.action_open_docs)
        menubar.add_cascade(label="Help", menu=help_menu)

        self.root.config(menu=menubar)

    def _build_layout(self) -> None:
        # Status bar (packed first against the bottom so it stays visible
        # regardless of which tab is selected).
        self.status_var = tk.StringVar(value="Disconnected")
        status = ttk.Label(self.root, textvariable=self.status_var, relief="sunken", anchor="w")
        status.pack(fill="x", side="bottom")

        # Make the notebook tabs unmissable: bigger padding + bold label.
        style = ttk.Style(self.root)
        style.configure("Big.TNotebook.Tab", padding=(16, 6), font=("TkDefaultFont", 10, "bold"))

        # Notebook is now top-level; each tab owns its own widgets so the
        # Server tab gets the full window height.
        self.notebook = ttk.Notebook(self.root, style="Big.TNotebook")
        self.notebook.pack(fill="both", expand=True)

        # ---- Client tab --------------------------------------------------
        client_frame = ttk.Frame(self.notebook)
        self.notebook.add(client_frame, text="Client (FTP)")

        banner = ttk.Frame(client_frame, style="Banner.TFrame", padding=(16, 10))
        banner.pack(fill="x")
        ttk.Label(banner, text="File transfers", style="Title.TLabel").pack(side="left")
        self.profile_name = tk.StringVar()
        self.profile_picker = ttk.Combobox(
            banner, textvariable=self.profile_name, state="readonly", width=21, postcommand=self.refresh_profiles
        )
        self.profile_picker.pack(side="right")
        self.profile_picker.bind(
            "<<ComboboxSelected>>", lambda _e: self.controller.select_profile(self.profile_name.get())
        )
        ttk.Label(banner, text="Saved profile", style="Banner.TLabel").pack(side="right", padx=8)

        self.connection_bar = ConnectionBar(
            client_frame,
            on_connect=self.controller.connect,
            on_disconnect=self.controller.disconnect,
        )
        self.connection_bar.pack(fill="x", padx=12, pady=(5, 8))

        # Vertical split inside the Client tab: browsers | queue | log.
        self.main_paned = ttk.PanedWindow(client_frame, orient="vertical")
        self.main_paned.pack(fill="both", expand=True)

        browsers_frame = ttk.Frame(self.main_paned)
        browsers_paned = ttk.PanedWindow(browsers_frame, orient="horizontal")
        browsers_paned.pack(fill="both", expand=True)

        local = ttk.Frame(browsers_paned, padding=(8, 4))
        remote = ttk.Frame(browsers_paned, padding=(8, 4))
        self.upload_btn = self._pane_header(local, "This computer", "Upload to server →", self.controller.action_upload)
        self.download_btn = self._pane_header(
            remote, "Remote server", "← Download to computer", self.controller.action_download
        )
        self.local_browser = LocalBrowser(
            local,
            service=self.controller.local_service,
            on_selection_change=self.controller.on_local_selection,
        )
        self.remote_browser = RemoteBrowser(
            remote,
            on_navigate=self.controller.navigate_remote,
            on_refresh=self.controller.action_refresh_remote,
            on_selection_change=self.controller.on_remote_selection,
        )
        self.local_browser.pack(fill="both", expand=True)
        self.remote_browser.pack(fill="both", expand=True)
        browsers_paned.add(local, weight=1)
        browsers_paned.add(remote, weight=1)
        self.main_paned.add(browsers_frame, weight=4)

        self.transfer_view = TransferQueueView(
            self.main_paned,
            on_cancel=self.controller.cancel_transfer,
            on_retry=self.controller.retry_transfer,
            on_clear_completed=self.controller.action_clear_completed,
        )
        self.main_paned.add(self.transfer_view, weight=2)

        self.log_panel = LogPanel(self.main_paned)

        # ---- Server tab --------------------------------------------------
        self.server_tab: ServerTab | None = None
        if self.controller.server_available:
            self.server_tab = ServerTab(
                self.notebook,
                on_start=self.controller.action_start_server,
                on_stop=self.controller.action_stop_server,
                on_use_in_client=self.controller.action_use_server_user_in_client,
            )
            self.notebook.add(self.server_tab, text="Local Server")

    def refresh_profiles(self) -> None:
        """Load current profile names when opening the picker."""
        self.profile_picker.configure(values=[p.name for p in self.controller.profile_store.load()])

    @staticmethod
    def _pane_header(parent: ttk.Frame, title: str, label: str, action: Callable[[], None]) -> ttk.Button:
        row = ttk.Frame(parent, padding=(2, 4))
        row.pack(fill="x")
        ttk.Label(row, text=title, style="Section.TLabel").pack(side="left")
        button = ttk.Button(row, text=label, command=action, style="Accent.TButton", state="disabled")
        button.pack(side="right")
        return button

    def _bind_shortcuts(self) -> None:
        self.root.bind("<F5>", lambda _e: self.controller.action_refresh())
        self.root.bind("<F2>", lambda _e: self.controller.action_rename())
        self.root.bind("<Delete>", lambda _e: self.controller.action_delete())
        self.root.bind("<Control-u>", lambda _e: self.controller.action_upload())
        self.root.bind("<Control-d>", lambda _e: self.controller.action_download())
        self.root.bind("<Control-l>", lambda _e: self.local_browser.path_entry.focus_set())
        self.root.bind("<Control-r>", lambda _e: self.remote_browser.path_entry.focus_set())
        self.root.bind("<Control-q>", lambda _e: self._on_close())

    # ------------------------------------------------------------------
    def _on_close(self) -> None:
        self.controller.shutdown()
        self.root.destroy()

    def _toggle_log(self) -> None:
        if self.show_log_var.get():
            with contextlib.suppress(tk.TclError):
                self.main_paned.add(self.log_panel, weight=1)
        else:
            with contextlib.suppress(tk.TclError):
                self.main_paned.forget(self.log_panel)

    def _toggle_hidden(self) -> None:
        self.local_browser.set_show_hidden(self.show_hidden_var.get())

    # ------------------------------------------------------------------
    def set_status(self, message: str) -> None:
        """Update the status bar text."""
        self.status_var.set(message)

    def show_client_tab(self) -> None:
        """Bring the Client tab to the front."""
        self.notebook.select(0)  # type: ignore[no-untyped-call]
