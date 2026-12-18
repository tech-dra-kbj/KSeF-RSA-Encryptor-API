"""
Cryptographic verification of the two signing endpoints.

These assert that the signature is *valid*, not merely that the endpoint answered 200.
A dependency bump can leave the response shape untouched while producing a signature
that no verifier accepts, and only a real verification catches that. The tampering
tests exist to prove the verification is doing work: if they ever stop failing, the
positive tests have stopped meaning anything.
"""

import base64
import datetime
import os
import tempfile
from urllib.parse import urlparse

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa, utils
from cryptography.x509.oid import NameOID

import core.config as config
import core.database as database
import encrypt_service

KEY_PASSWORD = b"TestPass123!"


def _self_signed(private_key):
    name = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "PL"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "KBJ Test"),
        x509.NameAttribute(NameOID.COMMON_NAME, "ksef-signing-test"),
    ])
    now = datetime.datetime.now(datetime.timezone.utc)
    return (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(minutes=5))
        .not_valid_after(now + datetime.timedelta(days=1))
        .sign(private_key, hashes.SHA256())
    )


def _material(private_key):
    """PEM bytes for an encrypted key and its matching self-signed certificate."""
    key_pem = private_key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.BestAvailableEncryption(KEY_PASSWORD),
    )
    cert = _self_signed(private_key)
    return key_pem, cert.public_bytes(serialization.Encoding.PEM), cert


@pytest.fixture(scope="module")
def rsa_material():
    return _material(rsa.generate_private_key(public_exponent=65537, key_size=2048))


@pytest.fixture(scope="module")
def ec_material():
    return _material(ec.generate_private_key(ec.SECP256R1()))


@pytest.fixture
def client(monkeypatch):
    with tempfile.TemporaryDirectory() as tmpdir:
        monkeypatch.setattr(config, "DB_PATH", os.path.join(tmpdir, "test.db"))
        monkeypatch.setattr(database, "DB_PATH", os.path.join(tmpdir, "test.db"))
        app = encrypt_service.create_app()
        app.config.update(TESTING=True)
        with app.test_client() as c:
            yield c


def b64(raw):
    return base64.b64encode(raw).decode("ascii")


SAMPLE_XML = b'<?xml version="1.0" encoding="UTF-8"?><AuthTokenRequest><Challenge>abc</Challenge></AuthTokenRequest>'


# --- /sign_xml -------------------------------------------------------------------

DS = "{http://www.w3.org/2000/09/xmldsig#}"


def _sign_xml(client, material, alg):
    key_pem, cert_pem, _ = material
    response = client.post("/sign_xml", json={
        "xml_b64": b64(SAMPLE_XML),
        "cert_pem_b64": b64(cert_pem),
        "key_pem_b64": b64(key_pem),
        "key_password_b64": b64(KEY_PASSWORD),
        "alg": alg,
    })
    assert response.status_code == 200, response.get_data(as_text=True)
    return base64.b64decode(response.get_json()["signed_xml_b64"])


def _verify_signature_value(signed_xml, certificate, alg):
    """
    Verify SignatureValue against the canonicalised SignedInfo, using nothing but
    `cryptography`.

    Deliberately independent of signxml: this assertion has to keep meaning the same
    thing across a dependency bump, and signxml 3.2.2's own verifier cannot read back
    the ECDSA signatures this service produces (see the xfail below). Checking the
    primitive directly is what tells us the signature is sound.
    """
    from lxml import etree

    root = etree.fromstring(signed_xml)
    signature = root.find(f".//{DS}Signature")
    signed_info = signature.find(f"{DS}SignedInfo")
    signed_info_c14n = etree.tostring(
        signed_info, method="c14n", exclusive=False, with_comments=False
    )
    signature_value = base64.b64decode(
        "".join(signature.find(f"{DS}SignatureValue").text.split())
    )
    public_key = certificate.public_key()

    if alg == "rsa_sha256":
        public_key.verify(signature_value, signed_info_c14n, padding.PKCS1v15(), hashes.SHA256())
    else:
        # XMLDSig carries ECDSA as a raw fixed-width r||s pair, not DER.
        assert len(signature_value) == 64
        r = int.from_bytes(signature_value[:32], "big")
        s = int.from_bytes(signature_value[32:], "big")
        public_key.verify(
            utils.encode_dss_signature(r, s), signed_info_c14n, ec.ECDSA(hashes.SHA256())
        )


