.PHONY: up down build sbom-python sbom-nodejs sbom-go sbom-images clean logs

up:
	docker compose up -d --build

down:
	docker compose down

build:
	docker compose build

logs:
	docker compose logs -f

# --- SBOM generation helpers (requires syft installed) ---

sbom-python:
	@echo "=== Python source SBOM ==="
	syft dir:./python -o cyclonedx-json > sbom-python-source.cdx.json || true
	@echo "Written sbom-python-source.cdx.json"

sbom-nodejs:
	@echo "=== Node.js source SBOM ==="
	syft dir:./nodejs -o cyclonedx-json > sbom-nodejs-source.cdx.json || true
	@echo "Written sbom-nodejs-source.cdx.json"

sbom-go:
	@echo "=== Go source SBOM ==="
	syft dir:./go -o cyclonedx-json > sbom-go-source.cdx.json || true
	@echo "Written sbom-go-source.cdx.json"

sbom-images:
	@echo "=== Docker image SBOMs ==="
	syft docker:sbom-lucky-draw-python-api -o cyclonedx-json > sbom-python-image.cdx.json || true
	syft docker:sbom-lucky-draw-nodejs-api -o cyclonedx-json > sbom-nodejs-image.cdx.json || true
	syft docker:sbom-lucky-draw-go-api -o cyclonedx-json > sbom-go-image.cdx.json || true
	@echo "Image SBOMs written"

# Generate all source SBOMs
sbom-all: sbom-python sbom-nodejs sbom-go

clean:
	rm -f sbom-*.json
	docker compose down -v
