// The whole film is a pure function of time: FILM(t), t in seconds, 0 to 60. Units mm, Z up, drone front = -Y.
const T=THREE,D=DATA,$=s=>document.querySelector(s);
T.ColorManagement.enabled=true;T.ColorManagement.legacyMode=false;
const V=(x,y,z)=>new T.Vector3(x,y,z),cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),
 ss=x=>{x=cl(x);return x*x*x*(x*(6*x-15)+10)},r=(t,a,b)=>cl((t-a)/(b-a)),mix=(a,b,k)=>a+(b-a)*k,rad=Math.PI/180;
const gl=new T.WebGLRenderer({antialias:true,preserveDrawingBuffer:true});
gl.setPixelRatio(+(new URLSearchParams(location.search).get('dpr')||1.5));gl.setSize(1920,1080);
gl.outputEncoding=T.sRGBEncoding;gl.toneMapping=T.ACESFilmicToneMapping;gl.toneMappingExposure=.8;
gl.shadowMap.enabled=true;gl.shadowMap.type=T.PCFSoftShadowMap;gl.localClippingEnabled=true;
document.body.prepend(gl.domElement);
const scene=new T.Scene(),BG=new T.Color('#1a1f28');scene.background=BG;scene.fog=new T.Fog(BG,750,2700);
{ // studio: dark room with soft boxes, for reflections
 const s=new T.Scene(),box=(x,y,z,w,h,d,i,c='#fff')=>{const m=new T.Mesh(new T.BoxGeometry(w,h,d),new T.MeshBasicMaterial({color:new T.Color(c).multiplyScalar(i)}));m.position.set(x,y,z);s.add(m)};
 s.add(new T.Mesh(new T.BoxGeometry(20,20,20),new T.MeshBasicMaterial({color:new T.Color('#39404d'),side:T.BackSide})));
 box(0,0,9,9,6,.2,3.6);box(-9,-3,3,.2,7,5,5,'#dfe9ff');box(9,2,4,.2,5,6,6,'#fff1e0');box(0,9,3,10,.2,2,5,'#cfe0ff');box(2,-9,4,7,.2,1.2,4);
 const p=new T.PMREMGenerator(gl);scene.environment=p.fromScene(s,.03).texture}
