import {useRef,useState,useEffect,ReactNode} from 'react';import {Canvas,useFrame,useThree} from '@react-three/fiber';
import {Float,Sparkles,Stars,Html,OrbitControls} from '@react-three/drei';import * as T from 'three';
import {useSave,Scene} from './store';import {beep} from './audio';
export const calm=matchMedia('(prefers-reduced-motion: reduce)').matches;
type V=[number,number,number];
const M=({c,g=0}:{c:string;g?:number})=><meshStandardMaterial color={c} emissive={c} emissiveIntensity={g} flatShading/>;
const Ball=({p,r,c,g}:{p:V;r:number;c:string;g?:number})=><mesh position={p}><sphereGeometry args={[r,12,10]}/><M c={c} g={g}/></mesh>;
const Cyl=({p,a,c}:{p:V;a:[number,number,number,number?];c:string})=><mesh position={p}><cylinderGeometry args={a}/><M c={c}/></mesh>;
const starShape=new T.Shape();for(let i=0;i<10;i++){const r=i%2?.18:.42,a=i*Math.PI/5+Math.PI/2;starShape[i?'lineTo':'moveTo'](Math.cos(a)*r,Math.sin(a)*r)}
const Star=({c='#ffe27a'})=><mesh><extrudeGeometry args={[starShape,{depth:.1,bevelEnabled:false}]}/><M c={c} g={.7}/></mesh>;
function Tap({p,on,children,r=.6,label}:{p:V;on:()=>void;children:ReactNode;r?:number;label?:string}){
return <group position={p} onClick={e=>{e.stopPropagation();on()}}>{children}<mesh><sphereGeometry args={[r]}/><meshBasicMaterial transparent opacity={0} depthWrite={false}/></mesh>
{label&&<Html center position={[0,-r-.1,0]} zIndexRange={[5,0]}><button className="tag" onClick={e=>{e.stopPropagation();on()}}>{label}</button></Html>}</group>}
function Buddy({p,c,ears,name,say}:{p:V;c:string;ears?:number;name:string;say:string}){const[t,set]=useState(false);
useEffect(()=>{if(t){const x=setTimeout(()=>set(false),3500);return()=>clearTimeout(x)}},[t]);
return <Float speed={calm?0:t?8:2}><Tap p={p} on={()=>{set(true);beep(700)}} label={name}>
{ears===undefined?<group scale={1.2}><Star/></group>:<><Ball p={[0,0,0]} r={.35} c={c}/>{[-.2,.2].map(x=><mesh key={x} position={[x,.32+ears/3,0]} scale={[1,1+ears*3,1]}><sphereGeometry args={[.11,8,8]}/><M c={c}/></mesh>)}</>}
{[-.11,.11].map(x=><Ball key={x} p={[x,.05,.34]} r={.05} c="#33264f"/>)}
{t&&<Html center position={[0,1,0]}><div className="bubble">{say}</div></Html>}</Tap></Float>}
function Castle(){return <group position={[0,0,-6]}>
<mesh position={[0,1,0]}><boxGeometry args={[3.4,2,1.6]}/><M c="#ffb6d5"/></mesh>
{[[-2,3],[2,3],[0,4.2]].map(([x,h])=><group key={x} position={[x,0,x?0:-.4]}><Cyl p={[0,h/2,0]} a={[.55,.65,h,10]} c="#ffd3e6"/><mesh position={[0,h+.6,0]}><coneGeometry args={[.8,1.3,10]}/><M c="#8b72d9"/></mesh></group>)}
<mesh position={[0,.5,.82]}><circleGeometry args={[.5,16]}/><M c="#fff7e8" g={.5}/></mesh></group>}
function Land(){return <><Cyl p={[0,-1,-2]} a={[8,5,1.4,24]} c="#c8b6ff"/><Castle/>
{Array.from({length:22},(_,i)=>{const a=i*2.4,x=Math.cos(a)*(3+i%5),z=Math.sin(a)*(3+i%4)-2;return <group key={i} position={[x,0,z]}><Cyl p={[0,0,0]} a={[.03,.03,.7]} c="#7fc8a9"/><Ball p={[0,.4,0]} r={i%6?.14:.55} c={['#ffcdb2','#ffb6d5','#bde0fe'][i%3]}/></group>})}
{[-8,8].map(x=><Float key={x} speed={calm?0:1.5}><group position={[x,2,-7]}><mesh rotation={[Math.PI,0,0]}><coneGeometry args={[2,2.5,8]}/><M c="#8b72d9"/></mesh><Cyl p={[0,-2,1.3]} a={[.15,.3,4]} c="#bde0fe"/></group></Float>)}
{[-4,4,6].map((x,i)=><Float key={x} speed={calm?0:3}><Ball p={[x,4+i*.5,-4]} r={.4} c={['#ffb6d5','#bde0fe','#ffcdb2'][i]}/></Float>)}</>}
function Hunt({got,take,paused}:{got:number[];take:(i:number)=>void;paused:boolean}){const g=useRef<T.Group>(null),t=useRef(0);
useFrame((_,d)=>{if(paused||calm)return;t.current+=d;g.current?.children.forEach(s=>{const i=s.userData.i;if(i%2)s.position.x=((i%5)-2)*.8+Math.sin(t.current+i)*.4})});
return <group ref={g}>{Array.from({length:10},(_,i)=>!got.includes(i)&&<group key={i} userData={{i}} position={[((i%5)-2)*.8,.6+Math.floor(i/5)*1.6+(i%3)*.4,1]}><Tap p={[0,0,0]} r={.45} on={()=>!paused&&take(i)}><Star/></Tap></group>)}</group>}
export function Gift({x,c,open,on,label}:{x:number;c:string;open:boolean;on:()=>void;label:string}){const lid=useRef<T.Group>(null);
useFrame((_,d)=>{const l=lid.current!;l.position.y=T.MathUtils.damp(l.position.y,open?1.3:.45,5,d);l.rotation.z=T.MathUtils.damp(l.rotation.z,open?.6:0,5,d)});
const box=(s:V,col:string)=><mesh><boxGeometry args={s}/><M c={col}/></mesh>;
return <Tap p={[x,1,2]} on={on} r={.55} label={label}>{box([.8,.8,.8],c)}{box([.18,.82,.82],'#fff7e8')}<group ref={lid} position={[0,.45,0]}>{box([.9,.2,.9],c)}<Ball p={[0,.2,0]} r={.15} c="#fff7e8" g={.4}/></group>{open&&<Sparkles count={30} scale={2} size={6} color="#ffe27a"/>}</Tap>}
function Cake({out,on}:{out:boolean;on:()=>void}){return <Tap p={[0,-.1,2]} on={on} r={.9}>
{[[1.2,'#ffb6d5'],[.9,'#c8b6ff'],[.6,'#ffcdb2']].map(([r,c],i)=><group key={i} position={[0,i*.5,0]}><Cyl p={[0,0,0]} a={[r as number,r as number,.5,24]} c={c as string}/>{Array.from({length:8},(_,k)=><Ball key={k} p={[Math.cos(k*.785)*(r as number),.25,Math.sin(k*.785)*(r as number)]} r={.09} c="#fff7e8"/>)}</group>)}
{[-.3,0,.3].map(x=><group key={x}><Cyl p={[x,1.45,0]} a={[.04,.04,.4]} c="#8b72d9"/>{!out&&<Ball p={[x,1.75,0]} r={.08} c="#ffb340" g={1.5}/>}</group>)}
<Html center position={[0,2.15,0]} zIndexRange={[5,0]}><b className="topper">PRAGYA</b></Html></Tap>}
function Rig({scene}:{scene:Scene}){const{camera,size}=useThree();const moving=useRef(0);useEffect(()=>{moving.current=1.6},[scene]);
useFrame((_,d)=>{if(moving.current<=0)return;moving.current-=d;const far=size.width<size.height?1.3:1;
const z=scene==='load'||scene==='portal'?18:scene==='home'||scene==='quest'?10:8;camera.position.lerp(new T.Vector3(0,2.5,z*far),calm?1:Math.min(1,d*3));camera.lookAt(0,1.2,0)});return null}
export default function World(p:{scene:Scene;got:number[];take:(i:number)=>void;paused:boolean;open:number[];tapGift:(i:number)=>void;found:number[];find:(i:number)=>void;out:boolean;wish:()=>void}){
const q=useSave(s=>s.quality),s=p.scene,night=['finale','sibling','letter'].includes(s),n=q==='low'?40:q==='medium'?120:250;
return <Canvas dpr={q==='low'?1:q==='medium'?1.5:2} camera={{position:[0,3,18],fov:55}}>
<color attach="background" args={[night?'#33264f':'#d9d0ff']}/><fog attach="fog" args={[night?'#33264f':'#ffd9ea',18,40]}/>
<ambientLight intensity={night?.8:1.5}/><directionalLight position={[4,8,6]} intensity={1.4}/>
<Rig scene={s}/>{(s==='home'||s==='quest')&&<OrbitControls target={[0,1.2,0]} enablePan={false} enableZoom={false} minPolarAngle={.9} maxPolarAngle={1.6} minAzimuthAngle={-.7} maxAzimuthAngle={.7}/>}
<Land/><Sparkles count={n} scale={16} size={4} speed={calm?0:.5} color="#fff7e8"/>
{night&&<><Stars count={n*5} fade/><Ball p={[5,7,-10]} r={1.2} c="#fff7e8" g={.9}/></>}
{(s==="portal"||s==="home")&&<group position={[0,2,14]}><mesh><torusGeometry args={[2,.18,12,48]}/><M c="#8b72d9" g={.8}/></mesh><Sparkles count={60} scale={3.5} size={8} color="#ffb6d5"/></group>}
{s==='home'&&<><Buddy p={[-1.7,2,2]} c="#ffe27a" name="Lumi" say="Hello Pragya! I'm Lumi. Ready for a magical birthday adventure?"/><Buddy p={[1.6,.4,2.5]} c="#ffd3e6" ears={.3} name="Bubbles" say="Boing! I saved you a balloon."/><Buddy p={[-1.6,.4,3]} c="#b39ddb" ears={0} name="Mochi" say="Birthday hugs, coming through!"/></>}
{s==='stars'&&<Hunt got={p.got} take={p.take} paused={p.paused}/>}
{(s==='gifts'||s==='room')&&['#ff8fc0','#a98cff','#7fc4ff'].map((c,i)=><Gift key={s+i} x={(i-1)*1.25} c={c} label={s==='room'?`Gift ${i+1}`:['Pink','Lavender','Blue'][i]} open={p.open.includes(i)} on={()=>p.tapGift(i)}/>)}
{s==='quest'&&<>{([[-2.2,.8,2],[2.2,.5,0],[.8,3.2,-1]] as V[]).map((v,i)=>!p.found.includes(i)&&<Float key={i} speed={calm?0:4}><Tap p={v} on={()=>p.find(i)} label={['Pink crystal','Lavender flower','Golden star'][i]}>{i===2?<Star/>:<><mesh><octahedronGeometry args={[.35,i]}/><M c={i?'#8b72d9':'#ff5fa8'} g={.6}/></mesh></>}</Tap></Float>)}</>}
{(s==='cake'||s==='quest'||s==='finale')&&<Cake out={p.out} on={p.wish}/>}
{s==='finale'&&[-4,0,4].map((x,i)=><Float key={x} speed={6} floatIntensity={3}><Sparkles position={[x,5+i%2,-3]} count={n} scale={3} size={10} speed={3} color={['#ffb6d5','#ffe27a','#bde0fe'][i]}/></Float>)}
</Canvas>}