"""Downscale the textures inside a .glb (pet models): python3 shrink_glb.py in.glb out.glb [size]
Opaque textures become `size` px JPEG (default 1024), textures with alpha 512 px PNG; geometry,
skins and animations are copied unchanged."""
import json,struct,sys,io
from PIL import Image
src,dst=sys.argv[1],sys.argv[2]
MAX=int(sys.argv[3]) if len(sys.argv)>3 else 1024
d=open(src,'rb').read()
jl=struct.unpack('<I',d[12:16])[0]
j=json.loads(d[20:20+jl])
off=20+jl
bl=struct.unpack('<I',d[off:off+4])[0]
bin_=d[off+8:off+8+bl]
# which texture is used how
use={}
for m in j['materials']:
    pbr=m.get('pbrMetallicRoughness',{})
    for k,t in (('base',pbr.get('baseColorTexture')),('mr',pbr.get('metallicRoughnessTexture')),('normal',m.get('normalTexture')),('occ',m.get('occlusionTexture')),('emis',m.get('emissiveTexture'))):
        if t: use.setdefault(j['textures'][t['index']]['source'],[]).append(k)
print('uses',use, 'alphaMode',[m.get('alphaMode') for m in j['materials']])
new=bytearray(); views=[]
img_views={im['bufferView']:i for i,im in enumerate(j['images'])}
for vi,v in enumerate(j['bufferViews']):
    chunk=bin_[v.get('byteOffset',0):v.get('byteOffset',0)+v['byteLength']]
    if vi in img_views:
        ii=img_views[vi]
        im=Image.open(io.BytesIO(chunk)); print(' img',ii,im.size,im.mode,use.get(ii))
        alpha = im.mode in('RGBA','LA') and im.getextrema()[-1][0]<250
        size=min(512,MAX) if alpha else MAX
        im=im.resize((size,size),Image.LANCZOS) if max(im.size)>size else im
        b=io.BytesIO()
        if alpha:
            im.save(b,'PNG',optimize=True); j['images'][ii]['mimeType']='image/png'
        else:
            im.convert('RGB').save(b,'JPEG',quality=88); j['images'][ii]['mimeType']='image/jpeg'
        chunk=b.getvalue()
    while len(new)%4: new+=b'\0'
    v['byteOffset']=len(new); v['byteLength']=len(chunk); new+=chunk
while len(new)%4: new+=b'\0'
j['buffers'][0]['byteLength']=len(new)
js=json.dumps(j,separators=(',',':')).encode()
while len(js)%4: js+=b' '
out=b'glTF'+struct.pack('<II',2,12+8+len(js)+8+len(new))+struct.pack('<I',len(js))+b'JSON'+js+struct.pack('<I',len(new))+b'BIN\0'+bytes(new)
open(dst,'wb').write(out); print(dst,len(out))
