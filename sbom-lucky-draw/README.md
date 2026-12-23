# SBOM Comparison Project: Lucky Draw System

This multi-language project implements a simple **Lucky Draw** system to compare Software Bill of Materials (SBOM) quality, completeness, and accuracy across different package ecosystems.

## Objective

Generate and compare SBOMs from:
- **Python** (pip / Poetry-style requirements)
- **Node.js** (npm)
- **Go** (Go Modules)

Evaluate:
- Direct vs transitive dependency coverage
- Detection of known vulnerable packages (CVEs)
- License information completeness
- Native/binary dependency handling
- Multi-module aggregation
- Build artifact (Docker image) scanning

## Business Logic (Simple Lucky Draw)

- Users can register and login (JWT auth)
- Users enter a draw (prize pool)
- System randomly selects a winner
- Admin can view draw history and winners
- REST API + optional minimal web UI

## Project Structure

```
sbom-lucky-draw/
├── python/          # FastAPI + SQLAlchemy + psycopg2
├── nodejs/          # Express + Prisma + many npm packages
├── go/              # Gin + GORM
├── docker-compose.yml
├── Makefile
└── README.md
```

Each language has multi-module structure (`api/`, `core/`, `worker/`) to test SBOM aggregation.

## Deliberate Dependency Choices (for SBOM testing)

### Python
- >25 direct dependencies
- Deep transitive chains (via FastAPI, SQLAlchemy, Pydantic, etc.)
- Native binary: `psycopg2-binary`, `numpy`, `Pillow`
- Known CVE example: older `Pillow` / `urllib3` / `requests` style (pinned versions noted)
- Some packages with sparse license metadata

### Node.js
- Many direct deps + deep npm tree
- Native: `bcrypt`, `sharp` (optional)
- Known issues: older `lodash` for prototype pollution CVE testing
- License variety (MIT, Apache, ISC, unknown)

### Go
- Multiple modules
- CGO potential (via some drivers)
- Known vulnerable modules can be pinned for testing

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Make
- (Optional) Language runtimes for local dev

### Run everything with Docker

```bash
make up
```

This starts PostgreSQL + all three language services.

### Generate SBOMs (examples)

```bash
# Using Syft
make sbom-python
make sbom-nodejs
make sbom-go

# Or scan Docker images
make sbom-images
```

### Local development

See language-specific READMEs inside each folder.

## Comparison Methodology

1. Generate CycloneDX / SPDX SBOMs from source (lockfiles / go.mod / requirements)
2. Generate SBOMs from built Docker images
3. Run vulnerability scanners (Trivy, Grype, osv-scanner)
4. Compare:
   - Number of components reported
   - Transitive depth captured
   - CVE detection rate
   - License completeness
   - Native library visibility

## Notes for SBOM Tooling

Recommended tools:
- [Syft](https://github.com/anchore/syft)
- [Trivy](https://github.com/aquasecurity/trivy)
- [Grype](https://github.com/anchore/grype)
- [osv-scanner](https://github.com/google/osv-scanner)
- CycloneDX tools for each ecosystem

---

**Disclaimer**: Some dependency versions are intentionally older or chosen to surface known CVEs / incomplete metadata for testing purposes. Do **not** use this project in production without upgrading packages.
