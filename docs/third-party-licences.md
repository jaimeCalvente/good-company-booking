# Third-party licence audit

Good Company Booking · 5 December 2026 · Linux amd64

## Image inspected

| Evidence | Value |
| --- | --- |
| Source baseline from local main | `d2809548bb6be3ff447a968471ac27c1baed06ec` |
| Baseline image ID | `sha256:13587f6e1d0c0fad24a3d6b2682e3b3730e6f95de1679a7db451b574aad8d197` |
| Image ID after notice and metadata edits | `sha256:d51a8b5c7db0488dd8abe0c2a3cc9f9894be860f366e57b86ffd5af7c5dc64ec` |
| Base image | `python:3.14-slim@sha256:f57c4c23b985d95deea5bc5249e2f9c8a512b4cc9d5d3fd31900cbd2f5f0a604` |
| Source of the copied uv binary | `ghcr.io/astral-sh/uv:0.13.7@sha256:96f40d3904aad8d0bd010539001d36c8e2188b981e1334471a90c4a1d93bb490` |

Both images were built with this repository's Dockerfile. The audit uses the installed Python `.dist-info` metadata and licence files, the Debian package database and package copyright notices, and a filesystem scan for model files. The snapshots had identical installed inventories and application-file hashes apart from `/app/pyproject.toml`. Local health checks returned HTTP 200 after the edits. Recheck a different platform or digest, particularly where a base tag can move.

## What ships

