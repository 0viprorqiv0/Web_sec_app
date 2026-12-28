# SSL/TLS: Architecture, Operation, Applications, and HTTPS Website Implementation with a Self-Signed Certificate

## Overview

A student opens a login page, submits a form and views a timetable. Which parts of that exchange can an observer read? The answer depends on where the observer stands. In this lab, TLS protects the connection from the browser to Nginx, and Flask receives the request over a separate internal HTTP connection. This report explains how the browser authenticates Nginx and how TLS protects the form. Chapters 7 through 9 document the Docker Compose implementation and the measured results from OpenSSL 3.6.3, Wireshark, and testssl.sh 3.2.5 recorded on December 28, 2026 (run `20261228T180654Z`).

## Contents

**Introduction and theoretical foundations (pages 1-13)**

- [1. Introduction](#1-introduction)
  - [1.1 Background and Motivation](#11-background-and-motivation)
  - [1.2 Project Objectives](#12-project-objectives)
  - [1.3 Scope and Methodology](#13-scope-and-methodology)
- [2. SSL/TLS Fundamentals and Architecture](#2-ssltls-fundamentals-and-architecture)
  - [2.1 Overview, Security Objectives, and Evolution](#21-overview-security-objectives-and-evolution)
  - [2.2 TLS in the Network Stack](#22-tls-in-the-network-stack)
  - [2.3 Protocol Components and State](#23-protocol-components-and-state)
- [3. Cryptography and Digital Certificates](#3-cryptography-and-digital-certificates)
  - [3.1 Cryptographic Mechanisms and Cipher Suites](#31-cryptographic-mechanisms-and-cipher-suites)
  - [3.2 PKI, X.509, and Certificate Validation](#32-pki-x509-and-certificate-validation)
  - [3.3 Self-Signed Certificates and Trust Models](#33-self-signed-certificates-and-trust-models)
- [4. TLS Connection Lifecycle](#4-tls-connection-lifecycle)
  - [4.1 Connection Establishment and TLS 1.2 Handshake](#41-connection-establishment-and-tls-12-handshake)
  - [4.2 TLS 1.3 Handshake and Peer Authentication](#42-tls-13-handshake-and-peer-authentication)
  - [4.3 Key Derivation and Record Protection](#43-key-derivation-and-record-protection)
  - [4.4 Forward Secrecy, Resumption, and Connection Closure](#44-forward-secrecy-resumption-and-connection-closure)
- [5. Applications, Advantages, and Limitations](#5-applications-advantages-and-limitations)
  - [5.1 TLS in Web, Email, VPN, and API Services](#51-tls-in-web-email-vpn-and-api-services)
  - [5.2 HTTP vs. HTTPS: Advantages, Costs, and Limitations](#52-http-vs-https-advantages-costs-and-limitations)
  - [5.3 Security Risks and Deployment Practices](#53-security-risks-and-deployment-practices)

**Experimental design, implementation, and evaluation (pages 14-25)**

- [6. Experimental Design and Evaluation](#6-experimental-design-and-evaluation)
  - [6.1 What each stage can establish](#61-what-each-stage-can-establish)
  - [6.2 Interpreting observations](#62-interpreting-observations)
  - [6.3 Reporting the outcome](#63-reporting-the-outcome)
- [7. Website Implementation and HTTPS Configuration](#7-website-implementation-and-https-configuration)
  - [7.1 Lab Architecture and Scope](#71-lab-architecture-and-scope)
  - [7.2 Sample Website and Test Data](#72-sample-website-and-test-data)
  - [7.3 Self-Signed Certificate Generation](#73-self-signed-certificate-generation)
  - [7.4 HTTPS Configuration in Nginx](#74-https-configuration-in-nginx)
  - [7.5 Deployment and Readiness](#75-deployment-and-readiness)
  - [7.6 Experimental Controls](#76-experimental-controls)
- [8. Demonstration and Evaluation](#8-demonstration-and-evaluation)
  - [8.1 Certificate and Connection Verification](#81-certificate-and-connection-verification)
  - [8.2 HTTP and HTTPS Traffic Analysis](#82-http-and-https-traffic-analysis)
  - [8.3 TLS Handshake Analysis](#83-tls-handshake-analysis)
  - [8.4 Baseline Security Assessment](#84-baseline-security-assessment)
  - [8.5 Nginx Hardening](#85-nginx-hardening)
  - [8.6 Before-and-After Evaluation](#86-before-and-after-evaluation)
  - [8.7 Discussion and Limitations](#87-discussion-and-limitations)
- [9. Conclusion](#9-conclusion)
  - [9.1 Summary of Findings](#91-summary-of-findings)
  - [9.2 Achievement of Project Objectives](#92-achievement-of-project-objectives)
  - [9.3 Limitations and Future Improvements](#93-limitations-and-future-improvements)

- [References](#references)
- [Glossary](#glossary)

<div style="break-before: page; page-break-before: always;"></div>

## 1. Introduction

### 1.1 Background and Motivation

When a student signs in to a university portal, the password field hides each character on the screen. If the form uses plain HTTP, anyone monitoring the connection can still read the password. Someone on the network could also alter the timetable before it reaches the student.

Secure Sockets Layer (SSL) was an early attempt to protect web traffic. Its successor, Transport Layer Security (TLS), now protects HTTPS connections. The term "SSL certificate" remains common even though modern websites use TLS [[1]][ssl].

Before sending the password, the browser checks the portal's certificate. It verifies that the server holds the matching private key. TLS encrypts the login request and detects changes to the response [[2]][tls]. How can a browser tell whether to trust a certificate that a site issues to itself?

### 1.2 Project Objectives

This project examines the architecture, operation, and applications of SSL/TLS. It follows a connection from the initial handshake to the exchange of protected HTTP messages. The study also covers email, virtual private networks (VPNs), and application programming interfaces (APIs).

The practical objective is to configure a sample HTTPS website with a self-signed certificate and answer three questions.

1. How can a client verify the identity of a server that signs its own certificate?
2. What can a network observer learn when a student submits the same form over HTTP and HTTPS?
3. If a browser negotiates TLS 1.3, which other protocol versions and cipher suites will the server accept?

### 1.3 Scope and Methodology

The local lab adapts the [student portal](../../websecapp/app/portal/routes.py) for two actions, signing in and viewing a sample timetable. Docker Compose runs Nginx and Flask on a single host. Only Nginx listens on the host loopback interface. It serves the same application over HTTP and HTTPS so that the experiment can vary the transport while keeping the form and synthetic input fixed.

OpenSSL generates a key pair and a directly self-signed server certificate for `DNS:localhost` [[3]][openssl]. The client must decide whether it trusts that certificate [[4]][trust] and whether the requested name matches it [[5]][identity]. Section 3.3 tests these decisions separately. By contrast, a two-tier internal CA uses an intermediate CA to sign the server certificate, illustrating a different trust model.

Chapters 2 through 5 cover the protocol stack, identity checks, the handshake lifecycle, and where TLS protection ends. Chapter 6 sets out the evaluation criteria, and Chapters 7 through 9 present the Docker Compose setup, measured lab results, and conclusions.

<div style="break-before: page; page-break-before: always;"></div>

**Part I. Theoretical Foundations**

## 2. SSL/TLS Fundamentals and Architecture

### 2.1 Overview, Security Objectives, and Evolution

The Hypertext Transfer Protocol (HTTP) defines how a browser requests a resource and how a server responds. HTTPS uses TLS to protect that exchange. SSL and TLS share the goal of securing data in transit, but all versions of SSL are now obsolete [[1]][ssl] [[2]][tls].

A student's login illustrates the three security goals of TLS [[6]][rfc9846].

- Server authentication gives the browser evidence that it has reached the university portal. The browser validates the certificate and checks that the server holds the matching private key.
- Confidentiality keeps the student ID and password private from network observers. TLS provides this protection by encrypting the request.
- Integrity lets the server detect a change to the request in transit. For example, if a protected record changes, TLS rejects the altered data before the portal processes it.

The browser and server first agree on how to protect the connection. This exchange is called the handshake. It also needs integrity protection, since changing the negotiation could weaken the connection before the student sends any data [[7]][rfc6176].

*Table 2.1. SSL and TLS versions by year of introduction and current use.*

| Version | Year | Main change | Status |
|---|:---:|---|---|
| SSL 2.0 | 1995 | First public release; unprotected handshake | Prohibited (2011) [[7]][rfc6176] |
| SSL 3.0 | 1996 | Added final handshake check [[8]][rfc6101] | Prohibited (2015) [[9]][rfc7568] |
| TLS 1.0 | 1999 | Internet standard; revised MAC [[10]][rfc2246] | Deprecated (2021) [[11]][rfc8996] |
| TLS 1.1 | 2006 | Explicit per-record CBC IV | Deprecated (2021) [[11]][rfc8996] |
| TLS 1.2 | 2008 | Added AEAD cipher suites [[12]][rfc5246] | Supported [[13]][rfc9325] |
| TLS 1.3 | 2018 | 1-RTT handshake; AEAD only [[14]][rfc8446] | Preferred [[13]][rfc9325] |

The year in Table 2.1 marks the first release of each version. RFC 9846 updated the TLS 1.3 specification in 2026 without changing the version number [[6]][rfc9846].

<div style="break-before: page; page-break-before: always;"></div>

### 2.2 TLS in the Network Stack

For HTTPS over HTTP/1.1 or HTTP/2, TLS sits between HTTP and the Transmission Control Protocol (TCP). TCP delivers an ordered stream of bytes. TLS uses that stream to carry control messages and application data [[15]][rfc9001].

```mermaid
---
config:
  theme: neutral
  themeVariables:
    fontFamily: "Cambria, Georgia, serif"
---
flowchart TB
    HTTP["HTTP Request"]
    subgraph TLS["TLS Protocol Layer"]
        Handshake["Handshake Messages"]
        Alert["Alert Messages"]
        CCS["Change Cipher Spec"]
        Data["Application Data"]
        Record["TLS Record Layer"]
        Handshake --> Record
        Alert --> Record
        CCS --> Record
        Data --> Record
    end
    TCP["TCP Byte Stream"]
    HTTP --> Data
    Record --> TCP
```

*Figure 2.1. Outgoing HTTPS traffic over TCP. Control messages and HTTP data follow separate paths into the same record layer.*

When the student submits the form, the browser passes the HTTP request to TLS as application data. The record layer groups the bytes into units called *records* and protects each one with the current keys. TCP then carries the resulting bytes to the server.

The server checks and decrypts each protected record before handing the data to HTTP. A single request can span several records, and a record can span several TCP segments. Counting packets alone does not reveal the number of requests [[6]][rfc9846] [[12]][rfc5246].

The record header also needs careful interpretation. In TLS 1.2 it identifies the type of content inside. In TLS 1.3 every encrypted record has the outer type `Application Data`. The actual type is encrypted along with the content. As a result, a packet capture can show `Application Data` while the handshake is still in progress [[6]][rfc9846] [[12]][rfc5246].

Other transports handle message boundaries differently. The User Datagram Protocol (UDP) carries individual datagrams that can arrive out of order. Datagram Transport Layer Security (DTLS) preserves those boundaries while protecting the data [[16]][rfc9147].

HTTP/3 uses QUIC over UDP [[17]][rfc9114]. QUIC uses the TLS 1.3 handshake to establish keys and applies its own packet protection. It does not use the TLS record layer shown in Figure 2.1 [[15]][rfc9001].

### 2.3 Protocol Components and State

#### 2.3.1 Protocol roles and key changes

Both endpoints track separate keys and sequence numbers for sending and receiving as part of the connection state [[6]][rfc9846] [[12]][rfc5246].

*Table 2.2. Roles of the main TLS components in a connection.*

| Component | Function |
|---|---|
| Record | Frames messages; encrypts outgoing and verifies incoming records |
| Handshake | Negotiates algorithms, authenticates server, and derives keys |
| Alert | Signals errors or closure (for example, `close_notify`) |
| CCS | Activates keys in TLS 1.2; dummy record in TLS 1.3 |

In TLS 1.2, both sides prepare new keys during the handshake. Sending CCS activates the new write key. Receiving CCS activates the matching read key. The next handshake message, `Finished`, uses the new protection [[12]][rfc5246].

TLS 1.3 ties key changes to stages of the handshake. For example, both sides derive handshake keys after `ServerHello`. The receiver ignores a valid dummy CCS. Seeing CCS in a capture does not identify the TLS version [[6]][rfc9846].

#### 2.3.2 Connections and sessions

A connection carries live traffic. The browser can fetch the login form and submit it over the same open connection. Both requests use the existing connection state.

A TLS 1.2 session holds security parameters that can outlast a connection. The two endpoints can reuse those parameters when they connect again [[12]][rfc5246]. TLS 1.3 uses a different mechanism. A server can issue a ticket associated with a pre-shared key (PSK) [[6]][rfc9846].

In either version, resuming a session creates a new connection with fresh traffic keys. Section 4.4 explains what each side saves and how that changes the next handshake.

<div style="break-before: page; page-break-before: always;"></div>

## 3. Cryptography and Digital Certificates

### 3.1 Cryptographic Mechanisms and Cipher Suites

A browser needs a way to establish keys with a server it has never contacted. It also needs proof that the keys belong to a connection with the intended server. TLS uses public key cryptography during a certificate-based handshake and symmetric keys to protect application data [[6]][rfc9846] [[12]][rfc5246].

*Table 3.1. How TLS establishes keys, authenticates the server and protects records.*

| Mechanism | Role in TLS |
|---|---|
| DH / ECDHE | Ephemeral key agreement without sending the secret [[18]][rfc8422] |
| ECC | Elliptic curve key agreement and signatures |
| RSA | Digital signatures proving private-key possession |
| SHA-256 / 384 | Fixed-length digest of the handshake transcript |
| HMAC | Keyed MAC used for TLS 1.3 `Finished` checks |
| HKDF | Derives separate TLS 1.3 traffic keys |
| AES-GCM | AEAD encryption and integrity tag |
| ChaCha20-Poly1305 | Stream AEAD encryption and authentication tag |

A cipher suite names a set of algorithms. Compare two suites that protect records in the same way.

In TLS 1.2, `TLS_ECDHE_RSA_WITH_AES_128_GCM_SHA256` specifies ECDHE for key agreement and RSA for signing the exchange. AES-GCM protects records with a 128-bit key. The pseudorandom function uses SHA-256 for key derivation and the `Finished` check [[12]][rfc5246] [[19]][rfc5289].

In TLS 1.3, `TLS_AES_128_GCM_SHA256` specifies AES-128-GCM and the hash for HKDF and the transcript. The peers negotiate key exchange and signatures separately. The same suite works with either RSA or ECDSA certificates [[6]][rfc9846].

In the first example, RSA authenticates the exchange. Older suites also used RSA to transport a secret. Current TLS 1.2 rules prohibit RSA key transport, and TLS 1.3 omits it entirely [[20]][rfc10015].

<div style="break-before: page; page-break-before: always;"></div>

### 3.2 PKI, X.509, and Certificate Validation

A valid handshake signature proves control of a private key. What connects the corresponding public key to the university portal?

An X.509 certificate binds the portal's name to its public key. In a typical public deployment, a certificate authority (CA) signs this server certificate, also called the leaf. The authorities, policies and systems that manage these certificates form a public key infrastructure (PKI) [[21]][rfc5280].

```mermaid
---
config:
  theme: neutral
  themeVariables:
    fontFamily: "Cambria, Georgia, serif"
---
flowchart LR
    accTitle: Certificate chain for portal.example
    accDescr: The root CA signs the intermediate CA certificate. The intermediate CA signs the portal certificate. The browser builds the path in reverse.
    root["Root CA Certificate"]
    intermediate["Intermediate CA Certificate"]
    leaf["Server Certificate"]
    root -->|Signs| intermediate
    intermediate -->|Signs| leaf
    leaf -.->|Validates Against| root
```

*Figure 3.1. The server usually sends the leaf and intermediate certificates. The client already has a trusted root in its trust store [[6]][rfc9846].*

The browser matches the leaf's `Issuer` to a candidate issuer's `Subject` to build a path, then checks the leaf's signature with the intermediate CA's public key and the intermediate's signature with the root key from its trust store [[21]][rfc5280].

For the leaf and intermediate certificates, the current time must fall between `notBefore` and `notAfter`. The intermediate's Basic Constraints must identify it as a CA. Its Key Usage, if present, must allow certificate signing (`keyCertSign`). The leaf's Extended Key Usage, if present, must allow server authentication (`serverAuth`) [[21]][rfc5280].

The browser checks the requested hostname against the DNS names in the Subject Alternative Name (SAN) field. An IP address needs its own matching IP entry. A matching Common Name alone does not satisfy this check [[5]][identity].

A CA can revoke a certificate before it expires. A signed Certificate Revocation List (CRL) identifies revoked certificates by serial number. The Online Certificate Status Protocol (OCSP) reports `good`, `revoked` or `unknown` for an individual certificate. A `good` response concerns revocation only. The client still checks the dates and name [[21]][rfc5280] [[22]][rfc6960].

The certificate can point to a CRL through `CRL Distribution Points` or an OCSP responder through `Authority Information Access`. Client policy determines how the browser obtains and uses status information [[21]][rfc5280].

<div style="break-before: page; page-break-before: always;"></div>

### 3.3 Self-Signed Certificates and Trust Models

#### 3.3.1 How clients establish trust

A university portal and a local test site can use the same cipher suite. Yet the browser may accept the portal's certificate and display a warning for the test site. The difference lies in how the browser establishes trust [[4]][trust].

*Table 3.2. How a client decides which certificates to trust.*

| Server certificate | Basis for client trust | Typical use |
|---|---|---|
| Self-signed | Client trusts that exact certificate directly | Local test site |
| Internal CA | Organization installs root CA on managed devices | University intranet |
| Public CA | Chain leads to a browser or OS root store | Public portal |

A self-signed certificate uses the private key that matches its own public key. Anyone can generate a key pair and sign a certificate for the same name. A valid self-signature gives the browser no independent reason to associate that key with the portal [[4]][trust] [[21]][rfc5280].

#### 3.3.2 Testing trust and hostname matching

Consider a local server that presents the same self-signed certificate on all three visits. Its only SAN entry is `DNS:localhost`. Assume the certificate is within its validity period, permits server authentication and has a valid signature. The test client supports explicit trust in a single server certificate.

Before the second visit, compare the presented certificate's SHA-256 fingerprint with a trusted copy recorded at creation. Supply that copy as a trust anchor to the lab client for this test only [[23]][localhost]. Keep the certificate and port fixed for all three visits. The addresses below omit the common port.

*Table 3.3. Expected certificate checks for the local test site [[4]][trust] [[5]][identity].*

| Visit | Address | Trusted? | SAN match? | Expected outcome |
|---|---|---|---|---|
| 1 | `https://localhost` | No | Yes | Untrusted certificate |
| 2 | `https://localhost` | Yes | Yes | Validation succeeds |
| 3 | `https://127.0.0.1` | Yes | No | Address mismatch |

Visits 1 and 2 isolate the effect of trust. Visits 2 and 3 show why the address still matters. Both addresses can reach the same server, but `DNS:localhost` does not cover `127.0.0.1`. To cover both, the certificate would also need an `IP:127.0.0.1` entry [[5]][identity].

<div style="break-before: page; page-break-before: always;"></div>

## 4. TLS Connection Lifecycle

### 4.1 Connection Establishment and TLS 1.2 Handshake

A student opens the login page on the university portal. The browser first establishes a TCP connection with the server. It sends `SYN`, receives `SYN-ACK` and replies with `ACK` [[24]][rfc9293]. The TLS handshake can now begin.

```mermaid
---
config:
  theme: neutral
  themeVariables:
    fontFamily: "Cambria, Georgia, serif"
  sequence:
    mirrorActors: false
    actorMargin: 225
    height: 42
    messageMargin: 26
    noteMargin: 8
---
sequenceDiagram
    accTitle: Full TLS 1.2 handshake with ECDHE
    accDescr: Each peer sends ChangeCipherSpec before its encrypted Finished message. The browser requests the login page after two round trips.
    participant B as Browser
    participant S as Nginx

    B->>S: ClientHello
    S-->>B: ServerHello, Certificate<br/>ServerKeyExchange, ServerHelloDone
    B->>S: ClientKeyExchange, ChangeCipherSpec
    B->>S: Finished (encrypted)
    S-->>B: ChangeCipherSpec
    S-->>B: Finished (encrypted)
    B->>S: GET /login (encrypted)
```

*Figure 4.1. With TLS 1.2 and ECDHE, the browser sends its first HTTP request two round trips after TCP setup [[12]][rfc5246] [[18]][rfc8422].*

In `ClientHello`, the browser lists its supported cipher suites. In this example, the server selects the ECDHE and RSA suite from Section 3.1. It announces its choice in `ServerHello` and sends its certificate chain. In `ServerKeyExchange`, it signs the temporary ECDHE parameters and the random values from both hello messages. `ServerHelloDone` tells the browser to reply.

The browser validates the certificate and hostname, then checks the signature on the exchange. It sends its temporary public key in `ClientKeyExchange`. Each side combines its own private key with the other side's public key to compute the same secret [[18]][rfc8422].

The browser sends `ChangeCipherSpec` and encrypts `Finished` with its new write key. The server activates its matching read key and checks the value in `Finished` against the expected value. This calculation uses the master secret and the preceding handshake messages [[12]][rfc5246].

If the check passes, the server sends its own `ChangeCipherSpec` and `Finished`. The browser verifies the reply before requesting the login page. This full handshake takes two round-trip times (RTTs) after TCP setup.

<div style="break-before: page; page-break-before: always;"></div>

### 4.2 TLS 1.3 Handshake and Peer Authentication

TLS 1.3 saves a round trip by sending the browser's temporary public key earlier. The browser includes its ECDHE public key in the `key_share` extension of `ClientHello`. If the server accepts the proposed curve, it returns its own share in `ServerHello`. Otherwise, it can request a different curve with `HelloRetryRequest`, adding a round trip [[6]][rfc9846].

```mermaid
---
config:
  theme: neutral
  themeVariables:
    fontFamily: "Cambria, Georgia, serif"
    noteBkgColor: "#f8f8f8"
    noteTextColor: "#222222"
    noteBorderColor: "#aaaaaa"
  sequence:
    mirrorActors: false
    actorMargin: 155
    height: 42
    messageMargin: 26
    noteMargin: 8
---
sequenceDiagram
    accTitle: Full TLS 1.3 handshake with ECDHE
    accDescr: The peers exchange key shares in the hello messages. The remaining handshake messages are encrypted. Client authentication is optional.
    participant B as Browser
    participant S as Nginx

    B->>S: ClientHello + key_share
    S-->>B: ServerHello + key_share
    Note over B,S: Handshake encryption begins
    S-->>B: EncryptedExtensions, [CertificateRequest]<br/>Certificate, CertificateVerify, Finished
    B->>S: [Certificate, CertificateVerify]<br/>Finished
    B->>S: GET /login (application key)
```

*Figure 4.2. With TLS 1.3, the browser can send the request after one round trip. Brackets mark optional client authentication messages [[6]][rfc9846].*

After `ServerHello`, both sides derive handshake keys. The server now encrypts its remaining messages, including the certificate. The browser validates the certificate and checks the signature in `CertificateVerify`. This binds the server's identity to this particular handshake. The browser then checks `Finished` to confirm that both peers agree on the secrets and transcript [[6]][rfc9846].

If the server sends `CertificateRequest`, a client with a suitable certificate returns it with a `CertificateVerify` signature. A client without one sends an empty certificate list. The server can reject the connection if client authentication is mandatory [[6]][rfc9846].

After sending its own `Finished`, the browser can immediately send the first HTTP request under its application traffic key.

*Table 4.1. Full handshakes after TCP setup, without retries, resumption or early data.*

| Feature | TLS 1.2 | TLS 1.3 |
|---|---|---|
| First HTTP request | After 2 RTTs | After 1 RTT |
| Key exchange | `ServerKeyExchange` and `ClientKeyExchange` | Key shares in both hellos |
| Encryption starts | After each side sends CCS | After `ServerHello` |
| First reply ends with | `ServerHelloDone` | Server `Finished` |

<div style="break-before: page; page-break-before: always;"></div>

### 4.3 Key Derivation and Record Protection

In both examples, ECDHE gives the browser and Nginx a shared secret. Each side derives its own copy of the keys for both directions. The browser's write key is the server's read key, and vice versa.

In the TLS 1.2 handshake shown in Figure 4.1, the shared secret serves as the premaster secret. A pseudorandom function derives the master secret and then a block of key material. For AES-GCM, this block supplies a write key and a fixed part of the initialization vector (IV) for each direction [[12]][rfc5246] [[19]][rfc5289].

In TLS 1.3, HKDF first derives an early secret. If the peers have no PSK, they use zeros in its place. HKDF then combines material from the early secret with the ECDHE shared secret to produce the handshake secret. Both endpoints use this secret and a hash of the two hello messages to derive separate handshake traffic secrets for each direction.

The next stage derives the master secret. The endpoints combine it with the transcript hash through the server's `Finished` to derive two application traffic secrets. Each yields a write key and an IV for one direction [[6]][rfc9846].

```mermaid
---
config:
  theme: neutral
  themeVariables:
    fontFamily: "Cambria, Georgia, serif"
    noteBkgColor: "#f8f8f8"
    noteTextColor: "#222222"
    noteBorderColor: "#aaaaaa"
  sequence:
    mirrorActors: false
    actorMargin: 56
    height: 42
    messageMargin: 24
    noteMargin: 8
---
sequenceDiagram
    accTitle: Protecting a TLS 1.3 record
    accDescr: The browser and server compute the nonce independently. The server passes the request to HTTP only if the authentication tag is valid.
    participant B as Browser
    participant S as Nginx
    participant H as HTTP handler

    Note over B,S: Both compute the same nonce<br/>Client IV XOR padded sequence number
    Note over B: AEAD encryption<br/>Authenticate the header
    B->>S: Header, ciphertext and tag
    Note over S: AEAD decryption<br/>Verify the tag
    alt Valid tag
        S->>H: Deliver the HTTP request
    else Invalid tag
        S-->>B: Fatal alert (bad_record_mac)
        Note over S: Discard the record<br/>and close the connection
    end
```

*Figure 4.3. One TLS 1.3 record from browser to server. Both endpoints track the sequence number locally. It does not travel in the record [[6]][rfc9846].*

Each direction has a sequence number that starts at zero and advances once per record. To form a nonce, TLS pads the number to the IV length and combines it with the IV using exclusive OR (XOR). The first record uses the IV itself, and each later record gets a fresh nonce until the key changes and the counter resets.

Authenticated encryption with associated data (AEAD) encrypts the contents and authenticates the visible record header. The server releases the plaintext only if the tag is valid. Otherwise it discards the record and closes the connection with a fatal `bad_record_mac` alert [[6]][rfc9846].

<div style="break-before: page; page-break-before: always;"></div>

### 4.4 Forward Secrecy, Resumption, and Connection Closure

#### 4.4.1 Forward secrecy

Could a leak of the portal's signing key next year expose a login request recorded today? With ECDHE, the signing key authenticates the exchange. The two sides compute the shared secret using temporary private keys and discard them after use. The signing key alone cannot recover past traffic keys. This property is called perfect forward secrecy (PFS) [[6]][rfc9846] [[18]][rfc8422].

#### 4.4.2 Session resumption

Reusing an open connection requires no new handshake. Resumption opens a new connection and uses saved information to reduce the work needed to authenticate it.

*Table 4.2. Three ways to resume a TLS session.*

| Mechanism | Client sends | Server action |
|---|---|---|
| TLS 1.2 Session ID | Prior session identifier | Looks up saved state in cache [[12]][rfc5246] |
| TLS 1.2 Session Ticket | Encrypted ticket | Recovers state without cache [[25]][rfc5077] |
| TLS 1.3 PSK | Ticket ID and binder | Verifies binder; fresh ECDHE adds FS [[6]][rfc9846] |

In TLS 1.2, resumption usually saves one round trip. In TLS 1.3, a resumed handshake can skip certificate exchange and signature verification but normally still takes one round trip [[6]][rfc9846] [[12]][rfc5246].

#### 4.4.3 Early data and replay

A server can also allow a returning browser to send data with `ClientHello`. This optional feature is called zero round-trip time (0-RTT). Early data uses keys derived from the PSK before the new key exchange completes. It lacks forward secrecy and can be replayed [[6]][rfc9846].

A repeated login attempt could increment a failure counter twice. The lab Nginx policy keeps early data disabled so the client sends the form only after completing the handshake [[26]][rfc8470].

#### 4.4.4 Closing the connection

A `close_notify` alert tells the peer that the sender has finished sending data. In TLS 1.2, the peer responds with its own `close_notify` and closes the connection. In TLS 1.3, it may finish sending data first. A fatal alert ends the connection immediately in either version [[6]][rfc9846] [[12]][rfc5246].

<div style="break-before: page; page-break-before: always;"></div>

## 5. Applications, Advantages, and Limitations

### 5.1 TLS in Web, Email, VPN, and API Services

#### 5.1.1 Service endpoints and protected data

*Table 5.1. TLS applications. Only the web example runs in the lab.*

| Service | Client | Server endpoint | Protected data |
|---|---|---|---|
| Web | Browser | Portal or proxy | Login details and timetable [[2]][tls] |
| Email submission | Mail app | Mail server | Credentials and message [[27]][rfc8314] |
| Virtual private network (VPN) | OpenVPN client | VPN gateway | Control messages and key negotiation [[28]][openvpn] |
| Internal API | Portal | Course service | Course IDs and seat counts [[6]][rfc9846] |

Email submission protects only the first hop [[27]][rfc8314]. In OpenVPN, TLS protects the control channel. A separate channel carries tunnel traffic [[28]][openvpn].

#### 5.1.2 One-way and mutual TLS

![The browser verifies the website's certificate and proof of private key possession before sending an encrypted request.](research/SSL-TLS-Applications-Security/images/fig04_one_way_tls.png)

*Figure 5.1. In one-way TLS, only the portal presents a certificate. The student signs in separately.*

The lab uses server authentication only. An internal API can also require the calling service to present a certificate. With mutual TLS (mTLS), each service verifies the other's certificate and proof of private key ownership [[6]][rfc9846].

![Both client and server services exchange certificates and prove private key possession before sending encrypted requests.](research/SSL-TLS-Applications-Security/images/fig05_mutual_tls.png)

*Figure 5.1b. The orders and inventory services authenticate each other with mTLS in this separate API example.*

An API still needs an authorization policy to decide which operations each authenticated service may perform [[29]][nist207].

<div style="break-before: page; page-break-before: always;"></div>

### 5.2 HTTP vs. HTTPS: Advantages, Costs, and Limitations

#### 5.2.1 Privacy and connection costs

Over plain HTTP, a network observer can read the fields in `POST /login` and the response to `GET /timetable`. HTTPS encrypts the request and response in transit [[2]][tls].

*Table 5.2. Plain HTTP and HTTPS over a new TCP connection.*

| Property | Plain HTTP | HTTPS |
|---|---|---|
| Confidentiality | Readable; no tamper detection | Encrypted; integrity checked |
| Server identity | No server proof | Cert, SAN, and key proof |
| Visible metadata | Path, query, headers, body | IP, timing, size, often SNI |
| Setup cost | Starts after TCP | +1 RTT (TLS 1.3) or +2 (1.2) |
| Key management | None required | Protect, renew, verify [[30]][nist180016] |

Even when the page path is private, a DNS query or a plaintext server name in `ClientHello` can reveal the site. Encrypted Client Hello can conceal the requested name in the handshake. DNS needs separate protection [[31]][rfc9849].

At an illustrative 80 ms per round trip, the full handshakes in Figures 4.1 and 4.2 add about 160 ms and 80 ms respectively after TCP setup. Reloading the timetable on an open connection avoids that delay.

#### 5.2.2 Where HTTPS protection ends

In the lab, Nginx presents the certificate and holds the private key. The browser authenticates Nginx. Flask receives the request over a separate internal HTTP connection [[32]][nginx].

```mermaid
sequenceDiagram
    accTitle: TLS termination at Nginx
    accDescr: Nginx decrypts the login request and forwards it over internal HTTP to Flask.
    participant B as Browser
    participant N as Nginx
    participant F as Flask
    B->>N: Establish TLS and verify server identity
    B->>N: HTTPS POST /login
    N->>F: HTTP POST /login
    F-->>N: Login response over HTTP
    N-->>B: Login response over HTTPS
```

*Figure 5.2. The browser and Nginx share TLS traffic keys. Flask receives the form fields in cleartext.*

A capture between Nginx and Flask can expose the form fields even when the browser uses HTTPS. To evaluate what a browser-side observer can read, capture the browser connection. Flask still has to decide whether the student may view the timetable [[29]][nist207].

<div style="break-before: page; page-break-before: always;"></div>

### 5.3 Security Risks and Deployment Practices

#### 5.3.1 Common risks and defenses

The portal needs different safeguards at each stage of a visit. Before the first request, the browser decides whether to use HTTPS. During the handshake, it checks the server's identity. Once the request arrives, the application decides whether the student may perform the requested action.

*Table 5.3. TLS risks, their effects and the controls that address them [[13]][rfc9325] [[33]][rfc7457].*

| Risk | Cause | Impact | Control |
|---|---|---|---|
| MITM | Untrusted cert or name mismatch | Traffic read or altered | Validate chain, dates, and SAN [[5]][identity] |
| SSL stripping | HTTP never upgrades to HTTPS | Unprotected link | HTTPS links and HSTS [[34]][rfc6797] |
| Downgrade | Fallback allows old versions | Weaker protection | Disable legacy versions |
| 0-RTT replay | Early data arrives twice | Repeated login action | Reject early state changes [[26]][rfc8470] |
| Heartbleed | Old OpenSSL bounds bug | Memory leak | Patch and rotate keys |
| POODLE | Weak SSL 3.0 CBC padding | Partial plaintext leak | Disable SSL 3.0 [[9]][rfc7568] |
| BEAST | Predictable TLS 1.0 CBC IV | Partial cookie leak | Disable TLS 1.0; use AEAD [[11]][rfc8996] |

#### 5.3.2 Choosing a policy for the demonstration

The lab HTTPS listener supports TLS 1.3 and retains TLS 1.2 with ECDHE and authenticated encryption for comparison [[13]][rfc9325]. Nginx controls protocol versions and cipher policy. The TLS 1.2 cipher list does not determine the TLS 1.3 suites, so the evaluation records each version separately [[32]][nginx].

The HTTP listener serves only as a local comparison. A browser with a cached HSTS policy can upgrade an HTTP request before it reaches the network [[34]][rfc6797]. Capture the HTTP case first in a fresh lab profile and verify the actual transport. If the browser upgrades the request, record the HTTP case as unobserved.

Certificate checks identify the server, packet captures show what appeared on one link, and configuration scans report which protocol versions and cipher suites the server accepts.

<div style="break-before: page; page-break-before: always;"></div>

**Part II. Practical Implementation**

## 6. Experimental Design and Evaluation

### 6.1 What each stage can establish

A successful login shows that the application responded. It says little about server identity or the range of TLS configurations the server accepts. Table 6.1 pairs each question with evidence that can answer it.

*Table 6.1. Evaluation stages, tools, and retained evidence for the local HTTPS lab.*

| Stage | Tool | Question | Evidence |
|---|---|---|---|
| 1. Implementation | OpenSSL, Nginx | Is the right cert served? | Fingerprints, SAN, dates |
| 2. Verification | OpenSSL | Do trust and SAN checks hold? | Table 3.3 outcomes and suites [[35]][client] |
| 3. Traffic Analysis | Wireshark | What is visible on the link? | HTTP vs HTTPS frames [[36]][wireshark] |
| 4. Assessment | testssl.sh | Which TLS policies pass? | Baseline report and version [[37]][testssl] |
| 5. Hardening | Nginx | What needs changing? | Config diff and rationale |
| 6. Evaluation | OpenSSL, testssl.sh | Did access and policy hold? | Before/after match and login |

### 6.2 Interpreting observations

OpenSSL can report a verification error and still continue a diagnostic connection. Require verification errors to stop the test and check the expected DNS name or IP address explicitly [[35]][client]. A client that lacks the lab trust anchor should reject the self-signed certificate even if the server offers a strong cipher suite.

Capture only the client-facing exchange with a unique, harmless form value and no session secrets. First confirm that the HTTP request contains the marker. For HTTPS, confirm that the request reached Flask and match the exchange by time and port. A missing marker alone could indicate an incomplete capture. In a full TLS 1.3 handshake, an observer can usually read the two Hello messages, while the server certificate travels under handshake encryption. OpenSSL can display that certificate because it participates in the connection [[6]][rfc9846] [[36]][wireshark].

A single OpenSSL connection demonstrates one negotiated combination. The testssl.sh report describes the combinations it tested against the listener [[37]][testssl]. Keep the certificate, hostname, port, application, client trust settings and tool versions fixed across both runs. Change only the documented Nginx policy. Treat the initial configuration as a baseline without assuming it contains a weakness.

### 6.3 Reporting the outcome

For each control, record the expected behavior, baseline observation, configuration change, repeat observation and evidence reference. Mark missing or interrupted checks as *inconclusive*. If the baseline already meets the policy, record that result without weakening it to create a difference.

A self-signed trust warning may persist after cipher hardening because the client still lacks a trusted copy. Report trust, protocol support and application availability separately. Retain original reports and captures in restricted storage. Include only redacted excerpts in the report and exclude private keys, passwords and session cookies.

<div style="break-before: page; page-break-before: always;"></div>

## 7. Website Implementation and HTTPS Configuration

### 7.1 Lab Architecture and Scope

The lab runs inside a single Docker Compose project named `websecapp-tls` on a Windows host. Two containers share an internal bridge network (`backend`) with no direct host route to the application server. Only Nginx binds ports on the host loopback address `127.0.0.1`. Flask runs under Gunicorn on port `8000` inside `backend` with a read-only root filesystem, dropped Linux capabilities (`cap_drop: [ALL]`), and `no-new-privileges:true`.

In `compare` mode, `websecapp/compose.compare.yaml` adds `127.0.0.1:1001:80` so the browser can submit the synthetic sample form over HTTP and HTTPS side by side. In default HTTPS-only mode (`start`), port `1001` is removed and only `127.0.0.1:1000:443` remains published.

```mermaid
---
config:
  theme: neutral
  themeVariables:
    fontFamily: "Cambria, Georgia, serif"
---
flowchart LR
    subgraph Host["Host Loopback Interface"]
        Browser["Browser Client"]
        Capture["Npcap Loopback Adapter"]
    end

    subgraph Docker["Docker Compose Network"]
        subgraph Edge["Nginx Reverse Proxy"]
            HTTP80["HTTP Listener (80)"]
            HTTPS443["HTTPS Listener (443)"]
            Proxy["Proxy Router"]
            HTTP80 --> Proxy
            HTTPS443 --> Proxy
        end

        subgraph Internal["Internal Backend Network"]
            Flask["Flask Portal (8000)"]
        end
    end

    subgraph Storage["Local Runtime Storage"]
        CertStore[("TLS Certificate & Key")]
        EnvStore[("Hashed Demo Key")]
    end

    Browser -->|"HTTP 127.0.0.1:1001"| HTTP80
    Browser -->|"HTTPS 127.0.0.1:1000"| HTTPS443
    Capture -.->|"Tap Loopback Traffic"| Browser
    CertStore -->|"Read-Only Mount"| HTTPS443
    Proxy -->|"Plain HTTP"| Flask
    EnvStore -->|"Load Env File"| Flask
```

*Figure 7.1. Lab architecture for `websecapp-tls`. Traffic is observed on the Npcap Loopback Adapter between the browser and Nginx. Flask runs exclusively on the internal `backend` network without a host port mapping.*

Nginx handles TLS termination. The internal hop from Nginx to Flask uses plain HTTP because the two containers communicate only inside the isolated Docker network. Capturing traffic on the internal port `8000` would expose cleartext for both modes and would not measure what an observer on the client link can read.

<div style="break-before: page; page-break-before: always;"></div>

### 7.2 Sample Website and Test Data

The Flask application in `websecapp/app/portal/` exposes two distinct workflows so that comparison captures never touch a private session credential.

- The public comparison workflow serves `/demo/login` on both HTTP (`1001`) and HTTPS (`1000`). The form pre-fills the synthetic account `sample01` and a per-run random fixture password matching `LAB-[A-F0-9]{8}` (generated in memory as `SAMPLE_PASSWORD`). On HTTP, `POST /demo/login` returns `200 OK` with the sample timetable directly and sets no cookie (`No session created`). On HTTPS, `POST /demo/login` verifies a CSRF token, creates a preview session (`__Host-tls-portal`), and redirects with `303 See Other` to `GET /demo/timetable` (`200 OK`, `Demo session active`).
- The protected student portal serves `/login`, `/timetable`, and `/logout` only over HTTPS (`1000`). It authenticates `student01` against a SHA-256 digest stored in `websecapp/.runtime/portal.env` (`DEMO_KEY_SHA256`), enforces single active session per account, rotates the CSRF token on sign-in, and expires sessions after 15 minutes.

The private demo key file (`websecapp/.runtime/demo-key.txt`) was never submitted over HTTP and never captured in Wireshark.

![Browser screenshot showing localhost:1001/demo/login sample timetable with HTTP Plaintext badge, No session created notice, and DevTools Network recording 200 status responses.](../../images/obs01_01_browser_http_demo_login_200.jpg)

![Browser screenshot showing https://localhost:1000/demo/timetable with HTTPS badge, Demo session active notice, and DevTools Network recording 303 redirect from login followed by 200 timetable response.](../../images/obs01_02_browser_https_demo_login_303_200.jpg)

*Figure 7.2. Browser captures in a clean Chrome Guest profile with DevTools Network (`Keep log` enabled). Top: HTTP `POST /demo/login` returns `200` with `No session created` (`Finish: 21.13 s`). Bottom: HTTPS `POST /demo/login` returns `303` to `/demo/timetable` (`200`) with `Demo session active` (`24 requests`).*

<div style="break-before: page; page-break-before: always;"></div>

### 7.3 Self-Signed Certificate Generation

`websecapp/credentials.py` creates the TLS key pair, self-signed X.509 certificate, and hashed demo key once when `websecapp/.runtime/` does not yet exist. On later runs, it validates permissions, private key matching, `sslserver` purpose, `DNS:localhost` hostname verification, and SAN contents instead of regenerating files. The generation command uses OpenSSL `req` with explicit extensions:

```sh
openssl req -x509 -newkey rsa:3072 -noenc -sha256 -days 30 \
  -subj "/CN=localhost" \
  -addext "subjectAltName=DNS:localhost" \
  -addext "basicConstraints=critical,CA:FALSE" \
  -addext "extendedKeyUsage=serverAuth" \
  -keyout server.key -out server.crt
```

Setting `basicConstraints=critical,CA:FALSE` marks the certificate strictly as a leaf server certificate rather than a reusable CA. Restricting `subjectAltName` to `DNS:localhost` allows the verification suite to test trust and IP mismatch separately on the same certificate. The private key (`server.key`) stays in `websecapp/.runtime/tls/` (excluded from Git via `.gitignore`) and is omitted from this report.

*Table 7.1. Properties of the self-signed certificate used throughout run `20261228T180654Z`.*

| Property | Value |
|---|---|
| Subject / Issuer | `CN=localhost` (self-signed) |
| Public key | RSA 3072 bits (exponent `65537`) |
| Signature | `SHA256 with RSA` |
| SAN | `DNS:localhost` only (no IP) |
| Constraints | `critical, CA:FALSE`; `serverAuth` |
| Serial | `437289FE07A1949874548C6E259021C9DEBF85E6` |
| Validity (UTC) | `2026-12-28 15:43:45` to `2027-01-27 15:43:45` (30 d) |
| SHA-256 (DER) | `a306cf771e73e716ba81094749b46aa53c13b385ea31e161ad7f68470f4746d1` |

During initial verification, Git Bash resolved `openssl` to OpenSSL `4.1.0`, which printed an incorrect fingerprint (`3B:0F:B1:09:...`) when `-ext subjectAltName` and `-fingerprint -sha256` were combined in one `openssl x509` invocation. Prepending `/c/msys64/mingw64/bin` selected OpenSSL `3.6.3`, which matched the Python DER hash, `start-web.sh verify`, and `testssl.sh 3.2.5` across all 64 hexadecimal characters.

<div style="break-before: page; page-break-before: always;"></div>

### 7.4 HTTPS Configuration in Nginx

Nginx terminates TLS with `websecapp/nginx/portal.conf`, disables `server_tokens`, limits request bodies to `4k` with `10s` read and body timeouts, disables `access_log` to keep credentials out of proxy logs, and strips client-supplied forwarding headers (`X-Forwarded-Host`, `X-Forwarded-For`, `Forwarded`, `X-Lab-Profile`). The TLS block permits only TLS 1.2 and TLS 1.3, selects ECDHE AEAD suites for TLS 1.2, and turns off both `0-RTT` early data and RFC 5077 session tickets:

```nginx
map $scheme $portal_cookie {
    default "";
    https $http_cookie;
}
proxy_set_header Cookie $portal_cookie;

server {
    listen 80;
    server_name localhost;
    if ($host != localhost) { return 421; }
    proxy_hide_header Set-Cookie;

    location = /compare    { proxy_pass http://portal_app; }
    location = /demo/login { proxy_pass http://portal_app; }
    location /static/      { proxy_pass http://portal_app; }
    location /             { return 404; }
}

server {
    listen 443 ssl;
    server_name localhost;
    if ($host != localhost) { return 421; }

    ssl_certificate /etc/nginx/tls/server.crt;
    ssl_certificate_key /etc/nginx/tls/server.key;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES128-GCM-SHA256:ECDHE-RSA-AES256-GCM-SHA384;
    ssl_early_data off;
    ssl_session_tickets off;

    location = /healthz { return 404; }
    location /          { proxy_pass http://portal_app; }
}
```

The `map $scheme $portal_cookie` block ensures that even if a browser sends a cookie over plain HTTP, Nginx replaces the `Cookie` header with an empty string before forwarding the request to Flask. Section 8.2 shows this behavior in practice during the Wireshark capture.

```mermaid
---
config:
  theme: neutral
  themeVariables:
    fontFamily: "Cambria, Georgia, serif"
---
flowchart TD
    Req["Incoming Client Request"] --> HostCheck{"Is Host localhost?"}
    HostCheck -->|No| R421["Return 421 Misdirected"]
    HostCheck -->|Yes| SchemeCheck{"Is Scheme HTTPS?"}

    SchemeCheck -->|No| StripCookie["Clear Cookie Header"]
    StripCookie --> PubCheck{"Is Path Public?"}
    PubCheck -->|No| R404H["Return 404 Not Found"]
    PubCheck -->|Yes| HideSet["Hide Set-Cookie Header"]
    HideSet --> Forward["Forward to Flask"]

    SchemeCheck -->|Yes| HealthCheck{"Is Path /healthz?"}
    HealthCheck -->|Yes| R404S["Return 404 Not Found"]
    HealthCheck -->|No| PassCookie["Preserve Cookie Header"]
    PassCookie --> Forward

    Forward --> AppResp["Return HTTP Response"]
```

*Figure 7.3. Nginx request routing and transport enforcement defined in `websecapp/nginx/portal.conf`. Non-localhost `Host` headers receive `421`. HTTP accepts only `/compare`, `/demo/login`, and `/static/` without cookies. `/healthz` stays unreachable from outside the internal Docker network.*

<div style="break-before: page; page-break-before: always;"></div>

### 7.5 Deployment and Readiness

Offline checks ran inside a dedicated Python virtual environment (`websecapp/.venv/qa`) before starting Docker containers. The launcher `sh start-web.sh compare` built the portal image, started both containers with `--wait`, checked readiness on ports `1000` and `1001`, and ran `websecapp/check_lab.py --compare`.

*Table 7.2. Environment versions, loopback ports, and readiness checks (`2026-12-28T18:06:54Z` to `19:27:20Z`).*

| Component / Check | Version or observed result | Status |
|---|---|---|
| Docker / Compose | Engine `29.8.1`, Desktop `4.93.0`, Compose `v5.5.1` | Ready |
| Nginx (`nginx:1.30`) | Healthy; `127.0.0.1:1000` (443), `1001` (80 in `compare`) | Ready |
| Portal (`python:3.14-slim`) | Flask `3.1.3`, Gunicorn, healthy, `8000/tcp` internal | Ready |
| Analysis tools | OpenSSL `3.6.3`, Wireshark 4.x/Npcap, `testssl.sh 3.2.5`, Chrome `159` | Ready |
| Pytest suite | `pytest -q websecapp/tests`: `45 passed in 1.53s` | Pass |
| Launcher checks | `sh -n start-web.sh` (0); `test_quick_start.sh` passed | Pass |
| Ruff linter | Not installed on host | Not run |
| Nginx config test | `nginx -t`: syntax ok, test successful | Pass |
| Cert fingerprint | Local vs served leaf match (`a306cf77...4746d1`) | Pass |

The offline suite exercises session expiry, CSRF rejection, second-login eviction, cookie flags, certificate validity boundaries, key mismatch detection, fingerprint mismatch detection, and Compose error propagation using fixtures and mocks. Live browser, capture, container restart, and `testssl.sh` checks are reported separately in Chapter 8.

### 7.6 Experimental Controls

To keep comparisons valid across stages, the certificate (`server.crt`), key pair (`server.key`), hostname (`localhost`), HTTPS port (`1000`), application code, and OpenSSL CLI (`3.6.3`) remained fixed for the entire run. HTTP comparison used a fresh Chrome Guest profile with DevTools `Keep log` enabled and Wireshark running without `SSLKEYLOGFILE` or `server.key`.

```mermaid
---
config:
  theme: neutral
  themeVariables:
    fontFamily: "Cambria, Georgia, serif"
---
flowchart TD
    Start["Run Offline Tests"] --> StartOK{"All Checks Passed?"}
    StartOK -->|No| FixCode["Fix Code or Script"]
    FixCode --> Start
    StartOK -->|Yes| Deploy["Start Compare Lab"]

    Deploy --> Verify["Verify Cert and V1-V3"]
    Verify --> Capture["Capture Loopback Traffic"]
    Capture --> CaptureOK{"Evidence Complete?"}
    CaptureOK -->|No| ResetBrowser["Open Fresh Browser Profile"]
    ResetBrowser --> Capture
    CaptureOK -->|Yes| Scan["Run testssl.sh Scan"]

    Scan --> CloseHTTP["Close HTTP Port 1001"]
    CloseHTTP --> Retest["Repeat HTTPS Verification"]
    Retest --> Manifest["Generate SHA-256 Manifest"]
    Manifest --> Done["Final Evidence Archive"]
```

*Figure 7.4. Six-stage execution and evidence workflow used for run `20261228T180654Z`. Incomplete offline checks or incomplete captures loop back to the matching corrective step before advancing.*

All raw artifacts for run `20261228T180654Z` reside in the Git-ignored directory `local-evidence/websecapp/20261228T180654Z/` and are verified by `manifest.sha256`. Redacted screenshots selected for this report are stored in `images/`.

<div style="break-before: page; page-break-before: always;"></div>

## 8. Demonstration and Evaluation

### 8.1 Certificate and Connection Verification

OpenSSL `3.6.3` ran against `127.0.0.1:1000` with fixed SNI `localhost`, `-verify_return_error`, `-no-CApath`, and `-no-CAstore` so that system trust stores could not mask missing trust anchors. Table 8.1 compares each result directly against the predictions in Table 3.3 and includes negative validity and key-binding tests.

*Table 8.1. OpenSSL verification results compared with Table 3.3 predictions (`before/v1-v3.txt`, `tls-validity.txt`, `restart-fingerprint.txt`).*

| Case | Condition | Observed outcome | Result |
|---|---|---|---|
| V1 | No CA, `localhost` | Self-signed cert rejected (`num=18`) | Pass (exit 1) |
| V2a | Trusted CA, `localhost`, TLS 1.2 | OK; TLSv1.2, ECDHE-RSA-AES256-GCM-SHA384, X25519 | Pass (exit 0) |
| V2b | Trusted CA, `localhost`, TLS 1.3 | OK; TLSv1.3, TLS_AES_256_GCM_SHA384, X25519MLKEM768 | Pass (exit 0) |
| V3 | Trusted CA, IP `127.0.0.1` | IP address mismatch (`num=64`) | Pass (exit 1) |
| TLS-03 | `-attime` 1 s before `notBefore` | Not yet valid (`error 9`) | Pass (exit 2) |
| TLS-01 | `-attime` 1 s after `notAfter` | Expired (`error 10`) | Pass (exit 2) |
| TLS-02 | Mismatched 2048-bit key | `SSLError` in `load_cert_chain` | Pass (n/a) |
| TLS-06 | Container restart | DER SHA-256 unchanged (`a306cf77...4746d1`) | Pass (exit 0) |

Both V2a and V2b verified peername `localhost` with `rsa_pss_rsae_sha256` signatures (`X25519`, 253 bits in TLS 1.2). V1 and V2 isolate trust while holding the certificate, SNI, and hostname constant. V2 and V3 isolate identity matching while keeping the certificate trusted.

<div style="break-before: page; page-break-before: always;"></div>

### 8.2 HTTP and HTTPS Traffic Analysis

Wireshark captured traffic on `Npcap Loopback Adapter` using the capture filter `host 127.0.0.1 and (tcp port 1000 or tcp port 1001)`. The file `traffic/compare.pcapng` holds `537` frames with `0` dropped packets. Chrome did not auto-upgrade `http://localhost:1001/demo/login`, so the cleartext submission reached Nginx directly.

- On HTTP (`127.0.0.1:37101` to `127.0.0.1:1001`, `tcp.stream == 9`), Frame `341` (`2026-12-28T18:29:46.299652Z`) carries `POST /demo/login HTTP/1.1` with form fields `student_id=sample01` and `password=LAB-C188F268` in cleartext. Frame `343` (`18:29:46.302705Z`) returns `HTTP/1.1 200 OK` (`No session created`).
- On HTTPS (`127.0.0.1:18794` to `127.0.0.1:1000`, `tcp.stream == 21`), `Sign In` generates encrypted `Application Data` records in both directions across Frames `396`, `398`, `400`, and `402` (`18:29:48.440972Z` to `18:29:48.449825Z`), matching DevTools `POST 303` to `/demo/timetable` (`200`). Searching the raw payloads of all frames on port `1000` for `sample01` or `LAB-` returned `0` matches.
- In Wireshark 4.x, filtering TLS 1.3 records with `tls.record.content_type == 23` returned `0` frames because TLS 1.3 reports the outer wrapper field as `tls.record.opaque_type`. Filtering `tcp.port == 1000 && tls.record.opaque_type == 23` matched `86` encrypted records.
- For access isolation (`HTTP-02`), requesting `http://localhost:1001/login` and `http://localhost:1001/timetable` returned `404 Not Found` from Nginx. Requesting port `1001` via `127.0.0.1` instead of `localhost` triggered `421` from `if ($host != localhost) { return 421; }`.

Frame `341` also revealed an instructive browser behavior. Because a second tab opened `https://localhost:1000/demo/login` at `18:29:33Z` before the first tab submitted `http://localhost:1001/demo/login` at `18:29:46Z`, Chrome attached the pre-login `__Host-tls-portal` cookie across ports on `localhost`. That cookie held only a pre-login CSRF token, not a `student01` session, and Nginx cleared incoming cookies on HTTP via `map $scheme $portal_cookie` before proxying to Flask. Its value is redacted in Figure 8.1b.

![Frame 341 HTTP payload with Cookie header values redacted and HTML Form URL Encoded fields showing student_id=sample01 and password=LAB-C188F268 in cleartext.](../../images/obs01_03b_wireshark_http_post_frame341_body_redacted.png)

![Wireshark capture of TCP stream 21 on port 1000 showing Client Hello frame 250, Server Hello frame 260, and encrypted Application Data frames 396-402 during HTTPS Sign In.](../../images/obs01_08_wireshark_tls13_stream21_signin.jpg)

*Figure 8.1. Primary packet captures on `Npcap Loopback Adapter` (browser to Nginx, `127.0.0.1`). Top: HTTP port `1001`, Frame `341` (`tcp.stream == 9`, `37101` to `1001`) exposes `student_id=sample01` and `password=LAB-C188F268` in cleartext; the cross-port `__Host-tls-portal` cookie value is redacted. Bottom: HTTPS port `1000`, Sign In stream `tcp.stream == 21` (Frames `250`, `260`, and `396`–`402`) shows encrypted `Application Data` records with `0` cleartext matches for `sample01` or `LAB-`. Full unfiltered packet details remain archived in `local-evidence/websecapp/20261228T180654Z/traffic/compare.pcapng`.*

<div style="break-before: page; page-break-before: always;"></div>

### 8.3 TLS Handshake Analysis

Across `compare.pcapng`, Chrome opened `15` TLS 1.3 connections to port `1000`. All `15` negotiated TLS 1.3 (`supported_version: 0x0304`) with `TLS_AES_128_GCM_SHA256` (`0x1301`). On the sign-in stream (`tcp.stream == 21`), Frame `250` (`18:29:33.537127Z`) carries `Client Hello (SNI=localhost)` and Frame `260` (`18:29:33.540046Z`) carries `Server Hello` together with `Change Cipher Spec` and encrypted `Application Data` records. On the first TLS stream (`tcp.stream == 13`), Frame `140` (`18:29:33.487659Z`) and Frame `142` (`18:29:33.491916Z`) show the same pattern.

![Wireshark filtered list of 15 TLS 1.3 Server Hello frames from port 1000, starting at Frame 142 and including Frame 260 on stream 21, bundled with Change Cipher Spec and Application Data.](../../images/obs01_06_wireshark_tls_server_hello.jpg)

*Figure 8.2. All `15` TLS 1.3 `Server Hello` responses captured on `Npcap Loopback Adapter` (Nginx to browser, `127.0.0.1:1000`, filter `tcp.srcport == 1000 && tls.handshake.type == 2`), including Frame `142` (`stream 13`) and Frame `260` (`stream 21`). Each response bundles dummy `Change Cipher Spec` and encrypted handshake records. The matching `Client Hello (SNI=localhost)` Frame `250` on `stream 21` appears in Figure 8.1.*

Comparing these frames to Figure 4.2 confirms why the server certificate does not appear as a plaintext packet in Wireshark. After `ServerHello`, TLS 1.3 encrypts `EncryptedExtensions`, `Certificate`, `CertificateVerify`, and `Finished` inside outer `Application Data` records. Because Wireshark has no session keys, it displays only opaque encrypted records. OpenSSL displays `CN=localhost` and its fingerprint because it participates in the handshake and holds the derived keys.

The cipher suite difference between the two clients reflects client preference. Nginx leaves TLS 1.3 cipher ordering to the client (`Has server cipher order? no` in Table 8.2), so Chrome selected `TLS_AES_128_GCM_SHA256` while OpenSSL `3.6.3` selected `TLS_AES_256_GCM_SHA384`.

<div style="break-before: page; page-break-before: always;"></div>

### 8.4 Baseline Security Assessment

`testssl.sh 3.2.5` (`drwetter/testssl.sh:3.2`) scanned the running `websecapp-tls-nginx-1` container directly via `--network container:websecapp-tls-nginx-1` against `https://localhost:443/` (the same TLS listener published on host `127.0.0.1:1000`). The scan ran from `2026-12-28T19:26:26Z` to `19:27:20Z` (`54 s`, exit `0`). No external host was scanned.

*Table 8.2. Summary of `testssl.sh 3.2.5` baseline assessment (`verification/testssl-localhost.txt`).*

| Category | Result | Notes |
|---|---|---|
| Protocols | TLS 1.2, 1.3 OK; SSLv2/v3, TLS 1.0/1.1 off | ALPN `http/1.1` |
| Weak ciphers | NULL, Anon, Export, LOW, 3DES, CBC, RC4 off | Only FS AEAD offered |
| TLS 1.2 suites | ECDHE-RSA-AES256/128-GCM-SHA384/256 | ECDH 521; client order |
| TLS 1.3 suites | AES-256-GCM, ChaCha20, AES-128-GCM | KEM `X25519MLKEM768` |
| Resumption | Tickets off; ID off; `0-RTT` disabled | Limits replay surface |
| Certificate | RSA 3072, SAN `localhost`, SHA-256 match | Self-signed; no CRL/OCSP |
| SSL Labs rating | Grade `T` | Capped by self-signed cert |
| Vulnerabilities | 16 checked (Heartbleed, POODLE, BEAST, CRIME, BREACH, ROBOT, DROWN, RC4, etc.): none | Secure Renegotiation OK |
| HTTP headers (`/`) | `nosniff`, CSP, `no-referrer`, `no-store` | HSTS not offered |

The Grade `T` cap reflects only the self-signed certificate expected in a local lab. No obsolete protocol, weak cipher suite, or known TLS implementation vulnerability appeared in the scan.

### 8.5 Nginx Hardening

Because the baseline Nginx configuration already met RFC 9325 requirements for TLS 1.2/1.3, Forward Secrecy, AEAD ciphers, and disabled `0-RTT`, no cipher or protocol directives were changed or weakened. Instead, hardening focused on removing the temporary HTTP comparison listener and recording the remaining production gaps explicitly.

*Table 8.3. Baseline findings, actions taken in the lab, and controls deferred to production.*

| Item | Baseline | Action / Note |
|---|---|---|
| HTTP port `1001` | Open in `compare` | Removed via `sh start-web.sh start` |
| TLS 1.2/1.3 policy | AEAD + FS; no legacy flaws | Kept unchanged (meets RFC 9325) |
| `Server` banner | `nginx` (`server_tokens off`) | Kept unchanged (version hidden) |
| Self-signed trust | Grade `T`; no CRL/OCSP/CAA | Use public CA cert in production |
| HSTS header | Not offered at `/` | Enable after CA cert deployment |
| Server cipher order | `no` (client order) | Optional for TLS 1.2 in production |

<div style="break-before: page; page-break-before: always;"></div>

### 8.6 Before-and-After Evaluation

Switching from `compare` (`before/`) to HTTPS-only `start` (`after/`) closed port `1001` while keeping the TLS certificate, Nginx TLS policy, and application checks identical. Operational, manual, and integrity checks were also recorded in `local-evidence/websecapp/20261228T180654Z/`.

*Table 8.4. Before (`compare`) and after (`start`) comparison plus operational test results.*

| Check | Before (`compare`) | After (`start`) | Verdict |
|---|---|---|---|
| Ports (`NET-01`) | `127.0.0.1:1000` & `1001`; Flask internal | `127.0.0.1:1000` only; Flask internal | Pass |
| Port `1001` | `/demo/login` 200; `/login`, `/timetable` 404 | `Test-NetConnection`: `False` | Pass |
| Health | `nginx`, `portal` healthy | `nginx`, `portal` healthy | Pass |
| SHA-256 | `a306cf77...4746d1` | `a306cf77...4746d1` | Pass |
| OpenSSL V1/V2a/V2b/V3 | `1 / 0 / 0 / 1` | `1 / 0 / 0 / 1` | Pass |
| E2E flows | HTTPS portal, HTTPS/HTTP demo OK | HTTPS portal and demo OK | Pass |
| UI & session | 360/1280 px, `no-store`, logout 302, eviction, 15+ min expiry | Verified manually | Pass |
| `INFRA-01` | Stop `portal`: 10 s timeout, 0 B; recovered (0) | — | Pass |
| `INFRA-02` | Port `1000` busy: exit 1 (`bind` error); no Ready msg | — | Pass |
| Resource | 5 KB POST -> 413; 20/20 GET; 47/20 MiB RAM | — | Pass |
| `LOG-01` | 0 secret hits after `401` and E2E logins | — | Pass |
| Manifest | — | `30/30` files OK (`sha256sum -c`) | Pass |

Closing port `1001` removes the cleartext entry point; it does not alter the TLS cipher configuration on port `1000`, which stayed identical in both modes.

### 8.7 Discussion and Limitations

The measured evidence answers the three questions posed in Section 1.2.

1. **Verifying a self-signed server.** OpenSSL rejected `server.crt` without an explicit trust anchor (`V1`, exit `1`, `self-signed certificate`), accepted it only after pinning the verified copy for `DNS:localhost` (`V2a`/`V2b`, exit `0`), and rejected `127.0.0.1` even when trusted (`V3`, exit `1`, `IP address mismatch`). Clients verify identity only when both trust and hostname matching pass.
2. **Observer visibility on HTTP versus HTTPS.** On the loopback link between Chrome and Nginx, HTTP Frame `341` exposed `student_id=sample01` and `password=LAB-C188F268` in cleartext. HTTPS stream `21` carried `Client Hello (SNI=localhost)`, `Server Hello`, and opaque `Application Data` records with `0` cleartext matches for `sample01` or `LAB-`. Because the browser opened both origins on `localhost`, Chrome attached a pre-login cookie across ports; Nginx stripped it on HTTP before reaching Flask.
3. **Accepted protocols and cipher suites.** Although Chrome negotiated only `TLS 1.3` with `TLS_AES_128_GCM_SHA256`, `testssl.sh 3.2.5` confirmed that Nginx accepts both `TLS 1.2` and `TLS 1.3` across five Forward Secrecy AEAD suites (including `X25519MLKEM768`) and rejects SSLv2/v3, TLS 1.0/1.1, CBC, RC4, 3DES, NULL, Export, and Anonymous suites.

Several limits apply to these results. The lab runs on loopback inside Docker Desktop on a single host, so network latency, external routing, and real CA revocation (CRL/OCSP) are not exercised. TLS terminates at Nginx, leaving traffic between Nginx and Flask unencrypted on the internal Docker bridge. HSTS stays disabled for local testing, and the single-worker Flask portal uses in-memory session tracking (`demo_session` and `sample_session`) unsuitable for multi-worker production hosting. In `INFRA-01`, `curl` timed out after `10 s` with `0` bytes while `portal` was stopped rather than returning an immediate `502` page, though no protected data leaked. Finally, `ruff` was not installed on the host and remains unrun.

<div style="break-before: page; page-break-before: always;"></div>

## 9. Conclusion

### 9.1 Summary of Findings

The student portal lab demonstrates how transport security, certificate validation, and application access control work as separate layers. On the loopback link from Chrome to Nginx, plain HTTP exposed the synthetic login payload in Frame `341`, while HTTPS protected the form inside TLS 1.3 `Application Data` records (`tcp.stream == 21`) with `0` cleartext matches. Trusting a self-signed certificate requires verifying its SHA-256 fingerprint out of band (`a306cf77...4746d1`) and enforcing SAN hostname matching (`DNS:localhost`). Flask still enforces CSRF checks, single-session limits, `HttpOnly`/`Secure`/`SameSite=Strict` cookies, and `Cache-Control: no-store` after Nginx terminates TLS.

### 9.2 Achievement of Project Objectives

*Table 9.1. Traceability from Section 1.2 objectives to verified Chapter 8 evidence.*

| Objective | Status | Evidence |
|---|---|---|
| 1. Self-signed server identity | Achieved | Table 7.1, Table 8.1 (`V1`–`V3`, `TLS-01/02/03/06`) |
| 2. HTTP vs HTTPS visibility | Achieved | Figure 7.2, Figure 8.1 (Frame `341` vs `stream 21`) |
| 3. Accepted TLS versions and suites | Achieved | Figure 8.2, Table 8.2 (`testssl.sh 3.2.5`), Tables 8.3–8.4 |

All `30` archived evidence files in `local-evidence/websecapp/20261228T180654Z/` passed `sha256sum -c manifest.sha256`. The `ruff` style check was not run because the tool was not installed.

### 9.3 Limitations and Future Improvements

Local self-signed trust cannot scale to public users without manual warning bypasses or pinned copies. Moving this architecture to production requires replacing `server.crt` with a certificate issued by a trusted CA with automated renewal, enabling HSTS once HTTPS is enforced everywhere, publishing CAA records and OCSP stapling, and terminating TLS end to end (or using mTLS) between Nginx and backend services. Replacing the in-memory session dict with a shared store such as Redis or PostgreSQL and adding automated CI checks (`ruff` and scheduled `testssl.sh` scans) would address the remaining operational gaps.

<div style="break-before: page; page-break-before: always;"></div>

## References

1. Cloudflare. *What is SSL?* Learning Center. <https://www.cloudflare.com/learning/ssl/what-is-ssl/>
2. MDN contributors (2026). *Transport Layer Security (TLS).* MDN Web Docs. <https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/Transport_Layer_Security>
3. OpenSSL Project. *openssl-req.* OpenSSL 3.5 Documentation. <https://docs.openssl.org/3.5/man1/openssl-req/>
4. Mozilla Support (2026). *What do the security warning codes mean?* Firefox Help. <https://support.mozilla.org/en-US/kb/what-does-your-connection-is-not-secure-mean>
5. P. Saint-Andre and R. Salz (2023). *Service Identity in TLS.* RFC 9525, Section 6. <https://www.rfc-editor.org/rfc/rfc9525.html#section-6>
6. E. Rescorla (2026). *The Transport Layer Security (TLS) Protocol Version 1.3.* RFC 9846. <https://www.rfc-editor.org/rfc/rfc9846.html>
7. S. Turner and T. Polk (2011). *Prohibiting Secure Sockets Layer (SSL) Version 2.0.* RFC 6176. <https://www.rfc-editor.org/rfc/rfc6176.html>
8. A. Freier, P. Karlton and P. Kocher (2011). *The Secure Sockets Layer (SSL) Protocol Version 3.0.* RFC 6101. <https://www.rfc-editor.org/rfc/rfc6101.html>
9. R. Barnes, M. Thomson, A. Pironti and A. Langley (2015). *Deprecating Secure Sockets Layer Version 3.0.* RFC 7568. <https://www.rfc-editor.org/rfc/rfc7568.html>
10. T. Dierks and C. Allen (1999). *The TLS Protocol Version 1.0.* RFC 2246. <https://www.rfc-editor.org/rfc/rfc2246.html>
11. K. Moriarty and S. Farrell (2021). *Deprecating TLS 1.0 and TLS 1.1.* RFC 8996. <https://www.rfc-editor.org/rfc/rfc8996.html>
12. T. Dierks and E. Rescorla (2008). *The Transport Layer Security (TLS) Protocol Version 1.2.* RFC 5246. <https://www.rfc-editor.org/rfc/rfc5246.html>
13. Y. Sheffer, P. Saint-Andre and T. Fossati (2022). *Recommendations for Secure Use of Transport Layer Security (TLS) and Datagram Transport Layer Security (DTLS).* RFC 9325. <https://www.rfc-editor.org/rfc/rfc9325.html>
14. E. Rescorla (2018). *The Transport Layer Security (TLS) Protocol Version 1.3.* RFC 8446. <https://www.rfc-editor.org/rfc/rfc8446.html>
15. M. Thomson and S. Turner (2021). *Using TLS to Secure QUIC.* RFC 9001. <https://www.rfc-editor.org/rfc/rfc9001.html>
16. E. Rescorla, H. Tschofenig and N. Modadugu (2022). *The Datagram Transport Layer Security (DTLS) Protocol Version 1.3.* RFC 9147. <https://www.rfc-editor.org/rfc/rfc9147.html>
17. M. Bishop (2022). *HTTP/3.* RFC 9114. <https://www.rfc-editor.org/rfc/rfc9114.html>
18. Y. Nir, S. Josefsson and M. Pegourie-Gonnard (2018). *Elliptic Curve Cryptography (ECC) Cipher Suites for Transport Layer Security (TLS) Versions 1.2 and Earlier.* RFC 8422. <https://www.rfc-editor.org/rfc/rfc8422.html>
19. E. Rescorla (2008). *TLS Elliptic Curve Cipher Suites with SHA-256/384 and AES Galois Counter Mode (GCM).* RFC 5289. <https://www.rfc-editor.org/rfc/rfc5289.html>
20. N. Aviram (2026). *Deprecating Obsolete Key Exchange Methods in TLS 1.2 and DTLS 1.2.* RFC 10015. <https://www.rfc-editor.org/rfc/rfc10015.html>
21. D. Cooper et al. (2008). *Internet X.509 Public Key Infrastructure Certificate and Certificate Revocation List (CRL) Profile.* RFC 5280. <https://www.rfc-editor.org/rfc/rfc5280.html>
22. S. Santesson et al. (2013). *X.509 Internet Public Key Infrastructure Online Certificate Status Protocol - OCSP.* RFC 6960. <https://www.rfc-editor.org/rfc/rfc6960.html>
23. Let's Encrypt (2025). *Certificates for localhost.* <https://letsencrypt.org/docs/certificates-for-localhost/>
24. W. Eddy (2022). *Transmission Control Protocol (TCP).* RFC 9293. <https://www.rfc-editor.org/rfc/rfc9293.html#section-3.5>
25. J. Salowey, H. Zhou, P. Eronen and H. Tschofenig (2008). *Transport Layer Security (TLS) Session Resumption without Server-Side State.* RFC 5077. <https://www.rfc-editor.org/rfc/rfc5077.html>
26. M. Thomson, M. Nottingham and W. Tarreau (2018). *Using Early Data in HTTP.* RFC 8470. <https://www.rfc-editor.org/rfc/rfc8470.html>
27. K. Moore and C. Newman (2018). *Cleartext Considered Obsolete: Use of Transport Layer Security (TLS) for Email Submission and Access.* RFC 8314. <https://www.rfc-editor.org/rfc/rfc8314.html>
28. OpenVPN. *OpenVPN 2.6 Manual.* Control and data channels. <https://openvpn.net/community-docs/community-articles/openvpn-2-6-manual/>
29. S. Rose, O. Borchert, S. Mitchell and S. Connelly (2020). *Zero Trust Architecture.* NIST SP 800-207. <https://csrc.nist.gov/pubs/sp/800/207/final>
30. NIST (2020). *Securing Web Transactions: TLS Server Certificate Management.* NIST SP 1800-16. <https://csrc.nist.gov/pubs/sp/1800/16/final>
31. E. Rescorla, K. Oku, N. Sullivan and C. A. Wood (2026). *TLS Encrypted Client Hello.* RFC 9849. <https://www.rfc-editor.org/rfc/rfc9849.html>
32. NGINX. *Module ngx_http_ssl_module.* <https://nginx.org/en/docs/http/ngx_http_ssl_module.html>
33. Y. Sheffer, R. Holz and P. Saint-Andre (2015). *Summarizing Known Attacks on Transport Layer Security (TLS) and Datagram TLS (DTLS).* RFC 7457. <https://www.rfc-editor.org/rfc/rfc7457.html>
34. J. Hodges, C. Jackson and A. Barth (2012). *HTTP Strict Transport Security (HSTS).* RFC 6797. <https://www.rfc-editor.org/rfc/rfc6797.html>
35. OpenSSL Project. *openssl-s_client.* <https://docs.openssl.org/3.5/man1/openssl-s_client/>
36. Wireshark Wiki. *TLS.* <https://wiki.wireshark.org/TLS>
37. testssl.sh. *Testing TLS/SSL encryption.* <https://testssl.sh/>

[ssl]: https://www.cloudflare.com/learning/ssl/what-is-ssl/ "Cloudflare. What is SSL? Learning Center."
[tls]: https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/Transport_Layer_Security "MDN contributors (2026). Transport Layer Security (TLS). MDN Web Docs."
[openssl]: https://docs.openssl.org/3.5/man1/openssl-req/ "OpenSSL Project. openssl-req. OpenSSL 3.5 Documentation."
[trust]: https://support.mozilla.org/en-US/kb/what-does-your-connection-is-not-secure-mean "Mozilla Support (2026). What do the security warning codes mean? Firefox Help."
[identity]: https://www.rfc-editor.org/rfc/rfc9525.html#section-6 "P. Saint-Andre and R. Salz (2023). Service Identity in TLS. RFC 9525, Section 6."
[rfc9846]: https://www.rfc-editor.org/rfc/rfc9846.html "E. Rescorla (2026). The Transport Layer Security (TLS) Protocol Version 1.3. RFC 9846."
[rfc6176]: https://www.rfc-editor.org/rfc/rfc6176.html "S. Turner and T. Polk (2011). Prohibiting Secure Sockets Layer (SSL) Version 2.0. RFC 6176."
[rfc6101]: https://www.rfc-editor.org/rfc/rfc6101.html "A. Freier, P. Karlton and P. Kocher (2011). The Secure Sockets Layer (SSL) Protocol Version 3.0. RFC 6101."
[rfc7568]: https://www.rfc-editor.org/rfc/rfc7568.html "R. Barnes, M. Thomson, A. Pironti and A. Langley (2015). Deprecating Secure Sockets Layer Version 3.0. RFC 7568."
[rfc2246]: https://www.rfc-editor.org/rfc/rfc2246.html "T. Dierks and C. Allen (1999). The TLS Protocol Version 1.0. RFC 2246."
[rfc8996]: https://www.rfc-editor.org/rfc/rfc8996.html "K. Moriarty and S. Farrell (2021). Deprecating TLS 1.0 and TLS 1.1. RFC 8996."
[rfc5246]: https://www.rfc-editor.org/rfc/rfc5246.html "T. Dierks and E. Rescorla (2008). The Transport Layer Security (TLS) Protocol Version 1.2. RFC 5246."
[rfc9325]: https://www.rfc-editor.org/rfc/rfc9325.html "Y. Sheffer, P. Saint-Andre and T. Fossati (2022). Recommendations for Secure Use of Transport Layer Security (TLS) and Datagram Transport Layer Security (DTLS). RFC 9325."
[rfc8446]: https://www.rfc-editor.org/rfc/rfc8446.html "E. Rescorla (2018). The Transport Layer Security (TLS) Protocol Version 1.3. RFC 8446."
[rfc9001]: https://www.rfc-editor.org/rfc/rfc9001.html "M. Thomson and S. Turner (2021). Using TLS to Secure QUIC. RFC 9001."
[rfc9147]: https://www.rfc-editor.org/rfc/rfc9147.html "E. Rescorla, H. Tschofenig and N. Modadugu (2022). The Datagram Transport Layer Security (DTLS) Protocol Version 1.3. RFC 9147."
[rfc9114]: https://www.rfc-editor.org/rfc/rfc9114.html "M. Bishop (2022). HTTP/3. RFC 9114."
[rfc8422]: https://www.rfc-editor.org/rfc/rfc8422.html "Y. Nir, S. Josefsson and M. Pegourie-Gonnard (2018). Elliptic Curve Cryptography (ECC) Cipher Suites for Transport Layer Security (TLS) Versions 1.2 and Earlier. RFC 8422."
[rfc5289]: https://www.rfc-editor.org/rfc/rfc5289.html "E. Rescorla (2008). TLS Elliptic Curve Cipher Suites with SHA-256/384 and AES Galois Counter Mode (GCM). RFC 5289."
[rfc10015]: https://www.rfc-editor.org/rfc/rfc10015.html "N. Aviram (2026). Deprecating Obsolete Key Exchange Methods in TLS 1.2 and DTLS 1.2. RFC 10015."
[rfc5280]: https://www.rfc-editor.org/rfc/rfc5280.html "D. Cooper et al. (2008). Internet X.509 Public Key Infrastructure Certificate and Certificate Revocation List (CRL) Profile. RFC 5280."
[rfc6960]: https://www.rfc-editor.org/rfc/rfc6960.html "S. Santesson et al. (2013). X.509 Internet Public Key Infrastructure Online Certificate Status Protocol - OCSP. RFC 6960."
[localhost]: https://letsencrypt.org/docs/certificates-for-localhost/ "Let's Encrypt (2025). Certificates for localhost."
[rfc9293]: https://www.rfc-editor.org/rfc/rfc9293.html#section-3.5 "W. Eddy (2022). Transmission Control Protocol (TCP). RFC 9293."
[rfc5077]: https://www.rfc-editor.org/rfc/rfc5077.html "J. Salowey, H. Zhou, P. Eronen and H. Tschofenig (2008). Transport Layer Security (TLS) Session Resumption without Server-Side State. RFC 5077."
[rfc8470]: https://www.rfc-editor.org/rfc/rfc8470.html "M. Thomson, M. Nottingham and W. Tarreau (2018). Using Early Data in HTTP. RFC 8470."
[rfc8314]: https://www.rfc-editor.org/rfc/rfc8314.html "K. Moore and C. Newman (2018). Cleartext Considered Obsolete: Use of Transport Layer Security (TLS) for Email Submission and Access. RFC 8314."
[openvpn]: https://openvpn.net/community-docs/community-articles/openvpn-2-6-manual/ "OpenVPN. OpenVPN 2.6 Manual. Control and data channels."
[nist207]: https://csrc.nist.gov/pubs/sp/800/207/final "S. Rose, O. Borchert, S. Mitchell and S. Connelly (2020). Zero Trust Architecture. NIST SP 800-207."
[nist180016]: https://csrc.nist.gov/pubs/sp/1800/16/final "NIST (2020). Securing Web Transactions: TLS Server Certificate Management. NIST SP 1800-16."
[rfc9849]: https://www.rfc-editor.org/rfc/rfc9849.html "E. Rescorla, K. Oku, N. Sullivan and C. A. Wood (2026). TLS Encrypted Client Hello. RFC 9849."
[nginx]: https://nginx.org/en/docs/http/ngx_http_ssl_module.html "NGINX. Module ngx_http_ssl_module."
[rfc7457]: https://www.rfc-editor.org/rfc/rfc7457.html "Y. Sheffer, R. Holz and P. Saint-Andre (2015). Summarizing Known Attacks on Transport Layer Security (TLS) and Datagram TLS (DTLS). RFC 7457."
[rfc6797]: https://www.rfc-editor.org/rfc/rfc6797.html "J. Hodges, C. Jackson and A. Barth (2012). HTTP Strict Transport Security (HSTS). RFC 6797."
[client]: https://docs.openssl.org/3.5/man1/openssl-s_client/ "OpenSSL Project. openssl-s_client."
[wireshark]: https://wiki.wireshark.org/TLS "Wireshark Wiki. TLS."
[testssl]: https://testssl.sh/ "testssl.sh. Testing TLS/SSL encryption."

<div style="break-before: page; page-break-before: always;"></div>

## Glossary

Concise definitions of the protocol, cryptography, PKI, web security, and lab verification terms used in this report.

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
