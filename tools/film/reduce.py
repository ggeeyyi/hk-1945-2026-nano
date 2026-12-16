from PIL import Image
from pathlib import Path
import sys
for d in sys.argv[1:]:
    for img in Path('data/internal-comparisons/stage2',d).glob('??-*.jpg'):
        a=Image.open(img);a.thumbnail((820,820),Image.Resampling.LANCZOS);a.save(img.with_name('sm-'+img.name),quality=87)
