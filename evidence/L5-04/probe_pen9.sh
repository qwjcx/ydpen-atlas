cd /userdisk/uresource/localdict; ls -la dictpen-jc-dictV2.dat dictpen-cj-dictV2.dat dictpen-longchaockV2.dat dictpen-longchaokcV2.dat dictpen-jc-mapV2.dat patchV2.bin 2>&1
ls | wc -l
echo '== patchV2 =='
ls -la | grep -i '^.*patchV2.bin' | head