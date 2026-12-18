/* Original "Aurora Array" boot artwork. Rounded glass planes, crossed light
 * ribbons and custom vector lettering. Coordinates are authored for 16:10. */
import { pngRgb } from './format.mjs';
export const WIDTH = 960, HEIGHT = 600, FPS = 24, INTRO = 48, LOOP = 24;
const W=WIDTH,H=HEIGHT;
const clamp=(v, lo=0, hi=1)=>Math.min(hi,Math.max(lo,v));
const smooth=(a,b,x)=>{const t=clamp((x-a)/(b-a));return t*t*(3-2*t)};
const mix=(a,b,t)=>a+(b-a)*t;
const base = Buffer.alloc(W*H*3);
for(let y=0;y<H;y++) for(let x=0;x<W;x++){
  const u=x/W,v=y/H;
  const a=Math.exp(-5.9*((u-.30)**2+(v-.43)**2));
  const b=Math.exp(-8*((u-.77)**2+(v-.32)**2));
  const vgn=clamp(1-1.1*Math.hypot(u-.5,v-.48));
  const p=(y*W+x)*3;
  base[p]=Math.round((5+3*a+16*b)*vgn+3);
  base[p+1]=Math.round((8+35*a+7*b)*vgn+5);
  base[p+2]=Math.round((14+29*a+34*b)*vgn+9);
}
const px=(buf,x,y,c,a)=>{
  if(a<=0)return;
  a=clamp(a);const i=(y*W+x)*3;
  buf[i]=Math.round(mix(buf[i],c[0],a));
  buf[i+1]=Math.round(mix(buf[i+1],c[1],a));
  buf[i+2]=Math.round(mix(buf[i+2],c[2],a));
};
function glass(buf,cx,cy,w,h,r,angle,alpha,light,phase){
  const co=Math.cos(angle),si=Math.sin(angle);
  const extent=Math.hypot(w,h)/2+20;
  const xmin=Math.max(0,Math.floor(cx-extent)),xmax=Math.min(W-1,Math.ceil(cx+extent));
  const ymin=Math.max(0,Math.floor(cy-extent)),ymax=Math.min(H-1,Math.ceil(cy+extent));
  for(let y=ymin;y<=ymax;y++)for(let x=xmin;x<=xmax;x++){
    const dx=x-cx,dy=y-cy,xx=co*dx+si*dy,yy=-si*dx+co*dy;
    const qx=Math.abs(xx)-(w/2-r),qy=Math.abs(yy)-(h/2-r);
    const d=Math.hypot(Math.max(qx,0),Math.max(qy,0))+Math.min(Math.max(qx,qy),0)-r;
    if(d>18)continue;
    const edgeG=Math.exp(-Math.abs(d)*.18), shape=clamp(.5-d);
    const grad=clamp(.5+xx/w-yy/h);
    const shimmer=Math.exp(-(((xx/w-.40*Math.sin(phase))/.18)**2));
    const tint=[mix(light[0]*.4,light[0],grad),mix(light[1]*.35,light[1],grad),mix(light[2]*.42,light[2],grad)];
    const edge=(.5+shimmer*.4)*clamp(1.4-Math.abs(d));
    px(buf,x,y,light,edgeG*.055*alpha);
    px(buf,x,y,tint,shape*alpha*(.14+.13*grad+.10*shimmer));
    px(buf,x,y,[mix(light[0],244,grad*.4),mix(light[1],255,grad*.4),mix(light[2],255,grad*.4)],edge*alpha);
  }
}
function line(buf,x1,y1,x2,y2,r,color,alpha,glow=0){
  const pad=r+glow+2,minx=Math.max(0,Math.floor(Math.min(x1,x2)-pad)),maxx=Math.min(W-1,Math.ceil(Math.max(x1,x2)+pad)),miny=Math.max(0,Math.floor(Math.min(y1,y2)-pad)),maxy=Math.min(H-1,Math.ceil(Math.max(y1,y2)+pad));
  const dx=x2-x1,dy=y2-y1,len=dx*dx+dy*dy;
  for(let y=miny;y<=maxy;y++)for(let x=minx;x<=maxx;x++){
    const t=len?clamp(((x-x1)*dx+(y-y1)*dy)/len):0;
    const d=Math.hypot(x-(x1+t*dx),y-(y1+t*dy));
    if(glow&&d<r+glow)px(buf,x,y,color,alpha*.15*clamp(1-(d-r)/glow)**2);
    px(buf,x,y,color,alpha*clamp(r+.55-d));
  }
}
function stroke(buf,pts,r,color,alpha,glow=0){
 for(let i=1;i<pts.length;i++)line(buf,...pts[i-1],...pts[i],r,color,alpha,glow);
}
// A hand-authored vector alphabet of just the glyphs needed for the project
// wordmark; rounded terminals give a clear contemporary geometric type style.
const glyphs={
 G:[.82,[[[.95,.19],[.75,.04],[.31,.04],[.08,.25],[.08,.77],[.31,.98],[.73,.98],[.94,.78],[.94,.55],[.60,.55]]]],
 a:[.70,[[[.85,.36],[.60,.27],[.29,.33],[.10,.56],[.10,.76],[.29,.96],[.58,.96],[.88,.78],[.88,.32],[.88,.98]]]],
 m:[1.02,[[[.06,.98],[.06,.31],[.06,.48],[.25,.29],[.43,.29],[.57,.45],[.57,.98]],[[.57,.47],[.76,.29],[.92,.30],[1.03,.50],[1.03,.98]]]],
 e:[.72,[[[.12,.61],[.86,.61],[.84,.47],[.66,.29],[.35,.29],[.10,.47],[.10,.78],[.31,.96],[.67,.96],[.82,.86]]]],
 X:[.85,[[[.05,.04],[.95,.98]],[[.94,.04],[.05,.98]]]],
 O:[.88,[[[.30,.04],[.72,.04],[.95,.25],[.95,.75],[.72,.98],[.30,.98],[.06,.75],[.06,.25],[.30,.04]]]],
 S:[.72,[[[.9,.16],[.71,.04],[.29,.04],[.09,.25],[.16,.44],[.78,.60],[.9,.76],[.71,.98],[.29,.98],[.05,.84]]]],
 ' ':[.40,[]],
 P:[.75,[[[.10,.98],[.10,.04],[.68,.04],[.87,.20],[.87,.43],[.68,.59],[.10,.59]]]],
 C:[.78,[[[.91,.19],[.72,.04],[.30,.04],[.08,.25],[.08,.76],[.30,.98],[.72,.98],[.91,.82]]]]
};
function wordmark(buf, text, cx, y, h, alpha){
  const spacing=.19*h;
  const widths=[...text].map(c=>glyphs[c][0]*h);
  let x=cx-(widths.reduce((a,b)=>a+b,0)+spacing*(text.length-1))/2;
  for(const [i,char] of [...text].entries()){
    const [fw,paths]=glyphs[char];
    const color=i>=text.length-2?[119,244,202]:[229,245,246];
    for(const path of paths)stroke(buf,path.map(([u,v])=>[x+u*h*.84,y+v*h]),h*.048,color,alpha,3.8);
    x+=fw*h+spacing;
  }
}
export function frame(part,index){
  const intro=part===0, p=intro?index/(INTRO-1):1;
  const settle=smooth(0,.76,p),appear=smooth(.05,.46,p),typeAlpha=smooth(.28,.82,p);
  const phase=intro?0:index/LOOP*Math.PI*2;
  const breath=Math.sin(phase)*2.6;
  const buf=Buffer.from(base),cx=W/2,cy=252;
  // The pre-roll converges from opposite sides into a three-panel glass array.
  glass(buf,cx-48-145*(1-settle),cy+16+18*(1-settle)+breath,192,138,25,-.27-.12*(1-settle),appear*.80,[102,218,237],phase);
  glass(buf,cx+52+139*(1-settle),cy+16+14*(1-settle)-breath,192,138,25,.27+.12*(1-settle),appear*.68,[147,149,255],phase);
  glass(buf,cx,cy-8-60*(1-settle),226,156,27,0,appear,[123,244,201],phase);
  const ma=smooth(.18,.70,p),s=mix(.65,1,settle);
  const tx=x=>cx+x*s,ty=y=>cy-8+y*s;
  // Original emblem: interlocking crossed parallel light ribbons.
  stroke(buf,[[-43,30],[-6,-9],[13,-9],[43,-40]].map(([x,y])=>[tx(x),ty(y)]),6.0,[138,247,210],ma,15);
  stroke(buf,[[-43,-40],[-13,-9],[6,11],[43,43]].map(([x,y])=>[tx(x),ty(y)]),6.0,[220,247,255],ma,10);
  stroke(buf,[[-33,40],[1,6],[17,6],[32,-9]].map(([x,y])=>[tx(x),ty(y)]),2.1,[130,215,254],ma*.78,6);
  wordmark(buf,'GameXOS PC',cx,385+17*(1-settle),40,typeAlpha);
  // A pair of subtle breathing underlines, never a fake progress indicator.
  const under=.59+.18*Math.sin(phase);
  line(buf,cx-38,450,cx-5,450,1.1,[118,241,202],typeAlpha*under,4);
  line(buf,cx+5,450,cx+38,450,1.1,[136,179,255],typeAlpha*under,4);
  return pngRgb(W,H,buf);
}
