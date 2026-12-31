# FTPLib GUI

[![PyPI version](https://badge.fury.io/py/ftplib_gui.svg)](https://badge.fury.io/py/ftplib_gui)
[![Build and Test](https://github.com/matthewdeanmartin/ftplib_gui/actions/workflows/build.yml/badge.svg)](https://github.com/matthewdeanmartin/ftplib_gui/actions/workflows/build.yml)

FTPLib GUI is a desktop FTP and FTPS client built on Python's standard-library `ftplib`, with a Tkinter interface for
browsing local and remote files, queuing uploads and downloads, saving reusable connection profiles, and launching an
optional embedded test server while you work (the server needs the `pyftpdlib` extra).

![FTPLib GUI connected to a studio archive, with local and remote files side by side and completed upload and download jobs in the transfer queue.](https://raw.githubusercontent.com/matthewdeanmartin/ftplib_gui/main/docs/images/file-transfers.png)

Choose a saved profile or enter a server address. Select files under **This computer** to upload them, or under **Remote server** to download them. The queue shows the destination and progress of each transfer. When a filename already exists, choose **Skip** or **Replace**. Downloads replace the destination only after the entire file arrives.

## Installation

```bash
pipx install ftplib_gui
```

Or with pip:

```bash
pip install ftplib_gui
```

### Run from a git clone, without installing

This needs only Python and tkinter: no pip, no virtual environment and no access to PyPI.

```bash
git clone https://github.com/matthewdeanmartin/ftplib_gui.git
cd ftplib_gui
python -m ftplib_gui gui
```

No git? Use **Code > Download ZIP** on GitHub, unzip it, and run the last command in that folder.

### Optional extras

Extras are never installed unless you name them. Pick one, or use `all`:

```bash
pipx install "ftplib_gui[all]"
```

| Extra | Adds | Without it |
| --- | --- | --- |
| `keyring` | Saves profile passwords in the operating system's keyring | Passwords are not saved |
| `pyftpdlib` | The embedded test server | No test server |
| `python-ftp-server` | A second server for the integration tests | The app is the same |
| `all` | All of the above, and the update check | No update check |

## Usage

```bash
ftplib_gui --help
ftplib_gui gui --host ftp.example.com --user alice
ftplib_gui paths
ftplib_gui profiles
```

If installed with `ftplib_gui[all]`, the app also enables:

```bash
ftplib_gui upgrade
ftplib_gui check-updates
```

Without that optional extra, the GUI still runs normally and quietly skips update-check integration.

## Contributing

See [CONTRIBUTING.md](https://github.com/matthewdeanmartin/ftplib_gui/blob/main/docs/extending/CONTRIBUTING.md).

## License

MIT — see [LICENSE](https://github.com/matthewdeanmartin/ftplib_gui/blob/main/LICENSE).

## Changelog

See [CHANGELOG.md](https://github.com/matthewdeanmartin/ftplib_gui/blob/main/CHANGELOG.md).

## Project Links

- [Homepage](https://matthewdeanmartin.github.io/ftplib_gui/)
- [GitHub](https://github.com/matthewdeanmartin/ftplib_gui)
- [PyPI](https://pypi.org/project/ftplib-gui/)
- [Documentation source](https://github.com/matthewdeanmartin/ftplib_gui/tree/main/docs)
- [Bug Tracker](https://github.com/matthewdeanmartin/ftplib_gui/issues)
- [Change Log](https://github.com/matthewdeanmartin/ftplib_gui/blob/main/CHANGELOG.md)
