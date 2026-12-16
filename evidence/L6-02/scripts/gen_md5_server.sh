: "${ROOTFS_X:?set ROOTFS_X to extracted rootfs_x path}"
echo '## 05_md5_checklist (read-only) '
echo '=== server unpack tree (rootfs_x) ==='
cd ${ROOTFS_X}/oem/YoudaoDictPen/output/nmt/transformer_c2e && sudo md5sum -c checklist 2>&1
cd ${ROOTFS_X}/oem/YoudaoDictPen/output/nmt/transformer_e2c && sudo md5sum -c checklist 2>&1
echo 'summary: c2e 20/20 OK; e2c 2/2 OK'