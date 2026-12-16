import argparse, os, subprocess
from pathlib import Path
import imageio_ffmpeg


def encode(exe, a, dest):
    # A gap in the sequence can otherwise end the video without an FFmpeg error.
    for i in range(a.start, a.end + 1):
        if not (frame := a.directory / f'{i:04}.png').is_file():
            raise FileNotFoundError(frame)

    subprocess.run([
        exe, *f'-nostdin -y -hide_banner -loglevel error -xerror -threads 3 -framerate 60 '
             f'-start_number {a.start} -start_number_range 1 -i'.split(),
        str(a.directory / '%04d.png'),
        *f'-map 0:v:0 -an -frames:v {a.end - a.start + 1} -fps_mode passthrough -filter_threads 2 '
         '-vf scale=in_range=full:out_range=tv:out_color_matrix=bt709,format=yuv420p,'
         'setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709 '
         '-c:v libx264 -qp 0 -preset fast -threads 6 '
         '-x264-params colorprim=bt709:transfer=bt709:colormatrix=bt709 '
         '-video_track_timescale 60000 -movflags +faststart'.split(),
        str(dest)
    ], check=True, stdin=subprocess.DEVNULL)


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('directory', type=Path)
    p.add_argument('--out', type=Path, required=True)
    p.add_argument('--mode', choices=['hd'], required=True)
    p.add_argument('--review', action='store_true', required=True)
    p.add_argument('--start', type=int, default=1)
    p.add_argument('--end', type=int, default=8160)
    a = p.parse_args()
    if not 1 <= a.start <= a.end <= 8160 or a.out.suffix != '.mp4':
        p.error('invalid arguments')
    root = Path(__file__).resolve().parent
    if not all(path.resolve().is_relative_to(root) for path in (a.directory, a.out)):
        p.error('use project paths')
    a.out.parent.mkdir(parents=True, exist_ok=True)
    tmp = a.out.with_name(f'.{a.out.stem}.{os.getpid()}.mp4')
    encode(imageio_ffmpeg.get_ffmpeg_exe(), a, tmp)
    tmp.replace(a.out)
