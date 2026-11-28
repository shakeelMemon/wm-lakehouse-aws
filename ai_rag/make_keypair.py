"""Create an RSA key pair for Snowflake key-pair sign-in (no password in scripts).

    python ai_rag/make_keypair.py

Writes the private key to ~/.snowflake/wm_rag_key.p8 (outside the repo, never commit it)
and prints the ALTER USER statement to run once in a Snowflake worksheet.
"""

from __future__ import annotations

from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def main() -> None:
    key_path = Path.home() / ".snowflake" / "wm_rag_key.p8"
    if key_path.exists():
        print(f"Key already exists: {key_path} (delete it first to make a new one)")
        return
    key_path.parent.mkdir(parents=True, exist_ok=True)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    key_path.write_bytes(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                           serialization.NoEncryption()))
    try:
        key_path.chmod(0o600)
    except OSError:
        pass
    pub = key.public_key().public_bytes(serialization.Encoding.PEM,
                                        serialization.PublicFormat.SubjectPublicKeyInfo).decode()
    body = "".join(line for line in pub.splitlines() if "PUBLIC KEY" not in line)
    print(f"Private key written to {key_path}\n")
    print("Run this once in Snowflake (replace the user name):\n")
    print(f"ALTER USER <YOUR_SNOWFLAKE_USER> SET RSA_PUBLIC_KEY='{body}';\n")
    print(f"Then set:  SNOWFLAKE_PRIVATE_KEY_FILE={key_path}")


if __name__ == "__main__":
    main()
