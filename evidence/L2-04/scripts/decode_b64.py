import base64, sys, re
raw = open(sys.argv[1], 'rb').read()
# strip anything not base64 alphabet (ssh banner/CRLF/whitespace)
txt = re.sub(rb'[^A-Za-z0-9+/=]', b'', raw)
d = base64.b64decode(txt)
open(sys.argv[2], 'wb').write(d)
print('decoded', len(d), d[:4])