import sys
from PIL import Image
d,p=sys.argv[1],sys.argv[2]
ims=[Image.open(f'{d}/{p}_{n}.png').convert('RGB') for n in ['Map','Watchlist_Solid','Watchlist_Spec','ETFs']]
w,h=ims[0].size; out=Image.new('RGB',(w*2,h*2))
for i,im in enumerate(ims): out.paste(im,((i%2)*w,(i//2)*h))
out.resize((w,h)).save('/tmp/claude-0/-home-claude/add6622a-07f4-5e23-aa0e-fc6bbea40ffc/scratchpad/sheet.png')
