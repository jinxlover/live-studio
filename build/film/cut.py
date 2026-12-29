"""Cuts the shots together, with what the workers say, the end card and the tune: python film/cut.py [out.mp4]      (in build/, after film/all.sh and chirp)
Every shot heads for one worker, and the only words are ones that were really said in the hall."""
import os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
W, H, X, S = 1920, 1080, .5, "out_film/"
SHOTS = [("a_meet", 12), ("b_bay", 6.5), ("e_office", 10), ("f_break", 6), ("g_loft", 6.5), ("h_table", 8)]
SAYS = {}      # "shot": (from, to, who, colour, their words): only for words that were really said and that the shot itself does not show
END = 4.6
def font(size, name="SemiBold"):
    f = ImageFont.truetype("C:/Windows/Fonts/bahnschrift.ttf", size); f.set_variation_by_name(name); return f
def says(who, colour, text, out):
    im = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(im); a, b = font(34), font(34, "SemiLight"); g = 16; w = d.textlength(who, a) + g + d.textlength(text, b); x, y = (W - w) / 2, 958
    d.rounded_rectangle((x - 26, y - 16, x + w + 26, y + 52), 12, fill=(16, 19, 23, 222)); d.text((x, y), who, colour, a); d.text((x + d.textlength(who, a) + g, y), text, "#F4EFE6", b); im.save(out)
def card(out):
    im = Image.new("RGB", (W, H), "#101317"); d = ImageDraw.Draw(im); d.rectangle((410, 402, 416, 650), "#E8833A")
    d.text((456, 386), "Live Studio", "#F4EFE6", font(132, "Bold")); d.text((460, 546), "Every person at a desk is a real Claude session.", "#B9B3A8", font(40, "Regular")); d.text((460, 602), "Shown here with a sample crew.", "#7E7A73", font(32, "Regular")); im.save(out)
def main(out):
    ins, f, n = [], [], 0
    for i, (s, _) in enumerate(SHOTS): ins += ["-i", S + s + ".mp4"]; f.append(f"[{i}:v]scale={W}:{H},setsar=1,fps=30,settb=AVTB,format=yuv420p[r{i}]"); n += 1
    card(S + "end.png"); ins += ["-loop", "1", "-framerate", "30", "-t", str(END), "-i", S + "end.png"]; e = n; n += 1; f.append(f"[{e}:v]fps=30,settb=AVTB,setsar=1,format=yuv420p[v{e}]")
    for i, (s, sec) in enumerate(SHOTS):
        if s not in SAYS: f.append(f"[r{i}]null[v{i}]"); continue
        a, b, who, colour, text = SAYS[s]; says(who, colour, text, S + s + ".png"); ins += ["-loop", "1", "-framerate", "30", "-t", str(sec), "-i", S + s + ".png"]
        f.append(f"[{n}:v]format=rgba,fade=in:st={a:.2f}:d=0.25:alpha=1,fade=out:st={b:.2f}:d=0.25:alpha=1[t{i}];[r{i}][t{i}]overlay=eof_action=pass,format=yuv420p[v{i}]"); n += 1
    at, last = 0, "v0"
    for i in range(1, len(SHOTS) + 1): at += SHOTS[i - 1][1] - X; f.append(f"[{last}][v{i}]xfade=transition=fade:duration={X}:offset={at:.2f}[x{i}]"); last = f"x{i}"
    total = at + END; ins += ["-i", "film/music/out/music/film.wav"]; f.append(f"[{last}]fade=in:d=0.6,fade=out:st={total - .7:.2f}:d=0.7[v]"); f.append(f"[{n}:a]atrim=0:{total:.2f},volume=1.5,afade=in:d=0.4,afade=out:st={total - 2.2:.2f}:d=2.2[a]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *ins, "-filter_complex", ";".join(f), "-map", "[v]", "-map", "[a]", "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "slow", "-crf", os.environ.get("CRF", "21"), "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "-map_metadata", "-1", out], check=True, stdin=subprocess.DEVNULL)
    print(out, f"{total:.1f} s, {os.path.getsize(out) / 1e6:.1f} MB")
main(sys.argv[1] if len(sys.argv) > 1 else S + "live-studio.mp4")
