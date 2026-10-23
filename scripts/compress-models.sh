#!/bin/sh
# meshopt-compress every GLB in public/models (and public/models/people) in place (drei's useGLTF decodes meshopt). Run after Blender exports.
set -e
cd "$(dirname "$0")/.."
for f in public/models/*.glb public/models/people/*.glb; do
  if node -e "const b=require('fs').readFileSync('$f');const j=JSON.parse(b.slice(20,20+b.readUInt32LE(12)));process.exit((j.extensionsUsed||[]).includes('EXT_meshopt_compression')?0:1)"; then
    echo "skip  $f (already meshopt)"; continue
  fi
  tmp="$f.tmp.glb"
  npx --no-install gltf-transform meshopt "$f" "$tmp" --level high >/dev/null
  mv "$tmp" "$f"
  echo "done  $f ($(wc -c < "$f" | tr -d ' ') bytes)"
done
