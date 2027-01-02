#!/bin/sh
# The archive people download: public/ plus the built program -> KIB_DOWNLOAD (the site of Knowledge Index)
set -e
cd "$(dirname "$0")/.."; V=$(sed -n 's/.*VERSION: str = "\([^"]*\)".*/\1/p' *.blood | head -1); V=${V:?no VERSION}
T=$(mktemp -d); mkdir $T/ki-blood; cp public/Dockerfile public/compose.blood.yml public/setup.sh public/README.md public/NOTICES.md LICENSE LICENSE-ADDONS $T/ki-blood/; cp out-kib $T/ki-blood/kib; cp -r skills $T/ki-blood/
O=${KIB_DOWNLOAD:-../knowledge-index-pg/docs/public/download}; mkdir -p $O; N=ki-blood-$V-linux-x64.tar.gz
tar --owner=0 --group=0 --numeric-owner --sort=name -C $T -czf $O/$N ki-blood; (cd $O && sha256sum $N > $N.sha256 && cat $N.sha256); rm -r $T
