#!/usr/bin/env bash
# Self-contained manual fetcher using curl + jq (no Python deps).
# Reads sources_manuals.yaml (or hardcoded array below for portability) and
# downloads every PDF to data/raw/manuals/<vendor-slug>/<title-slug>.pdf with
# a .meta.json sidecar describing vendor, model, URL, sha256, size.
#
# Use this when you do not want to wait for `uv sync`. The Python fetcher
# (scripts/fetch_manuals.py) has identical output layout — both write into
# the same data/raw/manuals/ tree.

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST_ROOT="${ROOT}/data/raw/manuals"
UA="Mozilla/5.0 (compatible; TribalForgeResearchBot/0.1)"

mkdir -p "${DEST_ROOT}"

slugify() {
  printf "%s" "$1" \
    | tr '[:upper:]' '[:lower:]' \
    | sed -E 's/[^a-z0-9._-]+/-/g; s/^-+|-+$//g'
}

sha256_file() {
  if command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$1" | awk '{print $1}'
  else
    sha256sum "$1" | awk '{print $1}'
  fi
}

# Each line: machine_kind|vendor|model|title|url
ENTRIES=(
  "pump|Grundfos|CR/CRI/CRN|Grundfos CR CRI CRN Installation and Operating Instructions NA|https://net.grundfos.com/Appl/ccmsservices/public/revisions/Grundfosliterature-3929721_16694243.pdf"
  "pump|Grundfos|CR 1-3-5 service|Grundfos CR 1 CR 3 CR 5 Service Instructions|https://www.grundfos.com/content/dam/local/no-no/page-assets/support/techical-support/teknisk-selvhjelp/documents/teknisk-selvhjelp-vannforsyning/cr-service/Grundfosliterature-79597.pdf"
  "pump|Grundfos|CR 10-15-20 service|Grundfos CR CRI CRN 10 15 20 Service Instructions|https://www.grundfos.com/content/dam/local/no-no/page-assets/support/techical-support/teknisk-selvhjelp/documents/teknisk-selvhjelp-vannforsyning/cr-service/Grundfosliterature-79846.pdf"
  "pump|Goulds Pumps|3196 i-FRAME|Goulds 3196 i-FRAME ANSI Process Pump IOM|https://www.ifcpump.com/files/product/3196iframe_IOM.pdf"
  "pump|Goulds Pumps|3196 product data|Goulds 3196 i-FRAME ANSI Process Pump Product Data|https://www.lenntech.com/Data-sheets/Goulds-3196-L.pdf"
  "cnc|Haas|Mill VF TM Mini 2009|Haas Mill Operator Manual 96-8000 Rev Y 2009|https://www.haascnc.com/content/dam/haascnc/en/service/manual/operator/english---mill-operator's-manual---2009.pdf"
  "cnc|Haas|Mill VF TM Mini 2012|Haas Mill Operator Manual 96-8000 Rev AP 2012|https://www.haascnc.com/content/dam/haascnc/en/service/manual/operator/english---mill-operator's-manual---2012.pdf"
  "cnc|Haas|Mill NGC 2023|Haas Mill Operator Manual Interactive 2023 NGC|https://www.haascnc.com/content/dam/haascnc/en/service/manual/operator/english_mill_interactive_manual_print_version_2023.pdf"
  "cnc|Haas|Lathe SL Series 2008|Haas Lathe Operator Manual 96-8700 2008|https://www.haascnc.com/content/dam/haascnc/en/service/manual/operator/english---lathe-operator's-manual---2008.pdf"
  "cnc|Haas|Lathe NGC 2017|Haas Lathe NGC Operator Manual 2017|https://www.haascnc.com/content/dam/haascnc/en/service/manual/operator/english---lathe-ngc---operator's-manual---2017.pdf"
  "cnc|Haas|Lathe NGC 2023|Haas Lathe Operator Manual Interactive 2023 NGC|https://www.haascnc.com/content/dam/haascnc/en/service/manual/operator/english_lathe_interactive_manual_print_version_2023.pdf"
  "cnc|Haas|VF-2 UFL mirror|Haas VF-2 Operator Manual UFL mirror|https://web.mae.ufl.edu/designlab/TA/Manuals/Haas%20VF-2%20Operator%20Manual.pdf"
  "cnc|Fanuc|30i 31i 32i Model A Programming|Fanuc Series 30i 31i 32i Model A Common Programming Manual|https://irp-cdn.multiscreensite.com/23c016fc/files/uploaded/FANUC-30i-63944EN_03-ProgManual.pdf"
  "cnc|Fanuc|R-30iB Mate Robot|Fanuc Robot Series R-30iB Mate Plus Maintenance Manual|https://www.haascnc.com/content/dam/haascnc/en/service/reference/fanuc-manuals/Fanuc%20Robot%20Series%20R-30iB%20Mate%20+%20Mate%20Plus%20Maintenance%20Manual.pdf"
  "hvac|Carrier|30XA Operations|Carrier 30XA Air-Cooled Liquid Chiller Controls Startup Operation Service Troubleshooting|https://chillers.com/wp-content/uploads/2019/04/Carrier-Chiller-30XA-Operations-Manual.pdf"
  "hvac|Carrier|30XA IOM|Carrier 30XA Air-Cooled Screw Chillers IOM|https://www.shareddocs.com/hvac/docs/1013/Public/05/13452-76-07022015.pdf"
  "hvac|Carrier|30XA Controls|Carrier 30XAS XA XA-ZE XB XBP XW XW-ZE Controls Manual 2018|https://www.carrier.com/commercial/en/ae/media/13453_CONTROL_03_2018_30XAS_XA_XA-ZE_XB_XBP_XW_XW-ZE_tcm478-51332.pdf"
  "compressor|Atlas Copco|GA 90-160 VSD+|Atlas Copco GA 90 to 160 VSD Plus Oil-Injected Rotary Screw Compressors|https://www.atlascopco.com/content/dam/atlas-copco/compressor-technique/oil-free-air/documents/GA%2090+%20-%20160%20(VSD+)_EN.pdf"
  "compressor|Atlas Copco|GA 5-18 VSD|Atlas Copco GA 5-18 VSD Oil-Injected Screw Compressor Instruction|https://aircompressors.com/assets/29/24/29244a2f-2265-4515-991c-a73e0febf1d9/GA%205-%2018%20VSD%20Oil-injected%20Screw%20Compressor%20Manual.pdf"
)

