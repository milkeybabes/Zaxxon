"""Zaxxon in Python: python play.py [path to your zaxxon.zip]   (--help shows the options)"""
import sys

try:
    import numpy, pygame                             # noqa: E401,F401
except ImportError as e:
    sys.exit(f'{e}\n\nInstall what the game needs with:  python -m pip install -r requirements.txt')

from zaxxon.app import main

if __name__ == '__main__':
    sys.exit(main())
