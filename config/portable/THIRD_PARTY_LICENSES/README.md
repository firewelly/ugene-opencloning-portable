# Third-party licenses

This portable package redistributes or bundles the following third-party components:

| Component | Version | License | License text |
|---|---|---|---|
| UGENE | 53.1 (modified portable build) | GPL-2.0 | `../UGENE/LICENSE.txt`, `../UGENE/LICENSE.3rd_party.txt` |
| OpenCloning | 3.5.0 | MIT | `OpenCloning-LICENSE.txt` |
| Python (python-build-standalone) | 3.12.16 | PSF License | https://docs.python.org/3/license.html |
| pydna, biopython, primer3-py, fastapi, starlette, uvicorn, pydantic, mcp, sqlalchemy, psycopg and other Python packages | see runtime metadata | respective open-source licenses | package metadata under `UGENE/opencloning/runtime/python/Lib/site-packages/*.dist-info` |

Notes:
- UGENE is GPL-2.0. This package is a community-modified portable build based on the official
  UGENE 53.1 Windows portable release; it is not an official UniPro/UGENE release.
- OpenCloning is MIT-licensed; its copyright and permission notice is reproduced in
  `OpenCloning-LICENSE.txt`.
- Geneious is a trademark of its respective owner; the Geneious-style annotation color theme
  is an approximate, unofficial preset for migration convenience and is not affiliated with or
  endorsed by Geneious.
