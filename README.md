# FTPLib GUI

[![PyPI version](https://badge.fury.io/py/ftplib_gui.svg)](https://badge.fury.io/py/ftplib_gui)
[![Build and Test](https://github.com/matthewdeanmartin/ftplib_gui/actions/workflows/build.yml/badge.svg)](https://github.com/matthewdeanmartin/ftplib_gui/actions/workflows/build.yml)

FTPLib GUI is a desktop FTP and FTPS client built on Python's standard-library `ftplib`, with a Tkinter interface for
browsing local and remote files, queuing uploads and downloads, saving reusable connection profiles, and launching an
optional embedded test server while you work.

## Installation

```bash
pipx install ftplib_gui
```

Or with pip:

```bash
pip install ftplib_gui
```

Install the optional update-checking integration too:

```bash
pip install "ftplib_gui[all]"
```

Or with `pipx`:

```bash
pipx install "ftplib_gui[all]"
```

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
