import hashlib,json,os,socket,struct,time
from pathlib import Path
out=Path('/home/gadmin/respaldos-cyberflow/b4-firma-dc1-20261202')
out.mkdir(mode=0o700,parents=True,exist_ok=True)
os.chmod(out,0o700)
now=time.time_ns();sec,ns=divmod(now,1_000_000_000)
p=bytearray(68);p[0]=0x1b;p[40:48]=struct.pack('!II',sec+2208988800,(ns<<32)//1_000_000_000);p[48:52]=struct.pack('<I',1000)
with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as s:
 s.settimeout(3);s.sendto(p,('10.10.10.20',123));r,src=s.recvfrom(512)
for name,data in (('request.bin',bytes(p)),('response.bin',r)):
 f=out/name
 with f.open('xb') as h:h.write(data)
 os.chmod(f,0o600)
print(json.dumps({'utc':time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()),'origen':src[0],'request_len':len(p),'response_len':len(r),'request_sha256':hashlib.sha256(p).hexdigest(),'response_sha256':hashlib.sha256(r).hexdigest(),'originate_igual':len(r)>=32 and r[24:32]==p[40:48],'modo':r[0]&7 if r else None,'keyid_respuesta':struct.unpack('<I',r[48:52])[0] if len(r)>=52 else None,'checksum_no_cero':len(r)>=68 and any(r[52:68])},sort_keys=True))