const sun=new T.DirectionalLight('#fff3e4',1.75);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);sun.shadow.bias=-.0004;sun.shadow.normalBias=.5;sun.shadow.radius=5;scene.add(sun,sun.target);
const rim=new T.DirectionalLight('#bcd2ff',1.5);scene.add(rim,rim.target);
function light(x,y,z,s){sun.position.set(x+350,y-420,z+900);sun.target.position.set(x,y,z);rim.position.set(x-500,y+800,z+350);rim.target.position.set(x,y,z);const c=sun.shadow.camera;c.left=c.bottom=-s;c.right=c.top=s;c.near=50;c.far=2600;c.updateProjectionMatrix()}
// floor with faint tiles and a landing pad
const FZ=D.floor;
function tex(n,f){const c=document.createElement('canvas');c.width=c.height=n;f(c.getContext('2d'),n);const x=new T.CanvasTexture(c);x.encoding=T.sRGBEncoding;x.anisotropy=8;return x}
const tile=tex(512,(g,n)=>{g.fillStyle='#fff';g.fillRect(0,0,n,n);g.strokeStyle='#c9cdd4';g.lineWidth=3;g.strokeRect(0,0,n,n)});tile.wrapS=tile.wrapT=T.RepeatWrapping;tile.repeat.set(60,60);
const floor=new T.Mesh(new T.PlaneGeometry(12000,12000),new T.MeshStandardMaterial({color:'#2a303b',map:tile,roughness:.8,metalness:0,envMapIntensity:.32}));floor.receiveShadow=true;scene.add(floor);
const pad=new T.Mesh(new T.CircleGeometry(230,96),new T.MeshStandardMaterial({roughness:.7,transparent:true,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2,map:tex(1024,(g,n)=>{g.fillStyle='#222831';g.beginPath();g.arc(n/2,n/2,n/2,0,7);g.fill();g.strokeStyle='#f0713a';g.lineWidth=16;g.beginPath();g.arc(n/2,n/2,n*.465,0,7);g.stroke();g.strokeStyle='#e9e6df';g.lineWidth=5;g.beginPath();g.arc(n/2,n/2,n*.43,0,7);g.stroke()})}));pad.receiveShadow=true;pad.position.z=.4;scene.add(pad);
// studio light posts around the flight area
const posts=new T.Group();scene.add(posts);for(let i=0;i<20;i++){const a=i*18*rad,w=i%5==0,m=new T.Mesh(new T.CylinderGeometry(w?7:4,w?7:4,w?1100:760,16),new T.MeshBasicMaterial({color:w?'#c96a3f':'#66758c',fog:false,toneMapped:false}));m.rotation.x=Math.PI/2;m.position.set(650+1900*Math.cos(a),1900*Math.sin(a),w?550:380);posts.add(m)}
// drone parts
const dec=(s,A)=>{const b=atob(s),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);return new A(u.buffer)};
const geo={};for(const k in D.shapes){const s=D.shapes[k],g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(dec(s.positions,Float32Array),3));g.setAttribute('normal',new T.BufferAttribute(dec(s.normals,Float32Array),3));g.setIndex(new T.BufferAttribute(dec(s.indices,Uint32Array),1));geo[k]=g}
const drone=new T.Group();scene.add(drone);const P={};
const look=b=>{const n=b.n;if(/screws|nuts|prop_nut/.test(n))return[.28,.95];if(/standoffs/.test(n))return[.3,.75];if(/rotor/.test(n))return[.28,.85];if(/stator/.test(n))return[.45,.6];if(/prop$/.test(n))return[.3,0];if(/battery/.test(n))return[.42,0];if(/camera$|esc|controller/.test(n))return[.4,.15];return[.5,0]};
const COL={esc:'#3a4048',camera:'#33383f'};
for(const b of D.bodies){const[ro,me]=look(b),m=new T.Mesh(geo[b.s],new T.MeshStandardMaterial({color:COL[b.n]||b.c,roughness:ro,metalness:me,envMapIntensity:1}));
 m.castShadow=m.receiveShadow=true;m.matrixAutoUpdate=false;m.userData.M=new T.Matrix4().fromArray(b.m);drone.add(m);P[b.n]=m}
const J={};for(const j of D.joints)J[j.name]={o:V(...j.axis[0]),d:V(...j.axis[1]).normalize(),v:j.value};
const CR={rear_left:[1,1,1],rear_right:[-1,1,-1],front_right:[-1,-1,1],front_left:[1,-1,-1]}; // x, y, spin (+1 = counter-clockwise from above)
// blur discs
const dt=tex(1024,(g,n)=>{const c=n/2;g.clearRect(0,0,n,n);for(let i=0;i<360;i++){const a=i*rad,k=.5+.5*Math.cos(3*a);g.fillStyle=`rgba(255,255,255,${.62+.38*k})`;g.beginPath();g.moveTo(c,c);g.arc(c,c,c-2,a,a+rad*1.6);g.fill()}
 const q=g.createRadialGradient(c,c,0,c,c,c);q.addColorStop(0,'#0000');q.addColorStop(.17,'#0000');q.addColorStop(.24,'#000c');q.addColorStop(.7,'#0009');q.addColorStop(.95,'#0007');q.addColorStop(.985,'#000b');q.addColorStop(1,'#0000');g.globalCompositeOperation='destination-in';g.fillStyle=q;g.fillRect(0,0,n,n)});
