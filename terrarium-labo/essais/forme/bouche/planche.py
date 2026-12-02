import sys,os
from PIL import Image, ImageDraw
d,out=sys.argv[1],sys.argv[2]; pr=['repos','aa','O','mm','ee','sourire']; who=['michael','onyx','lewis']
crop=(70,290,470,590)
tiles=[[Image.open(f'{d}/{w}-{p}.png').convert('RGB').crop(crop) for p in pr] for w in who]
tw,th=tiles[0][0].size; S=Image.new('RGB',(tw*6,th*3))
for i,r in enumerate(tiles):
    for j,t in enumerate(r):
        S.paste(t,(j*tw,i*th)); ImageDraw.Draw(S).text((j*tw+4,i*th+4),pr[j],fill=(255,255,0))
S.save(out)
