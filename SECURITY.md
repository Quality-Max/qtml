# Reporting a security issue

Use the repository’s **Security → Report a vulnerability** option when
available. If it is unavailable, contact the maintainer privately using
the project contact in [pyproject.toml](pyproject.toml). Do not post
sensitive details in a public issue.

Include the affected component, version or commit, the expected behavior
and a minimal synthetic reproducer. Omit credentials, customer records,
real test data and private infrastructure addresses.

## Trust boundaries

Treat imported contracts, examples, expressions and annotations as
untrusted input. Parsing a document grants no authority to run commands,
read files named in it or contact external services. Consumers should
bound document size and resource use before decoding.

A semantic digest detects changes relative to a trusted baseline. Anyone
with write access to both a contract and its pin can replace both. Protect
the baseline with review and check runtime observations separately.
Do not place secrets in documents or treat hashes as encryption.