n_ok=0
n_err=0
echo "Fetching ${#ENTRIES[@]} manuals to ${DEST_ROOT}"

for entry in "${ENTRIES[@]}"; do
  IFS='|' read -r machine_kind vendor model title url <<< "$entry"
  vendor_slug="$(slugify "${vendor}")"
  title_slug="$(slugify "${title}")"
  dest_dir="${DEST_ROOT}/${vendor_slug}"
  mkdir -p "${dest_dir}"
  pdf_path="${dest_dir}/${title_slug}.pdf"
  meta_path="${pdf_path}.meta.json"

  if [[ -f "${pdf_path}" && -s "${pdf_path}" ]]; then
    echo "  SKIP exists: ${pdf_path}"
    continue
  fi

  echo "  GET  ${url}"
  http_code=$(curl -sSL -o "${pdf_path}" -w "%{http_code}" --max-time 300 \
    -A "${UA}" \
    -H "Accept: application/pdf, */*" \
    "${url}" || echo "000")

  if [[ "${http_code}" != "200" ]] || [[ ! -s "${pdf_path}" ]]; then
    echo "    ERR http=${http_code}, removing partial"
    rm -f "${pdf_path}"
    n_err=$((n_err + 1))
    continue
  fi

  # Sanity check %PDF magic.
  magic=$(head -c 4 "${pdf_path}" | LC_ALL=C tr -d '\0' || true)
  if [[ "${magic}" != "%PDF" ]]; then
    echo "    ERR not a PDF (magic=${magic}), removing"
    rm -f "${pdf_path}"
    n_err=$((n_err + 1))
    continue
  fi

  size_bytes=$(wc -c < "${pdf_path}" | tr -d ' ')
  sha=$(sha256_file "${pdf_path}")

  cat > "${meta_path}" <<JSON
{
  "machine_kind": "${machine_kind}",
  "vendor": "${vendor}",
  "model": "${model}",
  "title": "${title}",
  "url": "${url}",
  "kind": "pdf",
  "sha256": "${sha}",
  "size_bytes": ${size_bytes},
  "fetched_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)"
}
JSON

  echo "    OK   size=${size_bytes}  sha=${sha:0:12}..."
  n_ok=$((n_ok + 1))
done

echo ""
echo "Done. OK=${n_ok} ERR=${n_err}"
exit $(( n_err > 0 ? (n_ok == 0 ? 1 : 0) : 0 ))
