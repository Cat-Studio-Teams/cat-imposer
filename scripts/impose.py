#!/usr/bin/env python3
"""Chạy công cụ bình bản imposer."""

import sys

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, 'reconfigure'):
        stream.reconfigure(errors='backslashreplace')

from core.app import main


if __name__ == '__main__':
    main()