const PR=64.8,disc={},ring={},labs=[];
for(const k in CR){const[x,y,s]=CR[k],m=new T.Mesh(new T.CircleGeometry(PR,96),new T.MeshBasicMaterial({map:dt,color:'#f0713a',transparent:true,opacity:0,side:T.DoubleSide,depthWrite:false}));m.position.set(80*x,80*y,40);drone.add(m);disc[k]=m;
 // direction arrows
 const g=new T.Group(),mt=new T.MeshBasicMaterial({color:s>0?'#7cc7ff':'#ffd27a',transparent:true,depthWrite:false,toneMapped:false});
 for(let i=0;i<2;i++){const a=new T.Mesh(new T.RingGeometry(69,72,64,1,0,2.3),mt),h=new T.Mesh(new T.ShapeGeometry(new T.Shape([new T.Vector2(63.5,0),new T.Vector2(77.5,0),new T.Vector2(70.5,15)])),mt);
  const q=new T.Group();if(s>0)h.rotation.z=2.3;else{h.scale.y=-1;mt.side=T.DoubleSide}q.add(a,h);q.rotation.z=i*Math.PI+.4;g.add(q)}
 g.position.set(80*x,80*y,42);drone.add(g);ring[k]={g,mt,s}}
// 30 mm dimension line between the front propeller circles
const dimM=new T.MeshBasicMaterial({color:'#fff',transparent:true,toneMapped:false,depthTest:false}),dim=new T.Group();
{const b=(w,h,x)=>{const m=new T.Mesh(new T.BoxGeometry(w,h,.6),dimM);m.position.x=x;m.renderOrder=9;dim.add(m)};b(160-2*PR,1.3,0);b(1.3,14,-(80-PR));b(1.3,14,80-PR);dim.position.set(0,-80,44);drone.add(dim)}
const lab=document.createElement('div');lab.className='lab';lab.textContent='30 mm';$('#labs').append(lab);
// print beds, growing parts
const print=new T.Group();scene.add(print);const clip=new T.Plane(V(0,0,-1),0),head=[];
const pc={Arm:'#1f6f78',Landing:'#f0713a',Camera:'#f0713a'},bedT=tex(1024,(g,n)=>{g.fillStyle='#262c36';g.fillRect(0,0,n,n);g.strokeStyle='#3a4250';g.lineWidth=2;for(let i=0;i<=22;i++){const p=i*n/22;g.beginPath();g.moveTo(p,0);g.lineTo(p,n);g.moveTo(0,p);g.lineTo(n,p);g.stroke()}});
D.plates.forEach((pl,i)=>{const G=new T.Group();G.position.set(i?12:-232,-110,0);print.add(G);
 const bed=new T.Mesh(new T.BoxGeometry(220,220,6),[0,1,2,3,4,5].map(f=>new T.MeshStandardMaterial(f==4?{map:bedT,roughness:.55}:{color:'#8c939e',metalness:.8,roughness:.35})));bed.position.set(110,110,-3.05);bed.receiveShadow=bed.castShadow=true;G.add(bed);
 for(const p of pl){const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(dec(p.p,Float32Array),3));g.computeVertexNormals();const c=pc[p.n.split(/[ _]/)[0]]||'#e9e6df';
  const f=new T.Mesh(g,new T.MeshStandardMaterial({color:c,roughness:.5,clippingPlanes:[clip]})),b=new T.Mesh(g,new T.MeshBasicMaterial({color:new T.Color(c).multiplyScalar(.62),side:T.BackSide,clippingPlanes:[clip]}));f.castShadow=f.receiveShadow=true;G.add(f,b)}
 // simple nozzle
 const N=new T.Group(),br=new T.MeshStandardMaterial({color:'#c79a4b',metalness:.9,roughness:.3}),dk=new T.MeshStandardMaterial({color:'#4a515c',metalness:.6,roughness:.4});
 const c1=new T.Mesh(new T.CylinderGeometry(4,.6,6,24),br),c2=new T.Mesh(new T.BoxGeometry(20,16,11),dk),c3=new T.Mesh(new T.CylinderGeometry(11,11,28,32),dk);for(const c of[c1,c3])c.rotation.x=Math.PI/2;c1.position.z=3;c2.position.z=11.5;c3.position.z=31;N.add(c1,c2,c3);N.traverse(o=>o.castShadow=true);G.add(N);
 const beam=new T.Mesh(new T.BoxGeometry(236,8,8),new T.MeshStandardMaterial({color:'#8c939e',metalness:.8,roughness:.35}));beam.castShadow=true;G.add(beam);head.push({N,beam})});
