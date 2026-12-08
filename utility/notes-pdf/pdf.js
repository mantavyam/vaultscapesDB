const puppeteer=require('puppeteer');const path=require('path');
(async()=>{
 const [inp,out]=process.argv.slice(2);
 const b=await puppeteer.launch({browser:'firefox',executablePath:'/Applications/Firefox.app/Contents/MacOS/firefox',headless:true});
 const p=await b.newPage();
 await p.goto('file://'+path.resolve(inp),{waitUntil:'networkidle0',timeout:120000});
 await p.evaluate(async()=>{await document.fonts.ready; await Promise.all([...document.images].map(i=>i.complete?0:new Promise(r=>{i.onload=i.onerror=r})));window.dispatchEvent(new Event('beforeprint'));});
 await new Promise(r=>setTimeout(r,1500));
 await p.pdf({path:out,format:'A4',printBackground:true,preferCSSPageSize:true});
 await b.close();
})().catch(e=>{console.error(e);process.exit(1)});
