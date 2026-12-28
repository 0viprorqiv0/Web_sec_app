# Glossary of SSL/TLS and Lab Terms

Concise definitions of the protocol, cryptography, PKI, web security, and lab verification terms used in [Report.md](Report.md).

| Term | Definition |
|---|---|
| 0-RTT | Zero round-trip time early data sent in `ClientHello`; replayable and lacks forward secrecy. |
| AEAD | Authenticated encryption with associated data; encrypts data and verifies a tamper-detection tag. |
| AES-GCM | AES in Galois/Counter Mode; a widely used AEAD cipher protecting TLS records. |
| ALPN | Application-Layer Protocol Negotiation; selects `http/1.1` or `h2` during the TLS handshake. |
| Basic Constraints | X.509 extension marking whether a certificate is a CA (`CA:TRUE`) or a leaf (`CA:FALSE`). |
| CA | Certificate Authority; an entity that signs and issues X.509 certificates to bind keys to names. |
| CBC | Cipher Block Chaining; legacy block mode vulnerable to padding attacks in old SSL/TLS versions. |
| CCS | Change Cipher Spec; activates new keys in TLS 1.2 and remains a dummy record in TLS 1.3. |
| ChaCha20-Poly1305 | Stream-based AEAD cipher suite used as an alternative to AES-GCM. |
| Cipher Suite | Named combination of algorithms for encryption, authentication, and hashing in a TLS session. |
| CRL | Certificate Revocation List; a CA-signed list of serial numbers revoked before expiry. |
| CSP | Content-Security-Policy header restricting allowed script, frame, form, and resource origins. |
| CSRF | Cross-Site Request Forgery; tricks a browser into sending unintended state-changing requests. |
| DER | Distinguished Encoding Rules; compact binary encoding for X.509 certificates and keys. |
| DTLS | Datagram Transport Layer Security; adapts TLS to protect unordered UDP datagrams. |
| ECC | Elliptic Curve Cryptography; public-key cryptography offering smaller keys than classic RSA. |
| ECDHE | Ephemeral Elliptic Curve Diffie-Hellman; temporary key exchange providing forward secrecy. |
| ECH | Encrypted Client Hello; TLS extension that hides the target server name during handshake. |
| EKU | Extended Key Usage; restricts a leaf certificate to specific roles such as `serverAuth`. |
| HKDF | HMAC-based Key Derivation Function; derives separate traffic keys in TLS 1.3. |
| HMAC | Hash-based Message Authentication Code; uses a shared secret and hash to verify integrity. |
| HSTS | HTTP Strict Transport Security header instructing browsers to connect only over HTTPS. |
| HttpOnly | Cookie flag blocking client-side JavaScript from reading the session cookie. |
| KEM | Key Encapsulation Mechanism; establishes shared secrets, such as post-quantum `X25519MLKEM768`. |
| Loopback | Host-local network interface (`127.0.0.1` / `localhost`) unreachable from external machines. |
| MITM | Man-in-the-middle; an intermediary that intercepts or alters unverified network traffic. |
| mTLS | Mutual TLS; both client and server present certificates and prove private-key possession. |
| Nonce | Number used once per record key; prevents replay and ciphertext reuse in AEAD. |
| OCSP | Online Certificate Status Protocol; checks whether one certificate is `good` or `revoked`. |
| PEM | Privacy-Enhanced Mail; Base64 text encoding with header and footer lines for certificates/keys. |
| PFS | Perfect Forward Secrecy; leaking a long-term signing key does not decrypt past sessions. |
| PKI | Public Key Infrastructure; systems, CAs, and policies that issue and validate certificates. |
| PSK | Pre-Shared Key; shared secret associated with a TLS 1.3 session ticket for resumption. |
| QUIC | UDP-based multiplexed transport carrying HTTP/3 using the TLS 1.3 handshake for keys. |
| RSA | Public-key algorithm used here for 3072-bit server signatures proving key possession. |
| RTT | Round-Trip Time; delay for one request to reach the server and its response to return. |
| SameSite | Cookie flag limiting cross-site transmission; `Strict` blocks cookies on cross-site requests. |
| SAN | Subject Alternative Name; X.509 field listing valid DNS names or IP addresses for a server. |
| Self-Signed Cert | Certificate signed by its own private key; requires explicit client trust or pinning. |
| SHA-256 | 256-bit cryptographic hash used for signatures, digests, and certificate fingerprints. |
| SNI | Server Name Indication; hostname sent in `ClientHello` so servers pick the right certificate. |
| TLS Termination | Decrypting HTTPS at a reverse proxy (Nginx) before forwarding requests to an app server. |
| Trust Anchor | Root or pinned certificate a client trusts directly when validating a certificate chain. |
| X.509 | Standard format defining public-key certificates, extensions, validity dates, and signatures. |
