"""A8 placement experiment. Run at Via root with NumPy and Pillow."""
import hashlib, io, json, os, shutil, struct, subprocess, sys, tempfile, time
from pathlib import Path
import numpy as np
from PIL import Image

root = Path.cwd()
parent = root / "target/a8-world"
parent.mkdir(parents=True, exist_ok=True)
work = Path(tempfile.mkdtemp(prefix="run-", dir=parent))
env = dict(os.environ, VIA_CONFIG_DIR=str(work / "profile"), PYTHONDONTWRITEBYTECODE="1")
via = root / "target/release/via"
def call(*args):
    r = subprocess.run([via, *args], env=env, capture_output=True, text=True)
    if r.returncode:
        print(args, r.stdout, r.stderr)
        raise SystemExit(r.returncode)
    return r.stdout.strip()
def sha(data):
    return hashlib.sha256(data).hexdigest()
def dump(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")

# A new tile drawing. 2.5 mm per texel, local U east, V down the page.
j,i = np.indices((480,768))
x,y = (i+.5)*2.5-960, 600-(j+.5)*2.5
r = np.hypot(x,y)
protected = r < 225
noise = np.random.default_rng(155).normal(0,4,x.shape)
tile = np.minimum(i%96,j%96) >= 2
body = np.where(tile[:,:,None], [205,177,135], [66,70,69]) + noise[:,:,None]
body += np.where(((i//96+j//96)%2)[:,:,None], -10, 5)
a = np.arctan2(y,x)
star = (r < 44 + 132*np.abs(np.cos(a*4))**7) & (r >= 29)
badge = np.where(((r>205)|(np.abs(r-183)<4)|star|(r<21))[:,:,None],
                 [246,213,134], [28,72,83])
spill = ((x-420-57*np.sin(y/83))**2/190**2+(y+65)**2/330**2 < 1)
def drawing(openness, old):
    tile_rgb = body - openness[:,:,None] * [101,81,50]
    if old:
        tile_rgb -= spill[:,:,None] * [27,55,57]
    return np.uint8(np.clip(np.where(protected[:,:,None],badge,tile_rgb),0,255))

# Each box has identical geometry, normals and UVs across all pad finishes.
def model(rgb):
    parts, views, acc = [], [], []
    def add(data):
        views.append(dict(buffer=0,byteOffset=sum(map(len,parts)),byteLength=len(data)))
        parts.append(data+b'\0'*(-len(data)%4))
        return len(views)-1
    v = [[u*.96,h,w*.6] for h in (0,.12) for u,w in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    p, n, uv = [], [], []
    for ids, normal in [([4,7,6,5],[0,1,0]),([0,1,2,3],[0,-1,0]),([0,4,5,1],[0,0,-1]),
                        ([1,5,6,2],[1,0,0]),([2,6,7,3],[0,0,1]),([3,7,4,0],[-1,0,0])]:
        for q in [0,1,2,0,2,3]:
            p.append(v[ids[q]])
            n.append(normal)
            uv.append([[0,0],[0,1],[1,1],[1,0]][q])
    for values in (p,n,uv):
        f = np.asarray(values,dtype="<f4")
        acc.append(dict(bufferView=add(f.tobytes()),componentType=5126,count=len(f),
                        type="VEC"+str(f.shape[1]),min=np.min(f,0).tolist(),max=np.max(f,0).tolist()))
    geom = sha(b"".join(parts))
    image = io.BytesIO()
    Image.fromarray(rgb).save(image,format="PNG",compress_level=2)
    image_view = add(image.getvalue())
    binary = b"".join(parts)
    doc = dict(asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0)],
               meshes=[dict(primitives=[dict(attributes=dict(POSITION=0,NORMAL=1,TEXCOORD_0=2),material=0)])],
               materials=[dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicFactor=0,roughnessFactor=.83))],
               textures=[dict(source=0)],images=[dict(bufferView=image_view,mimeType="image/png")],
               buffers=[dict(byteLength=len(binary))],bufferViews=views,accessors=acc)
    b = json.dumps(doc,separators=(",",":")).encode()
    b += b' '*(-len(b)%4)
    return struct.pack("<4s3I4s",b'glTF',2,28+len(b)+len(binary),len(b),b'JSON')+b+struct.pack("<I4s",len(binary),b'BIN\0')+binary, geom

def scene(path, shift, lift, owner, ids, skins, drift=False):
    path.mkdir(parents=True,exist_ok=True)
    models=path/"models"
    models.mkdir(exist_ok=True)
    pack='root = "models"\n[material.earth]\ncolour = [0.08,0.09,0.10]\n'
    world='''name="landing"
extent=[-6,-6,6,6]
resolution=1
pack="pack.toml"
[field.height]
role="surface"
base=0
[field.ground]
role="material"
type="weights"
[field.ground.then.earth]
paint="earth"
'''
    for asset,skin in skins.items():
        # Stronger stable-slot control: reuse the same GLB path across asset IDs.
        source = "stock" if skin == stock else "changed"
        (models/(source+".glb")).write_bytes(skin)
        sink = .02 if drift and asset == "changed" else 0
        pack+=f'\n[asset.{asset}]\nfile="{source}.glb"\npivot="origin"\nsink={sink}\n'
    for place,cx,asset in [("left",-2200,ids[0]),("plain",2200,ids[2])]:
        world+=f'\n[instance.{place}]\nasset="{asset}"\nat=[{cx/1000},0]\nface=180\n'
    for key,cx in (("west",-2200),("east",0)):
        z=2.62+(lift if owner==key else 0)/1000
        at=(cx-390+(shift if owner==key else 0))/1000
        pack+=f'\n[asset.{key}]\nprimitive="box"\nsize=[0.96,1.2,0.08]\nsolidity="none"\nsink={-z}\n'
        world+=f'\n[instance.shade_{key}]\nasset="{key}"\nat=[{at},0]\n'
    world+=f'''
[step.row]
when="generate"
command=["python","-m","viasdk","steps/row.py"]
worker=true
params={{pad="{ids[1]}",first=-2200,pitch=2200}}
'''
    (path/"steps").mkdir(exist_ok=True)
    (path/"steps/row.py").write_text('def generate(step):\n    p = step.params\n    step.out.instance("middle", p["pad"], (p["first"] + p["pitch"], 0), face=180)\n')
    (path/"world.toml").write_text(world)
    (path/"pack.toml").write_text(pack)
    call("pack","accept",path/"pack.toml")
    call("pack","check",path/"pack.toml")
    call("trust",path/"world.toml","--yes","--sdk",root/"sdk/python")
    d=path/"build"
    call("build",path/"world.toml","--out",d,"--store",work/"store","--sdk",root/"sdk/python")
    call("check",d)
    m=json.loads((d/"manifest.json").read_text())
    names=(d/"instances/names.txt").read_text().splitlines()
    rows={}
    for c in m["chunks"]:
        for key,(start,count) in c.get("instances",{}).items():
            for k in range(start,start+count):
                rec={col:np.load(d/("instances/"+col+".npy"))[k].item() for col in ("x","y","z","face","scale","tint")}
                rows[names[k]]=dict(rec,asset=key,bounds=m["assets"][key]["bounds"])
    return m,rows

call("config","program","python",root/"sdk/python/.venv/bin/python")
def rays(x0,gap):
    return sum(weight*((x+gap*slope < x0-480)|(x+gap*slope > x0+480))
               for slope,weight in ((-.096,1),(-.048,2),(0,1)))/4
original=drawing(rays(-390,2500),True)
stock,signature=model(original)
common=["stock"]*3

names = ("left","row#middle","plain")
pairs = {"left":"shade_west","row#middle":"shade_east"}
def read_cover(rows,pad,selector):
    if selector.get(pad) not in rows:
        raise ValueError("missing blocker for "+pad)
    point, blocker = rows[pad], rows[selector[pad]]
    if (point["face"] != 180000 or blocker["face"] != 0 or point["y"] != blocker["y"]
        or point["scale"] != 1 or blocker["scale"] != 1 or blocker["bounds"] != [-.48,-.6,0,.48,.6,.08]
        or point["bounds"] != [-.96,-.6,0,.96,.6,.12]):
        raise ValueError("outside the two full-depth rectangles")
    return blocker["x"]-point["x"], round(1000*(blocker["z"]-point["z"]-point["bounds"][5]))

def facts(m,rows):
    return {key:({k:v for k,v in row.items() if k!="asset"},
                 {k:v for k,v in m["assets"][row["asset"]].items() if k!="files"})
            for key,row in rows.items()}
def pixels(a,b):
    return int(np.any(a!=b,axis=-1).sum())

def prepare():
    records, negatives, load = {}, {}, []
    start=time.perf_counter()
    for n, (state,owner,shift,lift,old) in enumerate([
            ("base","west",0,0,True), ("slide","west",520,0,True),
            ("raise","west",520,1250,True), ("erase","west",520,1250,False),
            ("undo","west",0,0,True), ("generated","east",520,0,True),
            ("restore","east",0,0,True)]):
        s = work / "shared" / state
        t=time.perf_counter()
        m,rows=scene(s/"input",shift,lift,owner,common,dict(stock=stock))
        assert len(rows)==5 and all(rows[p]["asset"]=="stock" for p in names)
        assert not json.loads((s/"input/build/diagnostics.json").read_text())["diagnostics"]
        resolved={p:read_cover(rows,p,pairs) for p in pairs}
        fields={p:rays(*resolved[p]) for p in pairs}
        rgb=[drawing(fields[p], old if p=="left" else True) for p in pairs]+[original]
        # Independent stencil in source millimetres, ignoring all Via readback.
        for ix in range(2):
            moved = ix == int(owner=="east")
            mid = -390+(shift if moved else 0)
            spacing = 180 if moved and lift else 120
            stencil=np.zeros_like(x)
            for index,weight in enumerate((1,2,1)):
                stencil[np.abs(x-(mid+index*spacing))<=480]+=weight
            assert np.array_equal(fields[names[ix]],1-stencil*.25)
            assert np.array_equal(rgb[ix][protected],original[protected])
        skins=[]
        for colour in rgb:
            content,geom=model(colour)
            assert geom==signature
            skins.append(content)
        diffs=[pixels(c,original) for c in rgb]
        assert [k for k,z in enumerate(diffs) if z] == ([int(owner=="east")] if shift else [])
        rec={"input":m["id"],"resolved_mm":resolved,"prior_spill_left":old,
             "changed_from_base":diffs, "changed_from_previous":[pixels(c,b) for c,b in zip(rgb,prev)] if n else [0]*3,
             "rgb":[sha(c.tobytes()) for c in rgb],"models":[sha(b) for b in skins],
             "ms_source_plus_prep":round((time.perf_counter()-t)*1000)}
        prev=rgb
        for route in ("slots","script"):
            t=time.perf_counter()
            if route=="slots":
                ids=["west_pad","east_pad","stock"]
            else:
                ids=["stock" if b==stock else "changed" for b in skins]
            files=dict(zip(ids,skins))
            assert all(b==files[id_] for id_,b in zip(ids,skins))
            cm,cr=scene(s/route,shift,lift,owner,ids,files)
            assert facts(cm,cr)==facts(m,rows)
            assert not json.loads((s/route/"build/diagnostics.json").read_text())["diagnostics"]
            assert [cr[p]["asset"] for p in names]==ids
            for p,asset,b in zip(names,ids,skins):
                binding=cm["assets"][asset]["files"][0]
                assert sha((s/route/"models"/binding["path"]).read_bytes())==sha(b)
            rec[route]={"candidate":cm["id"],"ids":ids,"asset_ids":len(files),"files":len(set(files.values())),
                        "glb_bytes":sum(map(len,set(files.values()))),"ms":round((time.perf_counter()-t)*1000)}
            load.append("shared/"+state+"/"+route)
        records[state]=rec
        if state=="slide":
            # Both failures are checks by this study, never by the compiler.
            try:
                read_cover(rows,"left",{"row#middle":"shade_east"})
            except ValueError as e:
                negatives["missing"]=str(e)
                assert read_cover(rows,"row#middle",pairs)==(-390,2500)
            else:
                raise AssertionError("missing blocker should hold left")
            dm,dr=scene(s/"drift",shift,lift,owner,ids,files,True)
            different=[k for k in rows if facts(dm,dr)[k]!=facts(m,rows)[k]]
            assert different==["left"] and round(1000*dr["left"]["z"])==-20
            negatives["drift"]={"candidate":dm["id"],"changed":different,"new_gap_mm":read_cover(dr,"left",pairs)[1]}
            load.append("shared/"+state+"/input")
            negatives["no_reassignment"]="shared/slide/input"
    for state in ("restore","undo"):
        for field in ("input","rgb","models"):
            assert records["base"][field]==records[state][field]
        for route in ("slots","script"):
            assert records["base"][route]["candidate"]==records[state][route]["candidate"]
    assert records["raise"]["input"]==records["erase"]["input"]
    assert records["raise"]["script"]["candidate"]!=records["erase"]["script"]["candidate"]
    dump(work/"runs.json",dict(engine=call("--version"),cli_sha256=sha(via.read_bytes()),
                              python=sys.version.split()[0],numpy=np.__version__,pillow=Image.__version__,
                              compass_texels=int(protected.sum()),geometry=signature,
                              elapsed_s=round(time.perf_counter()-start,2),states=records,controls=negatives))
    (work/"list.txt").write_text("\n".join(load)+"\n")
    view=work/"view"
    view.mkdir(exist_ok=True)
    shutil.copytree(root/"engines/godot/addons",view/"addons",dirs_exist_ok=True)
    for item in ("inspect.gd","project.godot"):
        source=Path(__file__).with_name(item)
        if source.exists():
            shutil.copyfile(source,view/item)
    (work / "home").mkdir()
    (parent / "latest.txt").write_text(work.name + "\n")
    print("Prepared",len(load),"Godot inspections in",work.name)
if __name__=="__main__":
    prepare()
