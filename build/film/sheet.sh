# A sheet of five moments from each shot: bash film/sheet.sh a_meet b_bay ...      out_film/sh/sheet.jpg
mkdir -p out_film/sh; for n in $*; do d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 out_film/$n.mp4 </dev/null); ffmpeg -y -loglevel error -i out_film/$n.mp4 -vf "fps=5/$d,scale=382:-1,tile=5x1:padding=4" -frames:v 1 out_film/sh/$n.jpg </dev/null; done
python - $* <<'P'
import sys
from PIL import Image
L = [Image.open(f'out_film/sh/{n}.jpg') for n in sys.argv[1:]]; S = Image.new('RGB', (1926, len(L) * 219))
for i, im in enumerate(L): S.paste(im, (0, i * 219))
S.save('out_film/sh/sheet.jpg', quality=90)
P
