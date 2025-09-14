import sys
import os

from config import HOSTING_USER, HOSTING_VENV

INTERP = os.path.expanduser(f"/var/www/{HOSTING_USER}/data/{HOSTING_VENV}/bin/python")
if sys.executable != INTERP:
   os.execl(INTERP, INTERP, *sys.argv)

sys.path.append(os.getcwd())

from app import application