The image contains the booking and trainer app, approved guide content, scope answers, and the static site. It contains no package-manager-installed browser libraries and no model weights. `web/assets/city-walk.jpg` is stock photography by Co Tan under the Unsplash License. It carries an in-app credit. Preserve the credit and review image and likeness rights for any different client use. [Photo credit](../web/assets/CREDITS.md) · [Unsplash licence](https://unsplash.com/license)

## Optional guide models

| Weights | Where supplied | Terms if included in a delivery |
| --- | --- | --- |
| `embeddinggemma:300m` | Pulled into the external Ollama store for the optional guide | Google Gemma Terms of Use, including the incorporated Prohibited Use Policy. When distributing the weights or derivatives, provide the agreement to recipients, preserve the required notices and pass on the use restrictions in an enforceable agreement. Review the definition of distribution for hosted access. [Model card](https://huggingface.co/google/embeddinggemma-300m) · [Gemma terms, §§1 and 3](https://ai.google.dev/gemma/terms) · [Ollama build](https://ollama.com/library/embeddinggemma:300m) |
| `qwen3.5:4b` | Pulled into the external Ollama store for the optional guide | Apache-2.0. Keep the licence and any notices, and identify modifications if distributing a quantized copy. [Ollama build and licence](https://ollama.com/library/qwen3.5:4b) |

Capture model digests and associated licence blobs if the client deployment will include the Ollama store. The installed Python package `ollama` is the MIT-licensed API client. Ollama server binaries and caches are external to this image.

`orjson` carries a mixed expression with MPL-2.0-covered files. Review those files and source availability alongside `certifi` before a binary hand-off. `zstandard` also embeds the Zstandard C implementation, available under BSD-3-Clause or GPL-2.0-only. [orjson distribution](https://pypi.org/project/orjson/3.13.0/) · [Zstandard licence](https://github.com/facebook/zstd/blob/dev/LICENSE)

## Installed Python distributions in the default image

All 49 runtime distributions installed in `/app/.venv`, including transitives. The app runs from copied source.

| Distribution | Installed version | Declared licence | How supplied or used |
| --- | --- | --- | --- |
| `annotated-doc` | 0.0.7 | MIT | Annotation metadata used by FastAPI in process |
| `annotated-types` | 0.8.0 | MIT | Application or transitive Python dependency in the app environment |
| `anyio` | 4.16.0 | MIT | Application or transitive Python dependency in the app environment |
| `certifi` | 2026.11.20 | **MPL-2.0** | CA bundle read by HTTP clients in process |
| `charset-normalizer` | 3.5.3 | MIT | Application or transitive Python dependency in the app environment |
| `click` | 8.5.1 | BSD-3-Clause | Application or transitive Python dependency in the app environment |
| `distro` | 1.9.0 | Apache-2.0 | Application or transitive Python dependency in the app environment |
| `dnspython` | 2.9.2 | ISC | Email-validation dependency in process |
| `email-validator` | 2.4.0 | Unlicense | Good Company address validation in process |
| `fastapi` | 0.165.0 | MIT | Application API framework in process |
| `h11` | 0.16.0 | MIT | Application or transitive Python dependency in the app environment |
| `httpcore` | 1.0.9 | BSD-3-Clause | Application or transitive Python dependency in the app environment |
| `httpcore2` | 2.16.2 | BSD-3-Clause | Application or transitive Python dependency in the app environment |
| `httpx` | 0.28.1 | BSD-3-Clause | HTTP client used in process |
| `httpx2` | 2.16.2 | BSD-3-Clause | HTTP client dependency in process |
| `idna` | 3.20 | BSD-3-Clause | Application or transitive Python dependency in the app environment |
| `jsonpatch` | 1.48 | BSD-3-Clause | Application or transitive Python dependency in the app environment |
| `jsonpointer` | 3.12 | BSD-3-Clause | Application or transitive Python dependency in the app environment |
| `langchain-core` | 1.8.5 | MIT | Good Company guide prompts and model calls in process |
| `langchain-ollama` | 1.2.0 | MIT | Good Company guide client for external Ollama |
| `langchain-protocol` | 0.0.22 | MIT | Application or transitive Python dependency in the app environment |
| `langgraph` | 1.2.24 | MIT | Good Company guide workflow in process |
| `langgraph-checkpoint` | 4.3.2 | MIT | Application or transitive Python dependency in the app environment |
| `langgraph-prebuilt` | 1.1.3 | MIT | Application or transitive Python dependency in the app environment |
| `langgraph-sdk` | 0.4.14 | MIT | Application or transitive Python dependency in the app environment |
| `langsmith` | 0.16.2 | MIT | Application or transitive Python dependency in the app environment |
| `ollama` | 0.6.3 | MIT | Good Company Python client calling external Ollama |
| `opentelemetry-api` | 1.45.2 | Apache-2.0 | Application or transitive Python dependency in the app environment |
| `orjson` | 3.13.0 | **MPL-2.0 AND (Apache-2.0 OR MIT)** | Native JSON serialization used by the guide stack |
| `ormsgpack` | 1.13.1 | Apache-2.0 OR MIT | Native MessagePack serialization used by the guide stack |
| `packaging` | 26.4 | Apache-2.0 OR BSD-2-Clause | Application or transitive Python dependency in the app environment |
| `pydantic` | 2.14.4 | MIT | Request or settings validation in process |
| `pydantic_core` | 2.50.5 | MIT | Native validation library loaded in process |
| `PyYAML` | 6.0.4 | MIT | Menu/profile YAML or client configuration parsed in process |
| `requests` | 2.34.2 | Apache-2.0 | Application or transitive Python dependency in the app environment |
| `requests-toolbelt` | 1.0.0 | Apache-2.0 | Application or transitive Python dependency in the app environment |
| `sniffio` | 1.3.1 | MIT OR Apache-2.0 | Application or transitive Python dependency in the app environment |
| `starlette` | 1.10.0 | BSD-3-Clause | ASGI routing, middleware and request handling in process |
| `tenacity` | 9.2.1 | Apache-2.0 | Application or transitive Python dependency in the app environment |
| `truststore` | 0.10.5 | MIT | Application or transitive Python dependency in the app environment |
| `typing-inspection` | 0.4.5 | MIT | Application or transitive Python dependency in the app environment |
| `typing_extensions` | 4.16.0 | PSF-2.0 | Application or transitive Python dependency in the app environment |
| `tzdata` | 2026.6 | Apache-2.0 | IANA zone data used by Python zoneinfo |
| `urllib3` | 2.8.0 | MIT | Application or transitive Python dependency in the app environment |
| `uuid_utils` | 0.20.0 | BSD-3-Clause | Application or transitive Python dependency in the app environment |
| `uvicorn` | 0.54.0 | BSD-3-Clause | Application's ASGI server process |
| `websockets` | 17.4 | BSD-3-Clause | Application or transitive Python dependency in the app environment |
| `xxhash` | 4.1.0 | BSD-2-Clause | Application or transitive Python dependency in the app environment |
| `zstandard` | 0.25.0 | BSD-3-Clause | Native compression dependency in process |

## Base runtime

| Component | Version | Licence |
| --- | --- | --- |
| CPython and standard library | 3.14.10 | PSF-2.0 and bundled notices |
| pip, including CPython's ensurepip wheel | 26.2.2 | MIT, with per-library pip vendor notices |
| SQLite library | 3.46.1 | Public domain, plus Debian packaging terms below |
| Debian OpenSSL | 3.5.9 | Apache-2.0, plus package notices below |
| uv | 0.13.7 | MIT OR Apache-2.0, with upstream dependency notices |

See upstream terms and their ancillary component notices. [CPython licence](https://docs.python.org/3/license.html) · [pip licence](https://github.com/pypa/pip/blob/main/LICENSE.txt) · [SQLite copyright](https://sqlite.org/copyright.html) · [uv source and licences](https://github.com/astral-sh/uv/tree/0.13.7)

### Debian packages

All 87 packages reported installed by `dpkg-query`. Debian copyright files describe the terms for different parts of a source package. The labels below can include packaging, documentation, exceptions and bundled code. Consult the corresponding `/usr/share/doc/<package>/copyright` for package-specific terms and scope. Inspect the base and wheel builds' separately bundled code and exact notices when preparing the distribution materials. [Debian copyright format](https://www.debian.org/doc/packaging-manuals/copyright-format/1.0/)

| Debian package | Installed version | Package copyright licence labels | How supplied or used |
| --- | --- | --- | --- |
| `adduser` | 3.152 | **GPL-2+** | System tool, available as a separate process |
| `apt` | 3.0.4 | **BSD-3-clause, Expat, GPL-2, GPL-2+, GPL-2+ and curl, curl** | System tool, available as a separate process |
| `base-files` | 13.8+deb13u8 | **GPL-2+, verbatim** | System data or configuration |
| `base-passwd` | 3.6.7 | **GPL-2, public-domain** | System data or configuration |
| `bash` | 5.2.37-2+b10 | **BSD-4-clause-UC, BSD-4-clause-UC and MIT-like, GFDL-NIV-1.3, GPL-2+, GPL-3+, GPL-3+ with Bison exception, Latex2e, MIT-like, permissive** | System tool, available as a separate process |
| `bsdutils` | 1:2.41.5-0+deb13u1 | **BSD-2-clause, BSD-3-clause, BSD-4-clause, BSLA, Expat, GPL-2, GPL-2+, GPL-3+, ISC, LGPL, LGPL-2+, LGPL-2.1+, LGPL-3+, public-domain** | System tool, available as a separate process |
| `ca-certificates` | 20250419+deb13u1 | **GPL-2+, MPL-2.0** | System data or configuration |
| `coreutils` | 9.7-3 | **BSD-4-clause-UC, FSFULLR, GFDL-NIV-1.3, GPL-3+, GPL-3+ and BSD-4-clause-UC, GPL-3+ and ISC, ISC** | System tool, available as a separate process |
| `dash` | 0.5.12-12 | **BSD-3-Clause, BSD-3-clause, GPL-2+, public-domain** | System tool, available as a separate process |
| `debconf` | 1.5.91 | BSD-2-clause | System tool, available as a separate process |
| `debian-archive-keyring` | 2025.1 | **Uncopyrightable public keys, GPL-2.0-or-later packaging** | System data or configuration |
| `debianutils` | 5.23.2 | **GPL-2+, SMAIL-GPL, public-domain** | System tool, available as a separate process |
| `diffutils` | 1:3.10-4 | **FSFAP, FSFULLR, GFDL-NIV-1.3, GPL-2+, GPL-3+, GPL-3+ and FSFULLR, GPL-3+ with autoconf exception, GPL-3+ with texinfo exception, LGPL-2.0+, LGPL-2.1+, LGPL-3.0+, LGPL-3.0+ or GPL-2+, X11, public-domain** | System tool, available as a separate process |
| `dpkg` | 1.22.22 | **GPL-2+, public-domain-s-s-d** | System tool, available as a separate process |
| `findutils` | 4.10.0-3 | **BSD-3-clause, BSD-3-clause or GPL-3+, BSD-3-clause or LGPL-2.1+, BSD-3-clause or LGPL-3+, FSFAP, FSFULLR, FSFULLR or GPL or LGPL, GFDL-NIV-1.3+, GFDL-NIV-1.3+ or GFDL-NIV-1.3+, GPL, GPL with automake exception, GPL-2+, GPL-2+ with Autoconf-data exception, GPL-3+, GPL-3+ with Autoconf-data exception, GPL-3+ with Bison-2.2 exception, ISC, ISC or LGPL-2.1+, LGPL, LGPL-2+, LGPL-2.1+, LGPL-3, LGPL-3+, X11, public-domain** | System tool, available as a separate process |
| `gcc-14-base:amd64` | 14.2.0-19 | **GPL-3.0-or-later, GCC Runtime Library Exception on designated files** | System data or configuration |
| `grep` | 3.11-4 | **GPL-3+** | System tool, available as a separate process |
| `gzip` | 1.13-1+deb13u1 | **FSF-manpages, GFDL-1.3+-no-invariant, GPL-3+** | System tool, available as a separate process |
| `hostname` | 3.25 | **GPL-2** | System tool, available as a separate process |
| `init-system-helpers` | 1.69~deb13u1 | **BSD-3-clause, GPL-2+** | System tool, available as a separate process |
| `libacl1:amd64` | 2.3.2-2+b1 | **GPL-2+, LGPL-2+** | Shared library or loadable module used by processes in the image |
| `libapt-pkg7.0:amd64` | 3.0.4 | **BSD-3-clause, Expat, GPL-2, GPL-2+, GPL-2+ and curl, curl** | Shared library or loadable module used by processes in the image |
| `libattr1:amd64` | 1:2.5.2-3 | **GPL-2+, LGPL-2+** | Shared library or loadable module used by processes in the image |
| `libaudit-common` | 1:4.0.2-2+deb13u1 | **GPL-2, LGPL-2.1** | System data or configuration |
| `libaudit1:amd64` | 1:4.0.2-2+deb13u1 | **GPL-2, LGPL-2.1** | Shared library or loadable module used by processes in the image |
| `libblkid1:amd64` | 2.41.5-0+deb13u1 | **BSD-2-clause, BSD-3-clause, BSD-4-clause, BSLA, Expat, GPL-2, GPL-2+, GPL-3+, ISC, LGPL, LGPL-2+, LGPL-2.1+, LGPL-3+, public-domain** | Shared library or loadable module used by processes in the image |
| `libbsd0:amd64` | 0.12.2-2 | BSD-2-clause, BSD-2-clause-NetBSD, BSD-2-clause-author, BSD-2-clause-verbatim, BSD-3-clause, BSD-3-clause-John-Birrell, BSD-3-clause-Regents, BSD-3-clause-Regents and BSD-2-clause-NetBSD, BSD-3-clause-author, BSD-5-clause-Peter-Wemm, Beerware, Expat, ISC, ISC-Original, public-domain | Shared library or loadable module used by processes in the image |
| `libbz2-1.0:amd64` | 1.0.8-6 | **BSD-variant, GPL-2** | Shared library or loadable module used by processes in the image |
| `libc-bin` | 2.41-12+deb13u5 | **BSD-2-clause, BSD-2-clause or GPL-2, BSD-3-clause-Berkeley, BSD-3-clause-Berkeley and BSD-3-clause-WIDE, BSD-3-clause-Berkeley and DEC, BSD-3-clause-Berkeley and DEC and IBM and ISC, BSD-3-clause-Berkeley and DEC and ISC, BSD-3-clause-Berkeley and DEC and ISC and LGPL-2.1+, BSD-3-clause-Berkeley and DEC and LGPL-2.1+, BSD-3-clause-Berkeley and ISC, BSD-3-clause-Berkeley and LGPL-2.1+, BSD-3-clause-Berkeley and LGPL-2.1+ and Univ-Coimbra, BSD-3-clause-Carnegie, BSD-3-clause-Oracle, BSD-3-clause-WIDE, BSD-like-Spencer, BSL-1.0, CORE-MATH, Carnegie, Carnegie and LGPL-2.1+, DEC, FSFAP, GPL-2, GPL-2+, GPL-2+-with-link-exception, GPL-3+, IBM, IBM and ISC, ISC, ISC and LGPL-2.1+, Inner-Net, Inner-Net and LGPL-2.1+, LGPL-2+, LGPL-2.1+, LGPL-2.1+ and GPL-2, LGPL-2.1+ and SunPro, LGPL-2.1+-with-link-exception, LGPL-3+, MIT-like-Lord, PCRE, SunPro, Unicode-DFS-2016, Univ-Coimbra, public-domain** | Shared library or loadable module used by processes in the image |
| `libc6:amd64` | 2.41-12+deb13u5 | **BSD-2-clause, BSD-2-clause or GPL-2, BSD-3-clause-Berkeley, BSD-3-clause-Berkeley and BSD-3-clause-WIDE, BSD-3-clause-Berkeley and DEC, BSD-3-clause-Berkeley and DEC and IBM and ISC, BSD-3-clause-Berkeley and DEC and ISC, BSD-3-clause-Berkeley and DEC and ISC and LGPL-2.1+, BSD-3-clause-Berkeley and DEC and LGPL-2.1+, BSD-3-clause-Berkeley and ISC, BSD-3-clause-Berkeley and LGPL-2.1+, BSD-3-clause-Berkeley and LGPL-2.1+ and Univ-Coimbra, BSD-3-clause-Carnegie, BSD-3-clause-Oracle, BSD-3-clause-WIDE, BSD-like-Spencer, BSL-1.0, CORE-MATH, Carnegie, Carnegie and LGPL-2.1+, DEC, FSFAP, GPL-2, GPL-2+, GPL-2+-with-link-exception, GPL-3+, IBM, IBM and ISC, ISC, ISC and LGPL-2.1+, Inner-Net, Inner-Net and LGPL-2.1+, LGPL-2+, LGPL-2.1+, LGPL-2.1+ and GPL-2, LGPL-2.1+ and SunPro, LGPL-2.1+-with-link-exception, LGPL-3+, MIT-like-Lord, PCRE, SunPro, Unicode-DFS-2016, Univ-Coimbra, public-domain** | Shared library or loadable module used by processes in the image |
| `libcap-ng0:amd64` | 0.8.5-4+b1 | **GPL-2+, GPL-3, LGPL-2.1+** | Shared library or loadable module used by processes in the image |
| `libcap2:amd64` | 1:2.75-10+deb13u1+b3 | **BSD-3-clause, BSD-3-clause or GPL-2, BSD-3-clause or GPL-2+, GPL-2, GPL-2+** | Shared library or loadable module used by processes in the image |
| `libcrypt1:amd64` | 1:4.4.38-1 | **LGPL-2.1-or-later overall, with BSD-3-Clause, BSD-2-Clause, 0BSD and public-domain material** | Shared library or loadable module used by processes in the image |
| `libdb5.3t64:amd64` | 5.3.28+dfsg2-9 | **Artistic or BSD-3-clause, BSD-3-clause, BSD-3-clause-fjord, GPL, GPL or Artistic, GPL-3, MIT-old, Ms-PL, Sleepycat, Sleepycat and BSD-3-clause, TCL-like, X11, zlib** | Shared library or loadable module used by processes in the image |
| `libdebconfclient0:amd64` | 0.280 | **BSD-2-Clause, BSD-2-clause, GPL-2+** | Shared library or loadable module used by processes in the image |
| `libffi8:amd64` | 3.4.8-2 | **Expat, GPL, GPL-2+, GPL-3+, MPL-1.1 or GPL-2+ or LGPL-2.1+, X11, public-domain** | Shared library or loadable module used by processes in the image |
| `libgcc-s1:amd64` | 14.2.0-19 | **GPL-3.0-or-later with the GCC Runtime Library Exception for the runtime** | Shared library or loadable module used by processes in the image |
| `libgdbm6t64:amd64` | 1.24-2 | **GFDL-NIV-1.3+, GPL-2+, GPL-3+** | Shared library or loadable module used by processes in the image |
| `libgmp10:amd64` | 2:6.3.0+dfsg-3 | **GPL-2+, GPL-2+ or LGPL-3+, GPL-3+, GPL-3+ with Bison exception, LGPL-3+** | Shared library or loadable module used by processes in the image |
| `libhogweed6t64:amd64` | 3.10.1-1 | **Expat, GAP, GPL-2, GPL-2+, GPL-3+ with Autoconf exception, LGPL-2+, LGPL-3+, LGPL-3+ or GPL-2+, public-domain** | Shared library or loadable module used by processes in the image |
| `liblastlog2-2:amd64` | 2.41.5-0+deb13u1 | **BSD-2-clause, BSD-3-clause, BSD-4-clause, BSLA, Expat, GPL-2, GPL-2+, GPL-3+, ISC, LGPL, LGPL-2+, LGPL-2.1+, LGPL-3+, public-domain** | Shared library or loadable module used by processes in the image |
| `liblz4-1:amd64` | 1.10.0-4 | **BSD-2-clause, BSD-2-clause or GPL-2+, GPL-2+** | Shared library or loadable module used by processes in the image |
| `liblzma5:amd64` | 5.8.1-1+deb13u2 | **0BSD, FSFUL, FSFULLR, GPL-2+, GPL-3.0-or-later-WITH-Autoconf-exception-macro, LGPL-2.1+, PD, PD-debian, noderivs, none, permissive-nowarranty** | Shared library or loadable module used by processes in the image |
| `libmd0:amd64` | 1.1.0-2+b1 | BSD-2-clause, BSD-2-clause-NetBSD, BSD-3-clause, BSD-3-clause-Aaron-D-Gifford, Beerware, ISC, public-domain-md4, public-domain-md5, public-domain-sha1 | Shared library or loadable module used by processes in the image |
| `libmount1:amd64` | 2.41.5-0+deb13u1 | **BSD-2-clause, BSD-3-clause, BSD-4-clause, BSLA, Expat, GPL-2, GPL-2+, GPL-3+, ISC, LGPL, LGPL-2+, LGPL-2.1+, LGPL-3+, public-domain** | Shared library or loadable module used by processes in the image |
| `libncursesw6:amd64` | 6.5+20250216-2 | BSD-3-clause, MIT/X11, X11 | Shared library or loadable module used by processes in the image |
| `libnettle8t64:amd64` | 3.10.1-1 | **Expat, GAP, GPL-2, GPL-2+, GPL-3+ with Autoconf exception, LGPL-2+, LGPL-3+, LGPL-3+ or GPL-2+, public-domain** | Shared library or loadable module used by processes in the image |
| `libpam-modules-bin` | 1.7.0-5 | **BSD-3-clause or GPL, BSD-tcp_wrappers, Beerware, GPL-2, GPL-2+, GPL-3, GPL-3+ with Bison exception, LGPL-2+, public-domain** | Shared library or loadable module used by processes in the image |
| `libpam-modules:amd64` | 1.7.0-5 | **BSD-3-clause or GPL, BSD-tcp_wrappers, Beerware, GPL-2, GPL-2+, GPL-3, GPL-3+ with Bison exception, LGPL-2+, public-domain** | Shared library or loadable module used by processes in the image |
| `libpam-runtime` | 1.7.0-5 | **BSD-3-clause or GPL, BSD-tcp_wrappers, Beerware, GPL-2, GPL-2+, GPL-3, GPL-3+ with Bison exception, LGPL-2+, public-domain** | System data or configuration |
| `libpam0g:amd64` | 1.7.0-5 | **BSD-3-clause or GPL, BSD-tcp_wrappers, Beerware, GPL-2, GPL-2+, GPL-3, GPL-3+ with Bison exception, LGPL-2+, public-domain** | Shared library or loadable module used by processes in the image |
| `libpcre2-8-0:amd64` | 10.46-1~deb13u3 | BSD-2-clause, BSD-3-clause, BSD-3-clause-Cambridge with BINARY LIBRARY-LIKE PACKAGES exception, X11, public-domain | Shared library or loadable module used by processes in the image |
| `libreadline8t64:amd64` | 8.2-6 | **GFDL-NIV-1.3+, GPL-2+, GPL-3, GPL-3+, ISC-no-attribution** | Shared library or loadable module used by processes in the image |
| `libseccomp2:amd64` | 2.6.0-2 | **LGPL-2.1** | Shared library or loadable module used by processes in the image |
| `libselinux1:amd64` | 3.8.1-1 | **GPL-2, public-domain** | Shared library or loadable module used by processes in the image |
| `libsemanage-common` | 3.8.1-1 | **GPL-2, LGPL-2.1+** | System data or configuration |
| `libsemanage2:amd64` | 3.8.1-1 | **GPL-2, LGPL-2.1+** | Shared library or loadable module used by processes in the image |
| `libsepol2:amd64` | 3.8.1-1 | **GPL-2, GPL-2+, LGPL-2.1+, Zlib** | Shared library or loadable module used by processes in the image |
| `libsmartcols1:amd64` | 2.41.5-0+deb13u1 | **BSD-2-clause, BSD-3-clause, BSD-4-clause, BSLA, Expat, GPL-2, GPL-2+, GPL-3+, ISC, LGPL, LGPL-2+, LGPL-2.1+, LGPL-3+, public-domain** | Shared library or loadable module used by processes in the image |
| `libsqlite3-0:amd64` | 3.46.1-7+deb13u2 | **GPL-2+, public-domain** | Shared library or loadable module used by processes in the image |
| `libssl3t64:amd64` | 3.5.9-1~deb13u1 | **Apache-2.0, Artistic, Artistic or GPL-1+, GPL-1+** | Shared library or loadable module used by processes in the image |
| `libstdc++6:amd64` | 14.2.0-19 | **GPL-3.0-or-later with the GCC Runtime Library Exception for the runtime** | Shared library or loadable module used by processes in the image |
| `libsystemd0:amd64` | 257.13-1~deb13u1 | **CC0-1.0, Expat, GPL-2 with Linux-syscall-note exception, GPL-2+, LGPL-2.1+, public-domain** | Shared library or loadable module used by processes in the image |
| `libtinfo6:amd64` | 6.5+20250216-2 | BSD-3-clause, MIT/X11, X11 | Shared library or loadable module used by processes in the image |
| `libudev1:amd64` | 257.13-1~deb13u1 | **CC0-1.0, Expat, GPL-2 with Linux-syscall-note exception, GPL-2+, LGPL-2.1+, public-domain** | Shared library or loadable module used by processes in the image |
| `libuuid1:amd64` | 2.41.5-0+deb13u1 | **BSD-2-clause, BSD-3-clause, BSD-4-clause, BSLA, Expat, GPL-2, GPL-2+, GPL-3+, ISC, LGPL, LGPL-2+, LGPL-2.1+, LGPL-3+, public-domain** | Shared library or loadable module used by processes in the image |
| `libxxhash0:amd64` | 0.8.3-2 | **BSD-2-clause, BSD-2-clause or GPL-2+, GPL-2+** | Shared library or loadable module used by processes in the image |
| `libzstd1:amd64` | 1.5.7+dfsg-1 | **BSD-3-clause, BSD-3-clause or GPL-2, Expat, GPL-2, zlib** | Shared library or loadable module used by processes in the image |
| `login` | 1:4.16.0-2+really2.41.5-0+deb13u1 | **BSD-2-clause, BSD-3-clause, BSD-4-clause, BSLA, Expat, GPL-2, GPL-2+, GPL-3+, ISC, LGPL, LGPL-2+, LGPL-2.1+, LGPL-3+, public-domain** | System tool, available as a separate process |
| `login.defs` | 1:4.17.4-2 | **BSD-3-clause, GPL-1, GPL-2+** | System data or configuration |
| `mawk` | 1.3.4.20250131-1 | **CC-BY-3.0, GPL-2.0-only, X11** | System tool, available as a separate process |
| `mount` | 2.41.5-0+deb13u1 | **BSD-2-clause, BSD-3-clause, BSD-4-clause, BSLA, Expat, GPL-2, GPL-2+, GPL-3+, ISC, LGPL, LGPL-2+, LGPL-2.1+, LGPL-3+, public-domain** | System tool, available as a separate process |
| `ncurses-base` | 6.5+20250216-2 | BSD-3-clause, MIT/X11, X11 | System data or configuration |
| `ncurses-bin` | 6.5+20250216-2 | BSD-3-clause, MIT/X11, X11 | System tool, available as a separate process |
| `netbase` | 6.5 | **GPL-2** | System data or configuration |
| `openssl` | 3.5.9-1~deb13u1 | **Apache-2.0, Artistic, Artistic or GPL-1+, GPL-1+** | System tool, available as a separate process |
| `openssl-provider-legacy` | 3.5.9-1~deb13u1 | **Apache-2.0, Artistic, Artistic or GPL-1+, GPL-1+** | Shared library or loadable module used by processes in the image |
| `passwd` | 1:4.17.4-2 | **BSD-3-clause, GPL-1, GPL-2+** | System tool, available as a separate process |
| `perl-base` | 5.40.1-6+deb13u1 | **CC0-1.0, Artistic, Artistic or GPL-1+, Artistic or GPL-1+ or Artistic-dist, Artistic-2, Artistic-dist, BSD-3-clause, BSD-3-clause-GENERIC, BSD-3-clause-with-weird-numbering, BSD-4-clause-POWERDOG, BZIP, DONT-CHANGE-THE-GPL, Expat, Expat or GPL-1+ or Artistic, FSFAP, GPL-1+, GPL-1+ or Artistic, GPL-1+ or Artistic or Artistic-dist, GPL-1+ or Artistic, and BSD-3-clause-GENERIC, GPL-1+ or Artistic, and BSD-4-clause-POWERDOG, GPL-1+ or Artistic, and Expat, GPL-1+ or Artistic, and Unicode, GPL-2+, GPL-2+ or Artistic, GPL-3+-WITH-BISON-EXCEPTION, LGPL-2.1, REGCOMP, REGCOMP, and GPL-1+ or Artistic, SDBM-PUBLIC-DOMAIN, TEXT-TABS, Unicode, ZLIB** | System tool, available as a separate process |
| `readline-common` | 8.2-6 | **GFDL-NIV-1.3+, GPL-2+, GPL-3, GPL-3+, ISC-no-attribution** | System data or configuration |
| `sed` | 4.9-2+deb13u1 | **BSD-4-clause-UC, BSL-1, GFDL-NIV-1.3+, GPL-3+, GPL-3+ and ISC, ISC, X11, pcre** | System tool, available as a separate process |
| `sqv` | 1.3.0-3+b2 | **LGPL-2.0-or-later** | System tool, available as a separate process |
| `sysvinit-utils` | 3.14-4 | **GPL-2.0, GPL-2.0+, GPL-3.0, LGPL-2.1+** | System tool, available as a separate process |
| `tar` | 1.35+dfsg-3.1 | **GPL-2+, GPL-3+, GPL-3+ with Bison exception, LGPL-2.1+, LGPL-3+** | System tool, available as a separate process |
| `tzdata` | 2026f-0+deb13u1 | public-domain | System data or configuration |
| `util-linux` | 2.41.5-0+deb13u1 | **BSD-2-clause, BSD-3-clause, BSD-4-clause, BSLA, Expat, GPL-2, GPL-2+, GPL-3+, ISC, LGPL, LGPL-2+, LGPL-2.1+, LGPL-3+, public-domain** | System tool, available as a separate process |
| `zlib1g:amd64` | 1:1.3.dfsg+really1.3.1-1+deb13u1 | Zlib | System tool, available as a separate process |

## Separate Compose images

### axllent/mailpit:v1.27.11

The Compose file references this separate image. The inspected digest is `sha256:e22dce5b36f93c77082e204a3942fb6b283b7896e057458400a4c88344c3df68`. The upstream application is MIT-licensed. The Alpine inventory and linked Go modules appear below, with the release lockfile evidence for the bundled frontend. Supply the applicable notices and source materials if distributing the sidecar. [Release source and licence](https://github.com/axllent/mailpit/tree/v1.27.11)

| Alpine package | Installed version | APK licence | How supplied or used |
| --- | --- | --- | --- |
| `alpine-baselayout` | 3.7.0-r0 | **GPL-2.0-only** | System data or configuration |
| `alpine-baselayout-data` | 3.7.0-r0 | **GPL-2.0-only** | System data or configuration |
| `alpine-keys` | 2.5-r0 | MIT | System data or configuration |
| `alpine-release` | 3.22.2-r0 | MIT | System data or configuration |
| `apk-tools` | 2.14.9-r3 | **GPL-2.0-only** | System tool, available as a separate process |
| `busybox` | 1.37.0-r19 | **GPL-2.0-only** | System tool, available as a separate process |
| `busybox-binsh` | 1.37.0-r19 | **GPL-2.0-only** | System tool, available as a separate process |
| `ca-certificates-bundle` | 20250911-r0 | **MPL-2.0 AND MIT** | System data or configuration |
| `libapk2` | 2.14.9-r3 | **GPL-2.0-only** | Shared library or loadable module used by processes in the image |
| `libcrypto3` | 3.5.4-r0 | Apache-2.0 | Shared library or loadable module used by processes in the image |
| `libssl3` | 3.5.4-r0 | Apache-2.0 | Shared library or loadable module used by processes in the image |
| `musl` | 1.2.5-r10 | MIT | System tool, available as a separate process |
| `musl-utils` | 1.2.5-r10 | **MIT AND BSD-2-Clause AND GPL-2.0-or-later** | System tool, available as a separate process |
| `scanelf` | 1.3.8-r1 | **GPL-2.0-only** | System tool, available as a separate process |
| `ssl_client` | 1.37.0-r19 | **GPL-2.0-only** | System tool, available as a separate process |
| `tzdata` | 2025b-r0 | Public-Domain | System data or configuration |
| `zlib` | 1.3.1-r2 | Zlib | System tool, available as a separate process |

#### Linked Go modules

The 69 modules below came from Mailpit's compiled Go build information. They are linked into its separate process. The labels come from version-specific Go module data. Where several labels are reported, check their scope against the module's licence files. The Go standard library is BSD-3-Clause with additional component notices. [Go module licence metadata](https://docs.deps.dev/api/v3/) · [Go licence](https://go.dev/LICENSE)

| Licence labels | Modules and versions |
| --- | --- |
| Apache-2.0 | `github.com/prometheus/client_model@v0.6.2`, `github.com/prometheus/common@v0.67.2`, `github.com/prometheus/procfs@v0.19.2`, `github.com/spf13/cobra@v1.10.1`, `go.yaml.in/yaml/v2@v2.4.3` |
| Apache-2.0, BSD-3-Clause | `github.com/prometheus/client_golang@v1.23.2` |
| BSD-2-Clause | `github.com/GehirnInc/crypt@v0.0.0-20230320061759-8cc1b52080c5`, `github.com/andybalholm/cascadia@v1.3.3`, `github.com/gomarkdown/markdown@v0.0.0-20250810172220-2e2c11897d1a`, `github.com/gorilla/websocket@v1.5.3`, `github.com/pkg/errors@v0.9.1`, `github.com/rwcarlsen/goexif@v0.0.0-20190401172101-9e8deecbddbd` |
| BSD-3-Clause | `github.com/PuerkitoBio/goquery@v1.10.3`, `github.com/cention-sany/utf7@v0.0.0-20170124080048-26cad61bd60a`, `github.com/google/uuid@v1.6.0`, `github.com/gorilla/css@v1.0.1`, `github.com/gorilla/mux@v1.8.1`, `github.com/kettek/apng@v0.0.0-20250827064933-2bb5f5fcf253`, `github.com/kovidgoyal/go-parallel@v1.1.1`, `github.com/munnerz/goautoneg@v0.0.0-20191010083416-a7dc8b61c822` |
| BSD-3-Clause | `github.com/remyoudompheng/bigfft@v0.0.0-20230129092748-24d4a6f8daec`, `github.com/spf13/pflag@v1.0.10`, `golang.org/x/crypto@v0.43.0`, `golang.org/x/exp@v0.0.0-20251023183803-a4bb9ffd2546`, `golang.org/x/image@v0.32.0`, `golang.org/x/mod@v0.29.0`, `golang.org/x/net@v0.46.0`, `golang.org/x/sys@v0.38.0` |
| BSD-3-Clause | `golang.org/x/text@v0.30.0`, `golang.org/x/time@v0.14.0`, `google.golang.org/protobuf@v1.36.10`, `modernc.org/mathutil@v1.7.1`, `modernc.org/memory@v1.11.0`, `modernc.org/sqlite@v1.40.0` |
| BSD-3-Clause, Apache-2.0, MIT | `github.com/klauspost/compress@v1.18.1` |
| BSD-3-Clause, MIT | `modernc.org/libc@v1.66.10` |
| MIT | `github.com/araddon/dateparse@v0.0.0-20210429162001-6b43995a97de`, `github.com/axllent/ghru/v2@v2.0.2`, `github.com/axllent/semver@v1.0.0`, `github.com/beorn7/perks@v1.0.1`, `github.com/cespare/xxhash/v2@v2.3.0`, `github.com/clipperhouse/uax29/v2@v2.3.0`, `github.com/dustin/go-humanize@v1.0.1`, `github.com/fatih/color@v1.18.0` |
| MIT | `github.com/goccy/go-yaml@v1.18.0`, `github.com/gogs/chardet@v0.0.0-20211120154057-b7413eaefb8f`, `github.com/inbucket/html2text@v1.0.0`, `github.com/jhillyerd/enmime/v2@v2.2.0`, `github.com/kovidgoyal/imaging@v1.8.5`, `github.com/leporo/sqlf@v1.4.0`, `github.com/lithammer/shortuuid/v4@v4.2.0`, `github.com/mattn/go-colorable@v0.1.14` |
| MIT | `github.com/mattn/go-isatty@v0.0.20`, `github.com/mattn/go-runewidth@v0.0.19`, `github.com/mneis/go-telnet@v0.0.0-20221017141824-6f643e477c62`, `github.com/olekukonko/cat@v0.0.0-20250911104152-50322a0618f6`, `github.com/olekukonko/errors@v1.1.0`, `github.com/olekukonko/ll@v0.1.2`, `github.com/olekukonko/tablewriter@v1.1.0`, `github.com/reiver/go-oi@v1.0.0` |
| MIT | `github.com/rivo/uniseg@v0.4.7`, `github.com/rqlite/gorqlite@v0.0.0-20250609141355-ac86a4a1c9a8`, `github.com/sirupsen/logrus@v1.9.3`, `github.com/ssor/bom@v0.0.0-20170718123548-6386211fdfcf`, `github.com/tg123/go-htpasswd@v1.2.4`, `github.com/valyala/bytebufferpool@v1.0.0`, `github.com/vanng822/css@v1.0.1`, `github.com/vanng822/go-premailer@v1.25.0` |
| MIT, BSD-3-Clause | `github.com/clipperhouse/stringish@v0.1.1` |

#### Mailpit browser bundle inputs

The 149 names below are frontend dependency candidates from the release npm lockfile, including Popper for Bootstrap. Some lockfile entries are platform or Node-only dependencies or may be eliminated at build time. Use the upstream browser bundle manifest or notices to confirm which files from those packages were embedded in the binary. Review MPL-2.0 source and notice requirements for ical.js and preserve the applicable dual-licence option for DOMPurify if conveying the bundle. [Mailpit frontend lockfile](https://github.com/axllent/mailpit/blob/v1.27.11/package-lock.json)

| Licence labels | Modules and versions |
| --- | --- |
| **(MPL-2.0 OR Apache-2.0)** | `dompurify@3.3.0` |
| Apache-2.0 | `@scarf/scarf@1.4.0`, `@swagger-api/apidom-ast@1.0.0-rc.3`, `@swagger-api/apidom-core@1.0.0-rc.3`, `@swagger-api/apidom-error@1.0.0-rc.3`, `@swagger-api/apidom-json-pointer@1.0.0-rc.3`, `@swagger-api/apidom-ns-api-design-systems@1.0.0-rc.3`, `@swagger-api/apidom-ns-arazzo-1@1.0.0-rc.3`, `@swagger-api/apidom-ns-asyncapi-2@1.0.0-rc.3` |
| Apache-2.0 | `@swagger-api/apidom-ns-json-schema-2019-09@1.0.0-rc.3`, `@swagger-api/apidom-ns-json-schema-2020-12@1.0.0-rc.3`, `@swagger-api/apidom-ns-json-schema-draft-4@1.0.0-rc.3`, `@swagger-api/apidom-ns-json-schema-draft-6@1.0.0-rc.3`, `@swagger-api/apidom-ns-json-schema-draft-7@1.0.0-rc.3`, `@swagger-api/apidom-ns-openapi-2@1.0.0-rc.3`, `@swagger-api/apidom-ns-openapi-3-0@1.0.0-rc.3`, `@swagger-api/apidom-ns-openapi-3-1@1.0.0-rc.3` |
| Apache-2.0 | `@swagger-api/apidom-parser-adapter-api-design-systems-json@1.0.0-rc.3`, `@swagger-api/apidom-parser-adapter-api-design-systems-yaml@1.0.0-rc.3`, `@swagger-api/apidom-parser-adapter-arazzo-json-1@1.0.0-rc.3`, `@swagger-api/apidom-parser-adapter-arazzo-yaml-1@1.0.0-rc.3`, `@swagger-api/apidom-parser-adapter-asyncapi-json-2@1.0.0-rc.3`, `@swagger-api/apidom-parser-adapter-asyncapi-yaml-2@1.0.0-rc.3`, `@swagger-api/apidom-parser-adapter-json@1.0.0-rc.3`, `@swagger-api/apidom-parser-adapter-openapi-json-2@1.0.0-rc.3` |
| Apache-2.0 | `@swagger-api/apidom-parser-adapter-openapi-json-3-0@1.0.0-rc.3`, `@swagger-api/apidom-parser-adapter-openapi-json-3-1@1.0.0-rc.3`, `@swagger-api/apidom-parser-adapter-openapi-yaml-2@1.0.0-rc.3`, `@swagger-api/apidom-parser-adapter-openapi-yaml-3-0@1.0.0-rc.3`, `@swagger-api/apidom-parser-adapter-openapi-yaml-3-1@1.0.0-rc.3`, `@swagger-api/apidom-parser-adapter-yaml-1-2@1.0.0-rc.3`, `@swagger-api/apidom-reference@1.0.0-rc.3`, `@swaggerexpert/cookie@2.0.2` |
| Apache-2.0 | `@swaggerexpert/json-pointer@2.10.2`, `openapi-path-templating@2.2.1`, `openapi-server-url-templating@1.3.0`, `short-unique-id@5.3.2`, `swagger-client@3.36.0`, `ts-toolbelt@9.6.0` |
| BSD-2-Clause | `apg-lite@1.0.5`, `entities@4.5.0` |
| BSD-3-Clause | `@lit-labs/ssr-dom-shim@1.4.0`, `@lit/reactive-element@2.1.1`, `highlight.js@11.11.1`, `ieee754@1.2.1`, `lit@3.3.1`, `lit-element@4.2.1`, `lit-html@3.3.1`, `ramda-adjunct@5.1.0` |
| BSD-3-Clause | `source-map-js@1.2.1` |
| ISC | `minimatch@7.4.6`, `picocolors@1.1.1` |
| MIT | `@apitools/openapi-parser@0.0.33`, `@babel/helper-string-parser@7.27.1`, `@babel/helper-validator-identifier@7.28.5`, `@babel/parser@7.28.5`, `@babel/runtime-corejs3@7.28.4`, `@babel/types@7.28.5`, `@jridgewell/sourcemap-codec@1.5.5`, `@popperjs/core@2.11.8` |
| MIT | `@tree-sitter-grammars/tree-sitter-yaml@0.7.1`, `@types/ramda@0.30.2`, `@types/trusted-types@2.0.7`, `@vue/compiler-core@3.5.24`, `@vue/compiler-dom@3.5.24`, `@vue/compiler-sfc@3.5.24`, `@vue/compiler-ssr@3.5.24`, `@vue/devtools-api@6.6.4` |
| MIT | `@vue/reactivity@3.5.24`, `@vue/runtime-core@3.5.24`, `@vue/runtime-dom@3.5.24`, `@vue/server-renderer@3.5.24`, `@vue/shared@3.5.24`, `asynckit@0.4.0`, `axios@1.13.2`, `balanced-match@1.0.2` |
| MIT | `base64-arraybuffer@1.0.2`, `base64-js@1.5.1`, `bootstrap@5.3.8`, `bootstrap-icons@1.13.1`, `bootstrap5-tags@1.7.15`, `brace-expansion@2.0.2`, `buffer@6.0.3`, `call-bind-apply-helpers@1.0.2` |
| MIT | `color-hash@2.0.2`, `combined-stream@1.0.8`, `core-js-pure@3.46.0`, `csstype@3.1.3`, `dayjs@1.11.19`, `deepmerge@4.3.1`, `delayed-stream@1.0.0`, `drange@1.1.1` |
| MIT | `dunder-proto@1.0.1`, `es-define-property@1.0.1`, `es-errors@1.3.0`, `es-object-atoms@1.1.1`, `es-set-tostringtag@2.1.0`, `estree-walker@2.0.2`, `fast-json-patch@3.1.1`, `follow-redirects@1.15.11` |
| MIT | `form-data@4.0.4`, `function-bind@1.1.2`, `get-intrinsic@1.3.0`, `get-proto@1.0.1`, `gopd@1.2.0`, `has-symbols@1.1.0`, `has-tostringtag@1.0.2`, `hasown@2.0.2` |
| MIT | `js-yaml@4.1.0`, `lodash@4.17.21`, `magic-string@0.30.21`, `marked@4.3.0`, `math-intrinsics@1.1.0`, `mime-db@1.52.0`, `mime-types@2.1.35`, `minim@0.23.8` |
| MIT | `mitt@3.0.1`, `modern-screenshot@4.6.6`, `nanoid@3.3.11`, `neotraverse@0.6.18`, `node-abort-controller@3.1.1`, `node-addon-api@8.5.0`, `node-domexception@1.0.0`, `node-fetch-commonjs@3.3.2` |
| MIT | `node-gyp-build@4.8.4`, `postcss@8.5.6`, `prismjs@1.30.0`, `process@0.11.10`, `proxy-from-env@1.1.0`, `ramda@0.30.1`, `randexp@0.5.3`, `rapidoc@9.3.8` |
| MIT | `repeat-string@1.6.1`, `ret@0.2.2`, `timezones-list@3.1.0`, `tree-sitter@0.21.1`, `tree-sitter@0.22.4`, `tree-sitter-json@0.24.8`, `ts-mixer@6.0.4`, `types-ramda@0.30.1` |
| MIT | `unraw@3.0.0`, `vue@3.5.24`, `vue-css-donut-chart@2.1.0`, `vue-router@4.6.3`, `web-streams-polyfill@3.3.3`, `web-tree-sitter@0.24.5`, `xml-but-prettier@1.0.1` |
| **MPL-2.0** | `ical.js@2.2.1` |
| Python-2.0 | `argparse@2.0.1` |

## Delivery and agreement review

Copyleft and unverified declarations in the package inventories are shown in bold. Terms shown as alternatives must be evaluated using the licence selected for the copy being delivered. The inventories identify installed distributions and separately visible assets. The release work still includes tracing statically linked vendor code and obtaining notices and any corresponding source for the exact distributed binaries.

- Keep third-party copyright and licence texts and any applicable NOTICE files in the materials supplied to the client. A proprietary application can accompany permissive components under their separate terms. The default Dockerfile copies application directories and package metadata. Supply the root proprietary notice and any additional distribution materials alongside the image.
- Every default image contains GPL and LGPL tools or libraries from Debian. Delivery of a copy to a client's server can trigger obligations even when the recipient is one client. Match exact Debian binary versions to corresponding source and use the delivery mechanism each applicable licence permits. Preserve recipient rights, including applicable LGPL replacement or relinking rights. Review the boundary between the proprietary application and each copyleft component. [GNU GPLv3, §§5–6](https://www.gnu.org/licenses/gpl-3.0.html) · [GPL FAQ on aggregation](https://www.gnu.org/licenses/gpl-faq.html#MereAggregation) · [GNU LGPLv3](https://www.gnu.org/licenses/lgpl-3.0.html)
- certifi carries MPL-2.0. For a transfer of an executable form of MPL-covered material, tell the recipient how to obtain the covered source for the distributed version. File-level MPL obligations apply to covered files and modifications. [certifi source release](https://pypi.org/project/certifi/2026.11.20/#files) · [Mozilla MPL FAQ](https://www.mozilla.org/en-US/MPL/2.0/FAQ/)
- For base-image copyleft, use the exact corresponding source and preserve the applicable rights if you deliver the image, choose a different base and re-audit it, or have the client obtain an independently supplied base and review what you still convey. For MPL-covered components, provide covered source access and licence notices, or choose compatible substitutes if necessary. A service boundary can limit which artifacts are transferred. An unverified licence needs confirmation from its rights holder, replacement, or omission from the client delivery.
- Counsel should confirm that Jaime Calvente is the contracting licensor, who owns contributions, what installation, staff and service-provider access the agreement permits, and how copying, backups, resale and reverse engineering are limited. Keep the written-agreement and applicable-law exceptions, including mandatory interoperability or other local-law rights. Set warranty and liability in the client agreement. [EU Software Directive, Articles 5–6 and 8](https://eur-lex.europa.eu/eli/dir/2009/24/oj/eng)
- Counsel should review the effect of prior MIT grants for versions already distributed, the source notices for the native wheels, and the pass-through terms if the client delivery includes EmbeddingGemma or access to it.
