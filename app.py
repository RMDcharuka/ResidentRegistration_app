#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Official Residence Management System — application entry point.

Run with:
    python app.py

Requires only Python 3.8+ (Tkinter and SQLite are in the standard library).
The SQLite database (residence_db.sqlite) and generated reports are stored
next to this file (or next to the packaged .exe).
"""

import logging
import sys

from residence_app.application import ResidenceApp
from residence_app.config import database_path, log_path, reports_dir


def configure_logging():
    logger = logging.getLogger("residence_app")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if logger.handlers:
        return logger
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(message)s")
    try:
        handler = logging.FileHandler(str(log_path()), encoding="utf-8")
    except OSError:
        handler = logging.StreamHandler()
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    return logger


def main():
    logger = configure_logging()
    try:
        import tkinter as tk
    except Exception as exc:  # pragma: no cover - depends on Python build
        logger.exception("Tkinter is not available")
        sys.stderr.write("Tkinter is required to run this application: {}\n".format(exc))
        return 1

    try:
        root = tk.Tk()
    except Exception as exc:  # pragma: no cover - depends on desktop session
        logger.exception("Could not create the Tk root window")
        sys.stderr.write("Could not open a display for the application: {}\n".format(exc))
        return 1

    root.withdraw()
    app = ResidenceApp(
        root, db_path=database_path(), reports_dir=reports_dir(), logger=logger,
    )
    app.start()
    root.mainloop()
    return 0


if __name__ == "__main__":
    sys.exit(main())