@pytest.mark.parametrize("fixture_name,alg", [("rsa_material", "rsa_sha256"),
                                              ("ec_material", "ecdsa_sha256")])
def test_signature_value_is_cryptographically_valid(client, request, fixture_name, alg):
    material = request.getfixturevalue(fixture_name)
    signed = _sign_xml(client, material, alg)

    _verify_signature_value(signed, material[2], alg)


@pytest.mark.parametrize("fixture_name,alg", [("rsa_material", "rsa_sha256"),
                                              ("ec_material", "ecdsa_sha256")])
def test_tampered_signed_info_fails_verification(client, request, fixture_name, alg):
    """If this ever stops failing, the positive test above proves nothing."""
    from cryptography.exceptions import InvalidSignature
    from lxml import etree

    material = request.getfixturevalue(fixture_name)
    signed = _sign_xml(client, material, alg)

    root = etree.fromstring(signed)
    digest = root.find(f".//{DS}Signature/{DS}SignedInfo/{DS}Reference/{DS}DigestValue")
    digest.text = base64.b64encode(b"\x00" * 32).decode()
    tampered = etree.tostring(root)

    with pytest.raises(InvalidSignature):
        _verify_signature_value(tampered, material[2], alg)


def test_signature_does_not_verify_under_an_unrelated_key(client, rsa_material, ec_material):
    from cryptography.exceptions import InvalidSignature

    signed = _sign_xml(client, rsa_material, "rsa_sha256")
    unrelated = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    _, _, foreign_cert = _material(unrelated)

    with pytest.raises(InvalidSignature):
        _verify_signature_value(signed, foreign_cert, "rsa_sha256")


def test_rsa_signature_round_trips_through_signxml(client, rsa_material):
    """End-to-end check with the library a consumer would reach for."""
    from signxml.xades import XAdESVerifier

    signed = _sign_xml(client, rsa_material, "rsa_sha256")
    XAdESVerifier().verify(signed, x509_cert=rsa_material[1].decode())


def test_ecdsa_signature_round_trips_through_signxml(client, ec_material):
    """
    signxml 3.2.2 could not read these back; its verifier rebound `public_key` to an
    lxml element before calling .to_cryptography_key() on it. Fixed from 5.x; this
    test guards against a regression.
    """
    from signxml.xades import XAdESVerifier

    signed = _sign_xml(client, ec_material, "ecdsa_sha256")
    XAdESVerifier().verify(signed, x509_cert=ec_material[1].decode())


@pytest.mark.parametrize("alg,expected_uri", [
    ("rsa_sha256", "rsa-sha256"),
    ("ecdsa_sha256", "ecdsa-sha256"),
])
def test_declared_algorithm_reaches_the_signature(client, request, alg, expected_uri):
    material = request.getfixturevalue("rsa_material" if alg == "rsa_sha256" else "ec_material")
    signed = _sign_xml(client, material, alg).decode()

    assert expected_uri in signed


def test_xades_adds_a_signed_properties_reference(client, rsa_material):
    """
    XAdES is the point of this endpoint: a plain XML-DSig would carry one reference,
    the XAdES qualifying properties add more. Losing them would still verify.
    """
    from lxml import etree

    signed = _sign_xml(client, rsa_material, "rsa_sha256")
    root = etree.fromstring(signed)
    references = root.findall(f".//{DS}SignedInfo/{DS}Reference")

    assert len(references) > 1
    assert b"SignedProperties" in signed


def test_certificate_key_mismatch_is_refused(client, rsa_material, ec_material):
    rsa_key_pem, _, _ = rsa_material
    _, ec_cert_pem, _ = ec_material
    response = client.post("/sign_xml", json={
        "xml_b64": b64(SAMPLE_XML),
        "cert_pem_b64": b64(ec_cert_pem),
        "key_pem_b64": b64(rsa_key_pem),
        "key_password_b64": b64(KEY_PASSWORD),
        "alg": "rsa_sha256",
    })

    assert response.status_code == 400
    assert "mismatch" in response.get_json()["error"].lower()


