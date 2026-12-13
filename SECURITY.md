# Security and sensitive-site reporting

Do not open a public issue containing archaeological coordinates, credentials, private review keys or unredacted exports. Report a suspected exposure privately to the repository owner through GitHub's private vulnerability-reporting interface when enabled. Include the affected path and commit, but redact coordinates and tokens.

The automated privacy scan rejects `data/private`, large tracked files, common secret patterns and coordinate columns in public CSVs. Exact-site data must remain outside Git.
