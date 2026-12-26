# built.json + print plates -> data.js : python mkdata.py built.json print_folder
import json,sys,base64,glob,numpy as np,trimesh
d=json.load(open(sys.argv[1]));out={'shapes':{},'bodies':[],'joints':d['joints'],'plates':[]}
for k,s in d['shapes'].items():
    p=np.frombuffer(base64.b64decode(s['positions']),'<f4');i=np.frombuffer(base64.b64decode(s['indices']),'<u4')
    assert i.max()<len(p)//3; out['shapes'][k]={a:s[a] for a in('positions','normals','indices')}
for b in d['bodies']: out['bodies'].append({'n':b['id'].split('#')[-1],'s':b['shape'],'m':b['matrix'],'c':b['color'],'mat':b.get('material')})
lo=1e9
for b in d['bodies']:
    p=np.frombuffer(base64.b64decode(d['shapes'][b['shape']]['positions']),'<f4').reshape(-1,3);M=np.array(b['matrix']).reshape(4,4).T
    lo=min(lo,(p@M[:3,:3].T+M[:3,3])[:,2].min())
out['floor']=float(lo)
for f in sorted(glob.glob(sys.argv[2]+'/*.3mf')):
    s=trimesh.load(f);P=[]
    for n in s.graph.nodes_geometry:
        T,g=s.graph[n];m=s.geometry[g].copy();m.apply_transform(T)
        P.append({'n':g,'p':base64.b64encode(m.triangles.astype('<f4').tobytes()).decode()})
    out['plates'].append(P)
open('data.js','w').write('window.DATA='+json.dumps(out));print('floor',lo,[len(x) for x in out['plates']])
