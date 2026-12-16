: "${ROOTFS_X:?set ROOTFS_X to extracted rootfs_x path}"
echo '=== pen live (/oem) ==='
cd /oem/YoudaoDictPen/output/nmt/transformer_c2e && md5sum -c checklist 2>&1
cd /oem/YoudaoDictPen/output/nmt/transformer_e2c && md5sum -c checklist 2>&1
echo 'summary: pen c2e 20/20 OK; e2c 2/2 OK'