from pathlib import Path
import imageio_ffmpeg
from PIL import Image,ImageStat,ImageChops
import subprocess
ff=imageio_ffmpeg.get_ffmpeg_exe()
for name,i in [('peak',3370),('saikung',90),('tst',7660)]:
    path=Path('stage2/clips')
    original=Image.open(path/name/f'{i:04}.png').convert('RGB')
    ref=original.resize((96,54),Image.Resampling.BOX).convert('L',(.2126,.7152,.0722,0.))
    video=next(path.glob('.'+name+'.*.mp4'),path/(name+'.mp4'))
    base='scale=96:54:flags=area:in_range=tv:out_range=full'
    def examine(im):
        d=ImageStat.Stat(ImageChops.difference(ref,im))
        return (round(ImageStat.Stat(im).mean[0],3),round(d.mean[0],3),d.extrema[0])
    print(name,examine(ref),ImageStat.Stat(original).mean)
    for vf in (base+',format=gray','extractplanes=y,scale=96:54:flags=area:in_range=full:out_range=full,format=gray','scale=96:54:flags=area:in_color_matrix=bt709:in_range=tv:out_range=full,format=rgb24','extractplanes=y'):
        data=subprocess.check_output([ff,'-v','error','-threads','2','-i',str(video),'-filter_threads','1','-vf',vf,'-frames:v','1','-threads','1','-f','rawvideo','-'])
        if 'rgb' in vf:
            obs=Image.frombytes('RGB',(96,54),data).convert('L',(.2126,.7152,.0722,0.))
        else:
            obs=Image.frombytes('L',original.size if vf=='extractplanes=y' else (96,54),data).resize((96,54),Image.Resampling.BOX)
            if 'extractplanes' in vf:obs=obs.point(lambda x:(x-16)*255/219)
        print(vf,examine(obs))
