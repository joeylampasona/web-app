import sys
p=sys.argv[1]; s=open(p).read(); pairs=sys.argv[2:]
for a,b in zip(pairs[::2],pairs[1::2]):
    assert a in s, a; s=s.replace(a,b)
if 'NOTE_PRICES' not in s: s+='\nNOTE_PRICES = "Prices: Tue Dec 8 close."\n'
open(p,'w').write(s)
