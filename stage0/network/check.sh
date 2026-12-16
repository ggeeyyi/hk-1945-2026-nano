#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
command -v curl >/dev/null
{
  printf 'started_utc\turl\thttp_status\tseconds\tssl_verify_result\tcurl_exit\n'
  for url in https://github.com/EL4CTEO/blender-skills https://registry.npmjs.org/ https://pypi.org/ https://data.gov.hk/
  do
    printf '%s\t%s\t' "$(date -u +%FT%TZ)" "$url"
    rc=0
    curl --disable --silent --head --proto '=https' --connect-timeout 8 --max-time 15 \
      --output /dev/null --write-out '%{http_code}\t%{time_total}\t%{ssl_verify_result}' "$url" || rc=$?
    printf '\t%d\n' "$rc"
  done
} > head.tsv
cat head.tsv
