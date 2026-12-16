"""Make local reference thumbnails only. Executed from the project root."""
import hashlib
from pathlib import Path
from urllib.parse import quote
import subprocess
from PIL import Image, ImageOps

FILES = {
    '2025': "Tai_O_fisherman's_village.jpg",    # Marym1718, CC BY-SA 4.0
    '2024': 'Tai_O_2024.jpg',                    # Flexagoon, CC BY 4.0
    '2022a': 'Tai_O_stilt_houses_05-06-2022.jpg',# LN9267, CC BY-SA 4.0
    '2022b': 'Tai_O_Stilt_Houses_22-06-2022.jpg',# LN9267, CC BY-SA 4.0
}
D = Path('data/taio')
D.mkdir(exist_ok=True,parents=True)
for key, file in FILES.items():
    if (D/f'{key}.jpg').exists():
        continue
    h = hashlib.md5(file.encode()).hexdigest()
    link = f'https://upload.wikimedia.org/wikipedia/commons/thumb/{h[0]}/{h[:2]}/{quote(file)}/960px-{quote(file)}'
    tmp = D/f'{key}-960.jpg'
    if not tmp.exists():
        subprocess.run(['curl','--fail','--retry','2','-A','TaiOStudy/1.0 (research)',
                        '-sSL','--max-time','30',link,'-o',str(tmp)],check=True)
    im = ImageOps.exif_transpose(Image.open(tmp))
    im.thumbnail((720,720), Image.Resampling.LANCZOS)
    im.convert('RGB').save(D/f'{key}.jpg',quality=91)
    tmp.unlink()
