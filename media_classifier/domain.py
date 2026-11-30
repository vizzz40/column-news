"""Normalize article URLs to the domain keys used by the source catalogue."""
from __future__ import annotations

import re
from urllib.parse import urlsplit

import idna
import tldextract

import pandas as pd
df = pd.read_csv('Catalogue.csv')

_SCHEME = re.compile(r'^[a-zA-Z][a-zA-Z0-9+.-]*://')
_CONTROL_CHARACTER = re.compile(r'[\x00-\x1f\x7f]')
_EXTRACT_DOMAIN = tldextract.TLDExtract(
    cache_dir=None,
    suffix_list_urls=(),
    include_psl_private_domains=True,
)


def normalize_domain(url: str | None) -> str | None:
    """Return a registrable domain, or None so the caller can try a source alias.

    Accept HTTP(S) URLs and bare hosts with optional paths. Use the bundled
    public suffix list and preserve site identities on shared hosting domains.
    A Google News link leaves the actual publisher to the source-name lookup.
    """
    if not isinstance(url, str):
        return None

    value = url.strip()
    if not value or _CONTROL_CHARACTER.search(value):
        return None

    if not (value.startswith('//') or _SCHEME.match(value)):
        value = f'//{value}'

    try:
        parts = urlsplit(value)
        if parts.scheme not in ('', 'http', 'https') or parts.username is not None:
            return None
        if parts.hostname is None:
            return None

        # Accessing port validates it even though the catalogue keys omit it.
        _ = parts.port
        host = idna.encode(parts.hostname, uts46=True).decode('ascii').removesuffix('.')
    except (ValueError, idna.IDNAError):
        return None

    if host == 'news.google.com':
        return None

    return _EXTRACT_DOMAIN(host).top_domain_under_public_suffix or None
