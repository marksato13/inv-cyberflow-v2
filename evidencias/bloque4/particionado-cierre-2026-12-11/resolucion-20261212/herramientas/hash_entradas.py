from pathlib import Path
import gzip,json,hashlib,sys
root=Path(sys.argv[1])
files={'extremo':root/'extremo.pcap.gz','sensor':next(p for p in root.rglob('live-19700101000000.pcap.gz'))}
out={}
for name,p in files.items():
 h=hashlib.sha256();n=0
 with gzip.open(p,'rb') as f:
  for b in iter(lambda:f.read(4*1024**2),b''):h.update(b);n+=len(b)
 out[name]=dict(sha256_descomprimido=h.hexdigest(),bytes_descomprimidos=n)
print(json.dumps(out))
