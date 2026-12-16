"""Render one or more absolute frame ranges via Blender's Python interpreter."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'tools/film'),str(ROOT/'tools'),str(ROOT)]
from engine import main
if __name__=='__main__':main()
