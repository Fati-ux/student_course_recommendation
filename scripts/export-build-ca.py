"""Export public Windows trust certificates for optional BuildKit trust injection."""
import ssl
from pathlib import Path

dest=Path(__file__).resolve().parents[1]/'artifacts'/'windows-ca.pem'
dest.parent.mkdir(exist_ok=True)
certs=set()
for store in ['ROOT','CA']:
    for cert,encoding,_ in ssl.enum_certificates(store):
        if encoding=='x509_asn': certs.add(ssl.DER_cert_to_PEM_cert(cert))
dest.write_text(''.join(sorted(certs)),encoding='ascii')
print('Exported public trusted certificates for build-only use. No private keys exported.')
