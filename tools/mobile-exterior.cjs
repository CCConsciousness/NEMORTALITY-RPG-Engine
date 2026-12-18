const {chromium,devices}=require('playwright');
const fs=require('node:fs'),http=require('node:http'),path=require('node:path'),assert=require('node:assert/strict');
(async()=>{
 fs.mkdirSync('mobile-evidence',{recursive:true});
 const server=http.createServer((req,res)=>{const p=path.resolve('.'+decodeURIComponent(new URL(req.url,'http://localhost').pathname));const file=p===process.cwd()?path.join(p,'index.html'):p;if(!file.startsWith(process.cwd()+path.sep)){res.writeHead(403).end();return}fs.readFile(file,(err,data)=>{if(err){res.writeHead(404).end();return}res.setHeader('Content-Type',({'.html':'text/html','.js':'text/javascript','.json':'application/json','.png':'image/png','.jpg':'image/jpeg'})[path.extname(file)]||'application/octet-stream');res.end(data)})});
 await new Promise(r=>server.listen(0,'127.0.0.1',r));
 let browser,page;const errors=[],metrics={};
 try{
 browser=await chromium.launch({args:['--no-sandbox']});
 page=await browser.newPage({...devices['Pixel 5']});
 page.on('pageerror',e=>errors.push(e.message));page.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
 await page.addInitScript(()=>{window.renderEvidence={sprites:[],frames:[]};const original=CanvasRenderingContext2D.prototype.drawImage;CanvasRenderingContext2D.prototype.drawImage=function(img,...args){const start=performance.now();const result=original.call(this,img,...args);if(img instanceof HTMLImageElement&&img.src.includes('/sprites/')){if(!window.renderEvidence.sprites.includes(img.src))window.renderEvidence.sprites.push(img.src)}if(this.canvas.id==='world')window.renderEvidence.frames.push(performance.now());return result}});
 await page.goto('http://127.0.0.1:'+server.address().port+'/',{waitUntil:'load'});
 // Chapter I released the exterior; exercise the unmodified production page.
 const selection=page.locator('#characterSelection');
 await selection.waitFor({state:'visible'});
 await selection.getByRole('button',{name:'Man',exact:true}).tap();
 await selection.getByRole('button',{name:'Prefer not to specify',exact:true}).tap();
 await page.getByRole('button',{name:'Save appearance',exact:true}).tap();
 await selection.waitFor({state:'hidden'});
 assert(await page.locator('#room').isVisible(),'Bedroom not visible on initial load');
 assert(await page.locator('#world').isHidden(),'Exterior visible before leaving the bedroom');
 assert(await page.locator('#controls').isHidden(),'Exterior controls visible in bedroom');
 assert(await page.locator('#exit').isVisible(),'Released bedroom exit is unavailable');
 await page.locator('#chapterDoor').tap();
 await page.locator('#world').waitFor({state:'visible',timeout:20000});
 const journal=page.locator('#rpgPanel');
 await journal.getByRole('heading',{name:'Chapter I — Beyond the Bedroom',exact:true}).waitFor({state:'visible'});
 await journal.getByRole('button',{name:'Close',exact:true}).tap();
 await journal.waitFor({state:'hidden'});
 // Visibility does not imply asynchronous atlas images have been decoded and painted.
 const spriteWaitStart=Date.now();
 try {
 await page.waitForFunction(()=>window.renderEvidence.sprites.length>0,{},{timeout:20000});
 } finally {
 metrics.spriteWaitMs=Date.now()-spriteWaitStart;
 metrics.sprites=await page.evaluate(()=>window.renderEvidence.sprites);
 }
 await page.screenshot({path:'mobile-evidence/exterior.png'});
 metrics.status=await page.locator('#status').innerText();metrics.visible=await page.locator('#world').isVisible();
 assert(metrics.visible,'Exterior canvas not visible');assert(!/error/i.test(metrics.status),metrics.status);
 const evidence=await page.evaluate(()=>window.renderEvidence);metrics.sprites=evidence.sprites;assert(evidence.sprites.length>0,'No production atlas sprites actually drawn');
 const before=metrics.status;const location=text=>text.split(' · ')[0];const idleFrames=evidence.frames;await page.evaluate(()=>{window.renderEvidence.frames=[]});
 for(const direction of ['1,0','0,1','-1,0','0,-1']){await page.locator('[data-d="'+direction+'"]').tap();await page.waitForTimeout(1900);if(location(await page.locator('#status').innerText())!==location(before))break}
 assert.notEqual(location(await page.locator('#status').innerText()),location(before),'Touch navigation did not change location');
 metrics.idleFrameCount=idleFrames.length;metrics.navigationInput='touch';
 metrics.afterNavigation=await page.locator('#status').innerText();assert.notEqual(metrics.afterNavigation,before,'Navigation did not change status');assert(!/error/i.test(metrics.afterNavigation),metrics.afterNavigation);
 await page.locator('#investigateControl').click();assert(await page.locator('dialog[open]').isVisible(),'Investigation did not open');await page.screenshot({path:'mobile-evidence/interaction.png'});
 const frames=await page.evaluate(()=>window.renderEvidence.frames);const gaps=frames.slice(1).map((t,i)=>t-frames[i]);metrics.renderIntervalsMs=gaps;metrics.medianIntervalMs=gaps.sort((a,b)=>a-b)[Math.floor(gaps.length/2)];metrics.fastFrameIntervalsMs=gaps.filter(n=>n>0&&n<50);metrics.fastFrameMedianMs=metrics.fastFrameIntervalsMs[Math.floor(metrics.fastFrameIntervalsMs.length/2)]??null;metrics.errors=errors;assert(!errors.some(e=>/Exterior render failure|ReferenceError|TypeError/.test(e)),errors.join('; '));
 }catch(e){metrics.failure=e.stack;process.exitCode=1;if(page)await page.screenshot({path:'mobile-evidence/failure.png'}).catch(()=>{});}
 finally{metrics.errors=errors;fs.writeFileSync('mobile-evidence/results.json',JSON.stringify(metrics,null,2));console.log(JSON.stringify(metrics,null,2));if(browser)await browser.close();server.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
