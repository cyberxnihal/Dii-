import {useEffect,useState} from 'react';import World from './World';import {useSave,Scene} from './store';import {play,pause,setVolume,beep} from './audio';
const LETTER=`Dear Pragya,

Happy 15th Birthday! ❤️

I don't always express it, but having you as my little sister makes life more special.

Sometimes we fight, sometimes we annoy each other, and sometimes we laugh over the most random things.

You may be my little sister, but you'll always have a special place in my life.

Keep smiling, keep learning, keep dreaming, and never stop being yourself.

I hope this new year brings you happiness, confidence, beautiful memories, and countless reasons to smile.

And remember, no matter how much we fight, your brother will always be there cheering for you.

Happy Birthday, Pragya!

With lots of love,
Your Brother ❤️`;
const GIFTS=["May your days always be filled with happiness and laughter!","Never stop dreaming, exploring, and discovering new things!","You're my permanent partner in annoying each other!"];
const SCAN=['WAIT A SECOND, PRAGYA...','SYSTEM SCANNING...','Birthday Girl Detected.','Age: 15','Cuteness Level: Too High ⚠️','Annoying Brother Probability: 100%','SIBLING.exe','ERROR 404: PEACE NOT FOUND 😂','Reason: "Pragya has successfully completed another year of annoying her brother."',"Jokes apart... No matter how much we fight, argue, or annoy each other, you'll always be my favourite little troublemaker.",'Keep shining, little sister.','HAPPY 15TH BIRTHDAY, PRAGYA! ❤️'];
const gl=(()=>{try{return !!document.createElement('canvas').getContext('webgl2')}catch{return false}})();
const Confetti=()=><div className="confetti" aria-hidden>{Array.from({length:40},(_,i)=><i key={i} style={{left:`${(i*37)%100}%`,animationDelay:`${(i%10)*.3}s`,background:['#ffb6d5','#c8b6ff','#bde0fe','#ffe27a'][i%4]}}/>)}</div>;
export default function App(){
const{done,quality,complete,setQ,reset}=useSave();
const[scene,setScene]=useState<Scene>('load'),[got,setGot]=useState<number[]>([]),[time,setTime]=useState(45),[paused,setPaused]=useState(false),[open,setOpen]=useState<number[]>([]),[tries,setTries]=useState(3),[msg,setMsg]=useState(''),[found,setFound]=useState<number[]>([]),[out,setOut]=useState(false),[n,setN]=useState(0),[music,setMusic]=useState(false),[vol,setVol]=useState(.4),[mute,setMute]=useState(false),[menu,setMenu]=useState(false);
const go=(s:Scene)=>{setScene(s);setGot([]);setTime(45);setPaused(false);setOpen([]);setTries(3);setMsg('');setFound([]);setOut(false);setN(0);setMenu(false)};
useEffect(()=>{const t=setTimeout(()=>setScene(s=>s==='load'?'portal':s),2200);return()=>clearTimeout(t)},[]);
useEffect(()=>setVolume(vol,mute),[vol,mute]);
const won=got.length===10;
useEffect(()=>{if(scene!=='stars'||paused||won||time<=0)return;const t=setTimeout(()=>setTime(x=>x-1),1000);return()=>clearTimeout(t)},[scene,paused,won,time]);
useEffect(()=>{if(won)complete(1)},[won]);
useEffect(()=>{if(found.length===3){complete(3);setMsg('You did it, Pragya! Your birthday magic is ready!')}},[found]);
useEffect(()=>{const len=scene==='letter'?LETTER.length:scene==='sibling'?SCAN.length-1:0;if(n>=len)return;const t=setTimeout(()=>setN(n+1),scene==='letter'?(n?30:600):1700);return()=>clearTimeout(t)},[scene,n]);
const tapGift=(i:number)=>{if(scene==='room'){setOpen(o=>[...o,i]);setMsg(GIFTS[i]);beep(990);return}
if(open.includes(1)||!tries)return;if(i===1){setOpen([1]);complete(2);setMsg("You're clever, curious, and full of surprises!");beep(1200,1)}else{setTries(tries-1);setMsg(tries>1?'Not that one. Read the clues again.':'No tries left. Start again, the answer stays the same.');beep(200)}};
const wish=()=>{if(scene!=='cake')return;setOut(true);setMsg('May your 15th year be filled with happiness, laughter, and beautiful adventures!');beep(1100,1.5)};
const B=(label:string,to:Scene,locked=false)=><button disabled={locked} onClick={()=>go(to)}>{locked?'🔒 ':''}{label}</button>;
if(!gl)return <main className="fallback"><h1>Happy 15th Birthday, Pragya!</h1><p>This browser can't show the 3D world, but your letter is here.</p><pre>{LETTER}</pre></main>;
const intro=scene==='load'||scene==='portal';
return <main>
<World scene={scene} got={got} paused={paused} open={open} tapGift={tapGift} found={found} out={out} wish={wish}
take={i=>{if(time>0){setGot(g=>g.includes(i)?g:[...g,i]);beep(880+got.length*60)}}} find={i=>{setFound(f=>f.includes(i)?f:[...f,i]);beep(1000)}}/>
{!intro&&<header>{scene!=='home'?B('🏰 Kingdom','home'):<span>Challenges {done}/3</span>}<button onClick={()=>setMenu(!menu)} aria-expanded={menu}>⚙️ Menu</button></header>}
{menu&&<div className="panel menu">
<button onClick={()=>{music?pause():play();setMusic(!music)}}>{music?'Pause music':'Play music'}</button><button onClick={()=>setMute(!mute)}>{mute?'Unmute':'Mute'}</button>
<label>Volume <input type="range" max="1" step=".05" value={vol} onChange={e=>setVol(+e.target.value)}/></label>
<label>Quality <select value={quality} onChange={e=>setQ(e.target.value as typeof quality)}>{['low','medium','high'].map(q=><option key={q}>{q}</option>)}</select></label>
<button onClick={()=>{if(confirm('Reset all challenge progress?')){reset();go('home')}}}>Reset progress</button></div>}
<section className={'panel '+scene} aria-live="polite">
{scene==='load'&&<><div className="spin">⭐</div><p>Creating a little magic for Pragya...</p><button onClick={()=>go('home')}>Skip intro</button></>}
{scene==='portal'&&<><h1>Hey Pragya! 💗</h1><p>Your own little universe is waiting for you.</p><button onClick={()=>{play();setMusic(true);go('home')}}>Enter the magic ✨</button><button onClick={()=>go('home')}>Enter without music</button></>}
{scene==='home'&&<><h2>PRAGYA.exe</h2><nav>{B('⭐ Star hunt','stars')}{B('🎁 Gift puzzle','gifts',done<1)}{B('🔮 Magic quest','quest',done<2)}{B('🎂 Birthday cake','cake',done<3)}{B('🎀 Secret gifts','room',done<3)}{B('💌 Letter','letter',done<3)}</nav></>}
{scene==='stars'&&(won?<><p>Wonderful, Pragya! You found all the magical stars!</p>{B('Next challenge','gifts')}</>:time<=0?<><p>Time's up. Tip: catch the moving stars first.</p><button onClick={()=>go('stars')}>Try again</button></>:<><p>Tap 10 stars. Score {got.length*10}. {time}s left</p><progress max="10" value={got.length}/><button onClick={()=>setPaused(!paused)}>{paused?'Resume':'Pause'}</button><div className="keys">{Array.from({length:10},(_,i)=><button key={i} disabled={paused||got.includes(i)} onClick={()=>setGot(g=>[...g,i])}>Star {i+1}</button>)}</div></>)}
{scene==='gifts'&&<><p className="clue">“I am not wrapped in pink.<br/>I am not on the far left.<br/>A blue box sits to my right.”</p><p>{msg||'Which box am I?'} {!open.length&&`Tries: ${tries}`}</p>{open.length?B('Next challenge','quest'):!tries&&<button onClick={()=>go('gifts')}>Try again</button>}</>}
{scene==='quest'&&<><p>{msg||`Drag to look around. Tap the pink crystal (left), lavender flower (right) and golden star (near the towers). ${found.length}/3 collected`}</p>{found.length===3&&B('Go to the cake','cake')}</>}
{scene==='cake'&&<><p>{msg||'Close your eyes and think of something lovely.'}</p>{out?<><button onClick={()=>{setOut(false);setMsg('')}}>Light them again</button>{B('Open secret gifts','room')}</>:<button onClick={wish}>Make a wish ✨</button>}</>}
{scene==='room'&&<><p>{msg||'Tap each gift to open it.'}</p>{open.length>0&&B('Read your letter','letter')}</>}
{scene==='letter'&&<><h2>A Little Something From Your Brother 💌</h2><pre>{LETTER.slice(0,n)}</pre><button onClick={()=>setN(n<LETTER.length?LETTER.length:0)}>{n<LETTER.length?'Show it all':'Replay letter'}</button>{n>=LETTER.length&&B('One more thing…','sibling')}</>}
{scene==='sibling'&&<><div className="terminal">{SCAN.slice(0,n+1).map(l=><p key={l}>{l}</p>)}</div>{n>=SCAN.length-1&&B('See the grand finale','finale')}</>}
{scene==='finale'&&<><h1>Happy 15th Birthday, Pragya!</h1><p>Keep dreaming. Keep smiling. Keep shining.</p>{B('Celebrate again 🎉','sibling')}</>}
</section>
{(scene==='finale'||out||won&&scene==='stars'||scene==='sibling'&&n>=SCAN.length-1)&&<Confetti/>}
</main>}