# --- /sign_link ------------------------------------------------------------------

BASE_LINK = ("https://ksef-test.mf.gov.pl/client-app/certificate/Nip/1111111111/"
             "2026-09-19/ABCDEF1234567890ABCDEF1234567890")


def _sign_link(client, material, alg, ecdsa_format=None):
    key_pem, cert_pem, _ = material
    payload = {
        "link_b64": b64(BASE_LINK.encode()),
        "cert_pem_b64": b64(cert_pem),
        "key_pem_b64": b64(key_pem),
        "key_password_b64": b64(KEY_PASSWORD),
        "alg": alg,
    }
    if ecdsa_format:
        payload["ecdsa_format"] = ecdsa_format
    response = client.post("/sign_link", json=payload)
    assert response.status_code == 200, response.get_data(as_text=True)
    return base64.b64decode(response.get_json()["link_b64"]).decode()


def _split_signed_link(signed_url):
    """Recover what was signed and the signature appended as the final segment."""
    parsed = urlparse(signed_url)
    segments = [s for s in parsed.path.strip("/").split("/") if s]
    core, sig_segment = segments[:6], segments[6]
    string_to_sign = f"{parsed.netloc}/" + "/".join(core)
    padding_needed = "=" * (-len(sig_segment) % 4)
    return string_to_sign.encode(), base64.urlsafe_b64decode(sig_segment + padding_needed)


def test_rsa_pss_link_signature_verifies(client, rsa_material):
    signed_url = _sign_link(client, rsa_material, "rsa_pss")
    data, signature = _split_signed_link(signed_url)
    public_key = x509.load_pem_x509_certificate(rsa_material[1]).public_key()

    public_key.verify(
        signature, data,
        padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=32),
        hashes.SHA256(),
    )


def test_ecdsa_p1363_link_signature_verifies(client, ec_material):
    signed_url = _sign_link(client, ec_material, "ecdsa_p256", "p1363")
    data, signature = _split_signed_link(signed_url)
    assert len(signature) == 64, "P1363 is a fixed-width r||s pair, 32 bytes each"

    r = int.from_bytes(signature[:32], "big")
    s = int.from_bytes(signature[32:], "big")
    public_key = x509.load_pem_x509_certificate(ec_material[1]).public_key()
    public_key.verify(utils.encode_dss_signature(r, s), data, ec.ECDSA(hashes.SHA256()))


def test_ecdsa_der_link_signature_verifies(client, ec_material):
    signed_url = _sign_link(client, ec_material, "ecdsa_p256", "der")
    data, signature = _split_signed_link(signed_url)
    public_key = x509.load_pem_x509_certificate(ec_material[1]).public_key()
    public_key.verify(signature, data, ec.ECDSA(hashes.SHA256()))


def test_tampered_link_fails_verification(client, rsa_material):
    """The signature must cover the path, not just the host."""
    signed_url = _sign_link(client, rsa_material, "rsa_pss")
    data, signature = _split_signed_link(signed_url)
    tampered = data.replace(b"1111111111", b"2222222222")
    assert tampered != data

    public_key = x509.load_pem_x509_certificate(rsa_material[1]).public_key()
    from cryptography.exceptions import InvalidSignature

    with pytest.raises(InvalidSignature):
        public_key.verify(
            signature, tampered,
            padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=32),
            hashes.SHA256(),
        )


def test_signed_link_keeps_the_original_core_path(client, rsa_material):
    signed_url = _sign_link(client, rsa_material, "rsa_pss")
    original = [s for s in urlparse(BASE_LINK).path.strip("/").split("/") if s]
    signed = [s for s in urlparse(signed_url).path.strip("/").split("/") if s]

    assert signed[:6] == original[:6]
    assert len(signed) == 7, "the signature is appended as a seventh segment"
