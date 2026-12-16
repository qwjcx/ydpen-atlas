P=/userdisk/secondary/miniapp/data/mini_app/pkg
cd $P && find . -type f \( -name '*.js.bin' -o -name 'manifest.json' \) | tar -cf - -T - 2>/dev/null