// ---- assembly timetable, in the order of the Build it steps
const EV=[];const ev=(re,a,b,from,o={})=>{const R=new RegExp('^('+re+')$');for(const n in P)if(R.test(n))EV.push({n,a,b,from:typeof from=='function'?from(n):from,...o})};
const cr=n=>CR[n.split('.')[0]],any='(front|rear)_(left|right)\\.';
ev(any+'arm',13,13.5,[0,0,25]);ev(any+'(stator|rotor)',13.4,14.5,[0,0,70]);ev(any+'motor_screws.*',14.2,15.1,[0,0,-45],{sc:4});
ev(any+'leg',15,15.8,[0,0,-50]);ev(any+'leg_screws.*',15.6,16.4,[0,0,60],{sc:4});ev(any+'leg_nuts.*',15.9,16.7,n=>{const c=cr(n);return[-c[1]*32,c[0]*32,0]},{lift:3});
ev('bottom',16.7,17.4,[0,0,-40]);ev('stack_screws.*',17.1,17.9,[0,0,-60]);
ev('middle',19.3,19.8,[0,0,20]);ev('camera_mount',19.6,20.3,[0,0,60]);ev('mount_screws.*',20.1,20.8,[0,0,-40],{sc:4});ev('mount_nuts.*',20.3,21,[0,0,45],{sc:2});
ev('standoffs.*',21.9,22.5,[0,0,60]);ev('frame_screws.*',22.3,23.1,[0,0,-60],{sc:4});
ev('low_spacers.*',23.2,23.8,[0,0,55]);ev('esc',23.6,24.3,[0,0,65]);ev('high_spacers.*',24.2,24.7,[0,0,55]);ev('controller',24.5,25.2,[0,0,65]);ev('stack_nuts.*',25.1,25.7,[0,0,50],{sc:3});ev('receiver',25.5,26.1,[0,0,50]);
ev('camera',26.2,27.1,[0,0,60]);ev('camera_screws.*',27,27.6,n=>[P[n].userData.M.elements[12]>0?40:-40,0,0]);
ev('deck',29.5,29.9,[0,0,20]);ev('strap',29.8,30.4,[0,0,-35]);ev('deck_screws.*',31,31.7,[0,0,55],{sc:4});ev('battery',31.6,32.4,[0,0,70]);ev('strap_flap',32.3,32.9,[0,0,45]);
ev(any+'prop',33,33.9,[0,0,60]);ev(any+'prop_nut',33.7,34.5,[0,0,45],{sc:4});
const EN={};EV.forEach(e=>EN[e.n]=e);for(const n in P)if(!EN[n])throw Error('no step for '+n);
const mid=/^(middle|camera_mount|mount_)/,dk=/^(deck|strap)$/;
// ---- propeller speed (degrees per second) integrated once
const W=[[0,50],[5,50],[5.01,0],[35.2,0],[36,150],[40.4,150],[41,900],[42,8000],[50,8000],[50.4,3000],[51.6,0],[55.8,0],[55.81,50],[61,50]];
const wAt=t=>{for(let i=1;i<W.length;i++)if(t<W[i][0]){const[a,x]=W[i-1],[b,y]=W[i];return mix(x,y,(t-a)/(b-a))}return 0};
const ANG=[0];for(let i=1;i<=61*240;i++)ANG[i]=ANG[i-1]+wAt((i-.5)/240)/240;const angAt=t=>ANG[Math.round(cl(t,0,61)*240)];
// ---- flight: a small left-hand circle. Lean follows from the acceleration.
const F0=42.1,R=650,H=430;
function pos(t){const h=H*(ss(r(t,F0,F0+1.6))-ss(r(t,48.2,50))),f=Math.PI+2*Math.PI*ss(r(t,43.4,48.5));return V(R+R*Math.cos(f),R*Math.sin(f),h)}
const yawAt=t=>2*Math.PI*ss(r(t,43.4,48.5));
function acc(t){const e=.12;return pos(t+e).add(pos(t-e)).addScaledVector(pos(t),-2).multiplyScalar(1/(e*e))}
const soft=(t,w)=>{const s=V(0,0,0);for(let i=-6;i<=6;i++)s.add(pos(t+i*w/6));return s.multiplyScalar(1/13)};
// ---- cameras: [t, target xyz, distance, azimuth, elevation, shift right (part of width), shift up]
const SHOT=[
 [[0,0,0,24,680,-56,17,.22,0],[5,0,0,24,630,-30,22,.22,0]],
 [[5,0,0,0,860,-84,40,.08,.05],[8.8,0,0,4,720,-76,36,.09,.05],[13,0,0,0,780,-66,50,.08,.05]],
 [[13,0,0,50,660,-62,20,.08,.03],[16.6,0,0,45,600,-40,16,.08,.03],[19.2,0,0,45,560,-32,24,.09,.02],[21.8,0,-5,62,430,-52,20,.10,.02],[23.2,0,0,36,430,-44,27,.13,.04],[26,0,0,34,390,-38,34,.13,.04],[27.4,0,-34,34,300,-72,15,.13,.03],[29.4,0,-30,36,320,-64,15,.13,.03],[31.4,0,0,52,460,-38,24,.10,.02],[35.2,0,0,40,560,-46,30,.09,.02]],
 [[35.2,0,0,30,720,-80,60,.17,0],[38,0,0,30,680,-87,70,.17,0],[40.6,0,-12,34,610,-91,74,.17,0]]];
