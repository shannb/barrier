# Milestone 0: explain answer (verbatim)

**Prompt:** How does your service know which groups a caller is in, and why can't a caller lie about it?

The service knows which groups a caller is in because those groups are encoded in the token.  If the user tries to modify those groups they would need to modify to the token payload.  Because the service itself has to verify the token using the same secret decoding will throw an exception if there is a signature mismatch

**Covered:** signature check (shared secret, tampering detected).
**Missing:** pinned algorithm; `exp` and `aud` (replay of stale or other-service tokens); groups read *only* from the verified token, never from the request body.
