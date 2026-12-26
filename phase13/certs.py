from cryptography import x509
from cryptography.hazmat.primitives import hashes,serialization
from cryptography.hazmat.primitives.asymmetric import ec
from datetime import datetime,timedelta,timezone
def make(name,ca=None):
 k=ec.generate_private_key(ec.SECP256R1())
 n=x509.Name([x509.NameAttribute(x509.oid.NameOID.COMMON_NAME,name)])
 t=datetime.now(timezone.utc)
 c=x509.CertificateBuilder().subject_name(n).issuer_name(ca[1].subject if ca else n).public_key(k.public_key()).serial_number(x509.random_serial_number()).not_valid_before(t-timedelta(hours=1)).not_valid_after(t+timedelta(days=3)).add_extension(x509.BasicConstraints(ca=not ca,path_length=None),True).add_extension(x509.SubjectAlternativeName([x509.DNSName(name)]),False).sign(ca[0] if ca else k,hashes.SHA256())
 open(name+'.crt','wb').write(c.public_bytes(serialization.Encoding.PEM))
 if ca:open(name+'.key','wb').write(k.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
 return k,c
a=make('pilotca')
make('localhost',a)
make('sensor',a)
