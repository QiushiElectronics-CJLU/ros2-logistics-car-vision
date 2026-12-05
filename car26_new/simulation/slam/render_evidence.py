# Purpose: render recorded estimated occupancy grids as viewable PNGs without substituting simulator geometry.
import json
from pathlib import Path
import sys
import numpy as np
from PIL import Image


def main():
    """Read one recorded map JSON supplied as argv[1], convert occupancy to grayscale and save an adjacent map.png."""
    path = Path(sys.argv[1])
    grid = json.loads(path.read_text())
    values = np.asarray(grid['data'], dtype=float).reshape(grid['height'], grid['width'])
    pixels = np.where(values < 0, 160, 255 - values * 2.55).clip(0, 255).astype('uint8')
    image = Image.fromarray(np.flipud(pixels))
    scale = max(1, min(8, 700 // max(image.size)))
    image.resize((image.width * scale, image.height * scale), Image.Resampling.NEAREST).save(path.with_suffix('.png'))


if __name__ == '__main__':
    main()
