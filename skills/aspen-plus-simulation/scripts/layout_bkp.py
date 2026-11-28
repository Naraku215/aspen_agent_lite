"""Give a .bkp a readable flowsheet layout by opening it visibly once.

Aspen has no auto-arrange command, but the GUI generates a default layout
(2.5-unit grid, main line horizontal, branches offset by rows) when a model
without graphics is first shown.  That layout is written to the .bkp on save.

    python layout_bkp.py model.bkp            # -> model_layout.bkp
    python layout_bkp.py model.bkp --in-place # overwrite model.bkp

Use a work copy: the source is opened read-only, but --in-place replaces it.
"""
import argparse
import os
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from aspen_com import Aspen


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('model', help='.bkp to lay out')
    ap.add_argument('--out', help='output .bkp (default <stem>_layout.bkp)')
    ap.add_argument('--in-place', action='store_true', help='overwrite the input file')
    ap.add_argument('--wait', type=float, default=8, help='seconds to let the GUI settle')
    args = ap.parse_args()

    src = os.path.abspath(args.model)
    stem = os.path.splitext(src)[0]
    out = src if args.in_place else os.path.abspath(args.out or stem + '_layout.bkp')
    if out == src and not args.in_place:
        raise SystemExit('refusing to overwrite the source; pass --in-place or --out')

    work = tempfile.mkdtemp(prefix='aspen_layout_')
    old = os.getcwd()
    try:
        os.chdir(work)
        with Aspen(src, visible=True) as doc:
            time.sleep(args.wait)
            doc.save_as(out)
    finally:
        os.chdir(old)
        shutil.rmtree(work, ignore_errors=True)
    print(out)
    return 0


if __name__ == '__main__':
    sys.exit(main())