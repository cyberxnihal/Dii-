// Put a licensed track at public/audio/music.mp3. Without it, a soft synth melody plays.
export const MUSIC_URL='./audio/music.mp3';
let ctx:AudioContext,gain:GainNode,el:HTMLAudioElement,timer=0,vol=.4,muted=false;
export function beep(f=880,len=.3){if(!ctx||muted)return;const o=ctx.createOscillator(),g=ctx.createGain();o.frequency.value=f;
g.gain.setValueAtTime(.25,ctx.currentTime);g.gain.exponentialRampToValueAtTime(.001,ctx.currentTime+len);o.connect(g).connect(gain);o.start();o.stop(ctx.currentTime+len)}
export function setVolume(v:number,m:boolean){vol=v;muted=m;if(el){el.volume=v;el.muted=m}if(gain)gain.gain.value=v}
const synth=()=>{clearInterval(timer);let i=0;const n=[523,659,784,988,880,784,659,587];timer=window.setInterval(()=>beep(n[i++%8],1.6),600)};
export function play(){ctx??=new AudioContext();if(!gain){gain=ctx.createGain();gain.connect(ctx.destination);gain.gain.value=vol}ctx.resume();
if(!el){el=new Audio(MUSIC_URL);el.loop=true}el.volume=vol;el.muted=muted;el.play().catch(synth)}
export function pause(){el?.pause();clearInterval(timer)}