import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'captura'))
import extraer_dns_revision as d

def trama(response=False):
    name=b'\x06secret\x03lab\0'
    dns=struct.pack('!6H',123,0x8180 if response else 0x100,1,0,0,0)+name+struct.pack('!2H',1,1)
    udp=struct.pack('!4H',53 if response else 50000,50000 if response else 53,len(dns)+8,0)+dns
    src=bytes([10,10,10,20]) if response else bytes([10,10,20,21]);dst=bytes([10,10,20,21]) if response else bytes([10,10,10,20])
    ip=bytes([0x45,0])+struct.pack('!H',20+len(udp))+bytes(4)+bytes([64,17])+bytes(2)+src+dst
    return bytes(12)+b'\x08\0'+ip+udp

def pcap(p,frames):
    data=b'\x4d\x3c\xb2\xa1'+struct.pack('<HHiIII',2,4,0,0,65535,1)
    for ns,b in frames:data+=struct.pack('<4I',1000,ns,len(b),len(b))+b
    p.write_bytes(data)

class DNS(unittest.TestCase):
    def test_todas_copias_y_equivalencia_sin_payload(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);(p/'sensor').mkdir()
            pcap(p/'dc.pcap',[(100,trama()),(900,trama(True))])
            pcap(p/'sensor'/'s.pcap',[(99,trama()),(101,trama()),(899,trama(True)),(901,trama(True))])
            original=d.sha(p/'dc.pcap');d.extraer(p/'sensor',p/'dc.pcap',p/'salida')
            self.assertEqual(d.sha(p/'dc.pcap'),original)
            rows=json.loads((p/'salida'/'paquetes.json').read_text());rel=json.loads((p/'salida'/'relaciones.json').read_text())
            self.assertEqual(len(rows),6);self.assertEqual(rel,d.relaciones(rows))
            self.assertEqual([len(x['candidatos_sensor']) for x in rel],[2,2])
            self.assertNotIn('secret',(p/'salida'/'paquetes.json').read_text());self.assertNotIn('10.10.',(p/'salida'/'paquetes.json').read_text())
            with self.assertRaises(ValueError):d.extraer(p/'sensor',p/'dc.pcap',p/'salida')

    def test_truncamiento_y_fragmentos_rechazados(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'x.pcap';pcap(p,[(0,trama())]);p.write_bytes(p.read_bytes()[:-1])
            with self.assertRaisesRegex(ValueError,'trama_truncada'):list(d.registros(p))
        b=bytearray(trama());b[20:22]=b'\x20\0'
        with self.assertRaisesRegex(ValueError,'fragmento'):d.paquete(b,len(b),1,{'10.10.20.21'},'10.10.10.20')

    def test_tiempo_ns_y_nombre_circular(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'x.pcap';pcap(p,[(102315,trama())]);self.assertEqual(next(d.registros(p))[1],1000000102315)
        with self.assertRaises(ValueError):d.nombre(b'\xc0\0',0)

if __name__=='__main__':unittest.main()
