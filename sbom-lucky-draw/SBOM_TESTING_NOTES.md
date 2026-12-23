# SBOM Testing Notes

## Intentionally Interesting Dependencies

### Python (`python/requirements.txt`)
| Package            | Reason                                      |
|--------------------|---------------------------------------------|
| `psycopg2-binary`  | Native C extension / binary wheel           |
| `numpy`            | Heavy native scientific library             |
| `Pillow`           | Native image lib; long CVE history          |
| `cryptography`     | Native crypto + deep transitive tree        |
| `requests` + `urllib3` | Classic HTTP stack, historical CVEs     |
| Many others        | >20 direct deps for volume testing          |

### Node.js (`nodejs/package.json`)
| Package            | Reason                                      |
|--------------------|---------------------------------------------|
| `lodash@4.17.20`   | **Older version** with known prototype pollution CVEs (CVE-2019-10744, CVE-2020-28500, CVE-2021-23337) |
| `sharp`            | Native binary (libvips)                     |
| `bcrypt`           | Native addon                                |
| `prisma` / `@prisma/client` | Generates client + deep tree         |
| Many middleware    | Express ecosystem volume                    |

### Go (`go/go.mod`)
| Module                       | Reason                          |
|------------------------------|---------------------------------|
| `gin` + middleware           | Popular web stack               |
| `gorm` + postgres driver     | ORM + driver                    |
| `golang.org/x/crypto`        | Crypto primitives               |
| Multiple indirects via `go mod` | Tests Go module SBOM fidelity |

## Suggested Comparison Workflow

1. **Source SBOM**
   ```bash
   make sbom-all
   ```

2. **Image SBOM** (after `make up`)
   ```bash
   make sbom-images
   ```

3. **Vulnerability scan**
   ```bash
   trivy fs ./python
   trivy fs ./nodejs
   trivy fs ./go
   trivy image sbom-lucky-draw-python-api
   # etc.
   ```

4. **Metrics to record**
   - # of components (direct + transitive)
   - Max dependency depth
   - # of CVEs found vs known planted ones
   - License fields populated vs "NOASSERTION" / missing
   - Whether native/shared libraries appear
   - Consistency between source SBOM and image SBOM

## Expected Observations

- **Node.js**: Usually the densest tree; older lodash should surface CVEs clearly.
- **Python**: Good native coverage with numpy/Pillow/psycopg2; license metadata varies.
- **Go**: Cleanest / most reproducible via modules; fewer "phantom" deps; binary scan via `go version -m` is excellent.

## Default Credentials (all languages)

- Admin: `admin` / `admin123`
- DB: `lucky` / `lucky` / database `lucky_draw`
