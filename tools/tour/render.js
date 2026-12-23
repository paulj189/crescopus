const {chromium}=require('playwright');const {spawn}=require('child_process');
async function open(){
  const b=await chromium.launch(); const pg=await b.newPage({viewport:{width:1920,height:1080}});
  await pg.goto('file://'+__dirname+'/tour.html'); await pg.evaluate(()=>document.fonts.ready); await pg.waitForTimeout(800);
  return {b,pg};
}
(async()=>{
  const mode=process.argv[2]; const {b,pg}=await open();
  if(mode==='preview'){ for(const t of process.argv.slice(3)){ await pg.evaluate(t=>seek(t),+t); await pg.screenshot({path:`p_${t}.jpg`,type:'jpeg',quality:80}); } await b.close(); return; }
  const fps=30,timeline=45.5,dur=60,N=Math.round(fps*dur);   // play the 45.5s timeline over 60s
  const ff=spawn('ffmpeg',['-y','-v','error','-f','image2pipe','-framerate',''+fps,'-c:v','mjpeg','-i','-','-c:v','libx264','-preset','slow','-crf','26','-pix_fmt','yuv420p','-movflags','+faststart','out.mp4'],{stdio:['pipe','inherit','inherit']});
  // Several browsers each take the next frame of a batch; batches are written in order.
  const workers=[{b,pg}]; while(workers.length<4) workers.push(await open());
  for(let i=0;i<N;i+=workers.length){
    const bufs=await Promise.all(workers.slice(0,N-i).map(async(w,k)=>{ await w.pg.evaluate(t=>seek(t),(i+k)/fps*timeline/dur); return w.pg.screenshot({type:'jpeg',quality:92}); }));
    for(const buf of bufs) if(!ff.stdin.write(buf)) await new Promise(r=>ff.stdin.once('drain',r));
  }
  ff.stdin.end(); await new Promise(r=>ff.on('close',r)); await Promise.all(workers.map(w=>w.b.close()));
})();
