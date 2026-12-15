# SMTP differential fixture

The AUTH PLAIN case is the RFC 4954 base64 exchange for username `user` and
password `pass`; DATA output follows RFC 5321 dot-stuffing and CRLF termination.
The fixture is also covered by the behavior implemented in MIT-licensed
`lettre` and `emersion/go-smtp`, the upstream references recorded by
`tigr_smtp`. No credential is sent to a server.
