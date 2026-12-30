#!/bin/sh
# Rebuilds assets/spring, assets/summer and assets/autumn from the 3D scenes. Takes about an hour.
#   pip install bpy scipy pillow numpy     (bpy is Blender as a Python package)
#   sh tools/season-art/run.sh
set -e
cd "$(dirname "$0")"
mkdir -p tex tex2 pass pass2 out
python3 textures.py
python3 textures2.py
for scene in spring_blossom summer_sunflower autumn_harvest; do
  for part in mid near far; do python3 art.py $scene 1 32 $part; done      # falling leaves and petals
  for part in top fill; do SS=2 python3 bars.py $scene 1 96 $part; done    # the bar, at double size
done
python3 layers.py ../..
cd ../.. && python3 tools/build_site_assets.py && python3 tools/build_social_image.py
