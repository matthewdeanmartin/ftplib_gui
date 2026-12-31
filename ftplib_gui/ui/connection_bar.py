"""Top-of-window connection toolbar."""

from __future__ import annotations

import tkinter as tk
from dataclasses import replace
from tkinter import messagebox, ttk
from typing import Callable

from ftplib_gui.models import ConnectionProfile


class ConnectionBar(ttk.Frame):  # pylint: disable=too-many-ancestors
    """Toolbar holding host/port/credentials and connect/disconnect buttons."""

    def __init__(
        self,
        master: tk.Misc,
        on_connect: Callable[[ConnectionProfile], None],
        on_disconnect: Callable[[], None],
    ) -> None:
        super().__init__(master, padding=4)
        self._on_connect = on_connect
        self._on_disconnect = on_disconnect

        self.host_var = tk.StringVar()
        self.port_var = tk.StringVar(value="21")
        self.user_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.protocol_var = tk.StringVar(value="ftp")
        self.passive_var = tk.BooleanVar(value=True)
        self.anonymous_var = tk.BooleanVar(value=False)
        self.verify_tls_var = tk.BooleanVar(value=True)

        self._connected = False
        self._profile: ConnectionProfile | None = None
        self._build()
        self.anonymous_var.trace_add("write", self._sync_controls)
        self.protocol_var.trace_add("write", self._sync_controls)
        self.set_connected(False)

    # ------------------------------------------------------------------
    def _build(self) -> None:
        self.columnconfigure(0, weight=1)
        form = ttk.Frame(self)
        form.grid(row=0, column=0, sticky="ew")
        for column, label, variable, width in (
            (0, "Server address", self.host_var, 25),
            (1, "Username", self.user_var, 14),
            (2, "Password", self.password_var, 14),
        ):
            form.columnconfigure(column, weight=2 if column == 0 else 1)
            ttk.Label(form, text=label, style="Field.TLabel").grid(row=0, column=column, sticky="w")
            entry = ttk.Entry(form, textvariable=variable, width=width, show="*" if column == 2 else "")
            entry.grid(row=1, column=column, sticky="ew", padx=(0, 8))
            if column == 0:
                self.host_entry = entry
            elif column == 1:
                self.user_entry = entry
            else:
                self.password_entry = entry

        self.connect_btn = ttk.Button(form, text="Connect", style="Accent.TButton", command=self._click_connect)
        self.connect_btn.grid(row=1, column=3)
        self.disconnect_btn = ttk.Button(form, text="Disconnect", command=self._on_disconnect)
        self.disconnect_btn.grid(row=1, column=3)
        self.settings_btn = ttk.Button(form, text="Settings ▾", command=self.toggle_settings)
        self.settings_btn.grid(row=1, column=4, padx=(6, 0))
        self.settings = ttk.Frame(self, padding=(0, 8, 0, 0))
        self.settings.grid(row=1, column=0, sticky="ew")
        ttk.Label(self.settings, text="Port").pack(side="left")
        self.port_entry = ttk.Entry(self.settings, textvariable=self.port_var, width=6)
        self.port_entry.pack(side="left", padx=(4, 12))
        ttk.Label(self.settings, text="Protocol").pack(side="left")
        self.protocol_combo = ttk.Combobox(
            self.settings, textvariable=self.protocol_var, values=("ftp", "ftps"), width=6, state="readonly"
        )
        self.protocol_combo.pack(side="left", padx=(4, 12))
        self.passive_check = ttk.Checkbutton(self.settings, text="Passive mode", variable=self.passive_var)
        self.anonymous_check = ttk.Checkbutton(self.settings, text="Anonymous", variable=self.anonymous_var)
        self.verify_check = ttk.Checkbutton(self.settings, text="Verify TLS", variable=self.verify_tls_var)
        for check in (self.passive_check, self.anonymous_check, self.verify_check):
            check.pack(side="left", padx=4)
        self.settings.grid_remove()

    def toggle_settings(self) -> None:
        """Expand or collapse the secondary connection options."""
        if self.settings.winfo_manager():
            self.settings.grid_remove()
            self.settings_btn.configure(text="Settings ▾")
        else:
            self.settings.grid()
            self.settings_btn.configure(text="Settings ▴")

    def _sync_controls(self, *_: object) -> None:
        editable = not self._connected
        for entry in (self.user_entry, self.password_entry):
            entry.state(["!disabled"] if editable and not self.anonymous_var.get() else ["disabled"])
        self.verify_check.state(["!disabled"] if editable and self.protocol_var.get() == "ftps" else ["disabled"])

    def _click_connect(self) -> None:
        profile = self.get_profile()
        if profile is None:
            messagebox.showerror("Connect", "Enter a server address and a port between 1 and 65535.", parent=self)
            return
        self._on_connect(profile)

    def set_connected(self, connected: bool) -> None:
        """Lock connection settings while a session is active."""
        self._connected = connected
        for widget in (self.host_entry, self.port_entry, self.protocol_combo, self.passive_check, self.anonymous_check):
            widget.state(["disabled"] if connected else ["!disabled"])
        self._sync_controls()
        if connected:
            self.connect_btn.grid_remove()
            self.disconnect_btn.grid()
        else:
            self.disconnect_btn.grid_remove()
            self.connect_btn.grid()

    def populate(self, profile: ConnectionProfile) -> None:
        """Pre-fill the toolbar with values from a saved profile."""
        self._profile = profile
        self.host_var.set(profile.host)
        self.port_var.set(str(profile.port))
        self.user_var.set(profile.username)
        self.password_var.set(profile.password)
        self.protocol_var.set(profile.protocol)
        self.passive_var.set(profile.passive)
        self.anonymous_var.set(profile.anonymous)
        self.verify_tls_var.set(profile.verify_tls)

    def get_profile(self) -> ConnectionProfile | None:
        """Return the profile currently shown in the toolbar."""
        if not self.host_var.get():
            return None
        try:
            port = int(self.port_var.get() or "21")
        except ValueError:
            return None
        if not 1 <= port <= 65535:
            return None
        return replace(
            self._profile or ConnectionProfile(name=self.host_var.get(), host=self.host_var.get()),
            host=self.host_var.get(),
            port=port,
            protocol=self.protocol_var.get(),
            username=self.user_var.get(),
            password=self.password_var.get(),
            anonymous=self.anonymous_var.get(),
            passive=self.passive_var.get(),
            verify_tls=self.verify_tls_var.get(),
        )
