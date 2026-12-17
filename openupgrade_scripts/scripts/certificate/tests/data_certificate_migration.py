import base64
from datetime import UTC, datetime, timedelta

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID

env = locals().get("env")


def make_certificate(common_name, issuer=None, issuer_key=None, ca=False):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, common_name)])
    now = datetime.now(UTC)
    certificate = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer or subject)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(days=1))
        .not_valid_after(now + timedelta(days=365))
        .add_extension(x509.BasicConstraints(ca=ca, path_length=None), critical=True)
        .add_extension(
            x509.SubjectKeyIdentifier.from_public_key(key.public_key()),
            critical=False,
        )
        .add_extension(
            x509.AuthorityKeyIdentifier.from_issuer_public_key(
                (issuer_key or key).public_key()
            ),
            critical=False,
        )
        .sign(issuer_key or key, hashes.SHA256())
    )
    return key, certificate


ca_key, ca_certificate = make_certificate("OU20 Test CA", ca=True)
signing_key, signing_certificate = make_certificate(
    "OU20 signing", ca_certificate.subject, ca_key
)
content = pkcs12.serialize_key_and_certificates(
    b"ou20",
    signing_key,
    signing_certificate,
    [ca_certificate],
    serialization.BestAvailableEncryption(b"ou20"),
)
# v19 adds the CA of the chain as an archived certificate 'OU20 Test CA (CA)'
env["certificate.certificate"].create(
    {
        "name": "OU20 signing",
        "content": base64.b64encode(content),
        "pkcs12_password": "ou20",
    }
)
env.cr.commit()
