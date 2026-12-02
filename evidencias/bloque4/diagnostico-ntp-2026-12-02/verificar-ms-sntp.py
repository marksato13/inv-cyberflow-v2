import hashlib,hmac,json
from pathlib import Path
from samba.samdb import SamDB
from samba.auth import system_session
from samba import param
from samba.ndr import ndr_unpack
from samba.dcerpc.security import dom_sid
import ldb
raw=Path('/home/dcadmin/.cf-b4-firma-20261202/response.bin').read_bytes()
lp=param.LoadParm();lp.load('/etc/samba/smb.conf')
s=SamDB(url='tdb:///var/lib/samba/private/sam.ldb',session_info=system_session(),lp=lp)
r=s.search(base=s.domain_dn(),scope=ldb.SCOPE_SUBTREE,expression='(sAMAccountName=VM-AD-DC$)',attrs=['objectSid','unicodePwd'])
assert len(r)==1 and len(r[0]['unicodePwd'][0])==16
rid=int(str(ndr_unpack(dom_sid,r[0]['objectSid'][0])).split('-')[-1]);assert rid==1000
key=bytes(r[0]['unicodePwd'][0]);expected=hashlib.md5(key+raw[:48]).digest()
valid=len(raw)==68 and hmac.compare_digest(expected,raw[52:68])
changed=bytearray(raw);changed[40]^=1
negative=hmac.compare_digest(hashlib.md5(key+changed[:48]).digest(),raw[52:68])
print(json.dumps({'response_sha256':hashlib.sha256(raw).hexdigest(),'rid':rid,'longitud':len(raw),'digest_valido':valid,'control_negativo_aceptado':negative},sort_keys=True))
assert valid and not negative