function cam(t){const S=SHOT.find((s,i)=>t<s[s.length-1][0]||i==3);let i=1;while(i<S.length-1&&t>=S[i][0])i++;
 // Catmull-Rom through the keys for one smooth move
 const k=j=>S[cl(j,0,S.length-1)],a=k(i-1),b=k(i),dt=b[0]-a[0],u=cl((t-a[0])/dt),o=[];
 for(let c=1;c<9;c++){const sl=j=>{const p=k(j-1),n=k(j+1);return n[0]==p[0]||j<=0||j>=S.length-1?0:(n[c]-p[c])/(n[0]-p[0])};let m0=sl(i-1),m1=sl(i);if(S.length==2)m0=m1=(b[c]-a[c])/dt;const u2=u*u,u3=u2*u;o.push((2*u3-3*u2+1)*a[c]+(u3-2*u2+u)*dt*m0+(3*u2-2*u3)*b[c]+(u3-u2)*dt*m1)}return o}
const C=new T.PerspectiveCamera(32,16/9,20,12000);C.up.set(0,0,1);
function setCam(o){const[x,y,z,d,az,el,sx,sy]=o;C.position.set(x+d*Math.cos(el*rad)*Math.cos(az*rad),y+d*Math.cos(el*rad)*Math.sin(az*rad),z+d*Math.sin(el*rad));C.lookAt(x,y,z);C.setViewOffset(1920,1080,-sx*1920,sy*1080,1920,1080);C.updateMatrixWorld()}
// ---- words
const CAP=[[5.3,9.2,'Six printed parts','12 pieces on two 220 mm beds'],[9.2,12.8,'Printed flat','No supports needed'],
[13.2,16.7,'Motors and legs first','Four arms, all the same'],[16.7,19.2,'Arms on the plate','Four long screws hold them in place'],[19.2,23.1,'One plate clamps all four','The camera mount is fixed to it first'],[23.1,26.1,'Electronics in the middle','Speed controller, flight controller, receiver'],[26.1,29.4,'The camera','Tilts from 0 to 30 degrees'],[29.4,32.9,'Battery on top','6S 1100 mAh, held by a strap'],[32.9,35.1,'Propellers last','With the battery unplugged'],
[35.4,38,'Two turn each way','So the turning forces cancel out'],[38,40.5,'Room to turn','About 5 mm to the frame, 30 mm between blades'],[41,43.7,'Take-off','Animation, not a real flight'],[43.7,48.2,'It leans to turn','Animation, not a real flight'],[48.2,50.9,'Landing','Animation, not a real flight']];
const FADE=[5,13,35.2,40.7,55.8]; // cuts, each with a short dip
const tm=new T.Matrix4(),t2=new T.Matrix4(),q=new T.Quaternion();
const spinAbout=(o,d,a)=>tm.makeTranslation(o.x,o.y,o.z).multiply(t2.makeRotationAxis(d,a)).multiply(t2.makeTranslation(-o.x,-o.y,-o.z)).clone();
window.FILM=t=>{
 const isPrint=t>=5&&t<13,asm=t>=13&&t<35.2,top=t>=35.2&&t<40.7,fly=t>=40.7&&t<55.8,hero=t<5||t>=55.8;
 print.visible=isPrint;posts.visible=t>=40.7&&t<55.8;drone.visible=!isPrint;pad.visible=fly||hero;floor.position.z=isPrint?-60:asm?-95:0;tile.repeat.set(60,60);
 drone.position.set(0,0,asm||isPrint?0:-FZ);drone.quaternion.identity();
 // parts
 const w=wAt(t),blur=ss(r(w,1000,2600)),an=angAt(t),tilt=asm?mix(mix(15,0,ss(r(t,27.6,28))),30,ss(r(t,28,28.7)))+(-15*ss(r(t,28.8,29.4))):15;
 for(const n in P){const m=P[n],e=EN[n];let k=1,op=1,ox=0,oy=0,oz=0,tw=0;
  if(asm){k=r(t,e.a,e.b);op=ss(r(k,0,.28));const c=1-ss(k);
   if(e.lift){const s=1-ss(r(k,0,.75));ox=e.from[0]*s;oy=e.from[1]*s;oz=-e.lift*(1-ss(r(k,.75,1)))}else{ox=e.from[0]*c;oy=e.from[1]*c;oz=e.from[2]*c}
   if(e.sc&&k<1)tw=e.sc*Math.PI*c*(e.from[2]<0?-1:1);
   const cc=/\./.test(n)&&CR[n.split('.')[0]];if(cc){const a=1-ss(r(t,17.8,18.6)),b=1-ss(r(t,18.5,19.2));ox+=cc[0]*42*a;oy+=cc[1]*42*a;oz+=62*b}
   if(mid.test(n))oz+=75*(1-ss(r(t,21,21.8)));if(dk.test(n))oz+=60*(1-ss(r(t,30.4,31.1)))}
  m.visible=op>.004;const mt=m.material;const cor=n.split('.')[0];
  if(/\.prop$/.test(n)){op*=1-blur}
  if((op<1)!==mt.transparent){mt.transparent=op<1;mt.needsUpdate=true}mt.opacity=op;m.visible=m.visible&&op>.004;m.castShadow=op>.5;
  m.matrix.copy(m.userData.M);
  if(/\.(rotor|prop|prop_nut)$/.test(n)&&CR[cor])m.matrix.premultiply(spinAbout(J[cor+'.spin'].o,V(0,0,1),CR[cor][2]*an*rad));
  if(/^camera(_screws.*)?$/.test(n)){const j=J.camera_tilt;m.matrix.premultiply(spinAbout(j.o,j.d,(tilt-j.v)*rad))}
  if(tw)m.matrix.multiply(t2.makeRotationZ(tw));
  m.matrix.elements[12]+=ox;m.matrix.elements[13]+=oy;m.matrix.elements[14]+=oz;m.matrixWorldNeedsUpdate=true}
 for(const k in disc){disc[k].visible=blur>.01;disc[k].material.opacity=(fly?.95:.62)*blur;disc[k].rotation.z=CR[k][2]*t*2.1}
 const ro=top?ss(r(t,35.5,36.1)):0;for(const k in ring){const g=ring[k];g.g.visible=ro>0;g.mt.opacity=ro*(1-.75*ss(r(t,37.8,38.3)));g.g.rotation.z=g.s*(t-35)*.55}
 const di=top?ss(r(t,38.2,38.7)):0;dim.visible=di>0;dimM.opacity=di;
 if(isPrint){const z=16.2*ss(r(t,5.6,11.2))+.25;const z2=z*1.0+7*ss(r(t,10.4,11.8));clip.constant=z2;const done=ss(r(t,11.4,12.3));
  head.forEach((h,i)=>{const s=t*2.4+i*1.3,x=110+84*Math.sin(s*1.9),y=110+70*Math.sin(s*.63+i);const Z=z2+70*done;h.N.position.set(x,y,Z);h.beam.position.set(110,y+15,Z+36)});light(0,0,0,300)}
 // flight pose
 if(fly){const p=pos(t),a=acc(t),up=V(a.x,a.y,a.z+9810).normalize(),yw=yawAt(t),f=V(Math.sin(yw),-Math.cos(yw),0),y=f.clone().negate();y.addScaledVector(up,-y.dot(up)).normalize();const x=V(0,0,0).crossVectors(y,up);
  drone.quaternion.setFromRotationMatrix(tm.makeBasis(x,y,up));drone.position.copy(p).add(V(0,0,-FZ));light(p.x,p.y,p.z*.5,480)}
 else if(!isPrint)light(0,0,20,asm?270:260);
 // camera
 if(t>=40.7){if(hero){const k=r(t,55.8,60);setCam([0,0,24-FZ,mix(570,610,k),mix(-60,-40,k),20,.20,0])}
  else{const s=soft(t,.28),g=ss(r(t,41.4,44.4)),b=ss(r(t,47.6,50.6)),k=g*(1-b);C.position.set(s.x*.72+mix(400,430,k),s.y*.72+mix(-590,-760,k),s.z*.6+mix(150,400,k));const L=V(s.x,s.y,s.z+30);C.lookAt(L);C.setViewOffset(1920,1080,-.07*1920,.0*1080,1920,1080);C.updateMatrixWorld()}}
 else{const c=cam(t);if(t<5||top)c[2]-=FZ;setCam(c)}
 C.fov=32;C.updateProjectionMatrix();C.updateMatrixWorld();
 gl.render(scene,C);
 // words
 const cp=CAP.find(c=>t>=c[0]&&t<c[1]),tx=$('#txt');tx.style.display=cp?'':'none';$('#vig').style.opacity=1;
 if(cp){const o=Math.min(ss(r(t,cp[0],cp[0]+.4)),1-ss(r(t,cp[1]-.25,cp[1])));tx.style.opacity=o;tx.style.transform=`translateY(${(1-ss(r(t,cp[0],cp[0]+.5)))*18}px)`;$('#txt h2').textContent=cp[2];$('#txt p').textContent=cp[3];$('#txt .bar').style.transform=`scaleX(${ss(r(t,cp[0],cp[0]+.6))})`}
 $('#big').style.display=$('#side').style.display=hero?'':'none';if(hero){const e=t>50,o=e?ss(r(t,56,56.6)):Math.min(ss(r(t,.4,1.1)),1-ss(r(t,4.6,4.9)));$('#big').style.opacity=o;$('#big .d').textContent=e?'STL, 3MF and STEP files,\nparts list and build steps':'A small quadcopter you can\nprint and build yourself';$('#big small').textContent=e?'Computer model only. Not yet printed or flown.':'';$('#big small').style.display=e?'':'none'}
 lab.style.opacity=di;if(di){const p=dim.position.clone().add(V(0,-17,0));drone.updateMatrixWorld();p.applyMatrix4(drone.matrixWorld).project(C);lab.style.left=(p.x+1)*960+'px';lab.style.top=(1-p.y)*540+'px'}
 const nm=Math.min(ss(r(t,50.9,51.5)),1);$('#num').style.display=t>=50.9&&t<55.8?'':'none';$('#num').style.opacity=nm;document.querySelectorAll('#num .g>div').forEach((d,i)=>{const o=ss(r(t,51.3+i*.25,51.9+i*.25));d.style.opacity=o;d.style.transform=`translateY(${(1-o)*20}px)`});
 let f=Math.max(1-ss(r(t,0,.7)),ss(r(t,59.4,59.95)));for(const c of FADE)f=Math.max(f,1-ss(Math.abs(t-c)/.28));$('#blk').style.opacity=f};
FILM(0);
