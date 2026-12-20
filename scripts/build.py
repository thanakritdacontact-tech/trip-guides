"""Build and verify deployable HTML + PDF from the same static document."""
from render import ROOT,read,build,catalog
from playwright.sync_api import sync_playwright
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from threading import Thread
from functools import partial
import os,shutil,tempfile
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args):pass

def export(out,keys):
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(out)))
    Thread(target=server.serve_forever,daemon=True).start()
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_BIN'),args=['--disable-gpu'])
            page=browser.new_page(viewport={'width':800,'height':1040})
            page.emulate_media(media='print')
            for key,count in keys:
                page.goto(f'http://127.0.0.1:{server.server_port}/{key}/')
                page.evaluate('document.fonts.ready')
                broken=page.evaluate('[...document.images].filter(x=>x.src&&!x.naturalWidth).map(i=>i.src)')
                if broken:raise ValueError(broken)
                # Preserve the original WebP files on the web. Send JPEGs to the
                # print engine to avoid lossless bitmaps in the mobile download.
                page.evaluate("""async () => {
                  const cache = new Map();
                  for (const img of document.images) {
                    if (!img.src) continue;
                    if (!cache.has(img.src)) {
                      const c=document.createElement('canvas');
                      c.width=img.naturalWidth; c.height=img.naturalHeight;
                      const ctx=c.getContext('2d');
                      ctx.fillStyle='#fff';ctx.fillRect(0,0,c.width,c.height);
                      ctx.drawImage(img,0,0);
                      cache.set(img.src,c.toDataURL('image/jpeg',0.86));
                      c.width=0;
                    }
                    img.src=cache.get(img.src);
                  }
                  await Promise.all([...document.images].filter(i=>i.src).map(i=>i.decode()));
                  await document.fonts.ready;
                }""")
                stats=page.evaluate("""() => [...document.querySelectorAll('.sheet')].map(s=>{
                  const c=s.querySelector('.content');
                  if(c.scrollHeight>c.clientHeight+1)s.classList.add('tight');
                  return [s.id,c.scrollHeight-c.clientHeight,c.scrollWidth-c.clientWidth];
                })""")
                bad=[s for s in stats if max(s[1:])>2]
                if bad:raise ValueError(f'{key} overflow, split long sections {bad}')
                page.pdf(path=str(out/key/'guide.pdf'),prefer_css_page_size=True,print_background=True,display_header_footer=False)
                print(f'{key}: {count} sheets | {len(page.locator("img").all())-1} images')
            browser.close()
    finally:
        server.shutdown();server.server_close()
if __name__=='__main__':
    ids=read(ROOT/'catalog.json')
    if not ids or len(set(ids))!=len(ids): raise ValueError('Check catalog.json')
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        out=ROOT/tmp/'release';out.mkdir()
        shutil.copytree(ROOT/'assets',out/'assets')
        volumes=[build(key,out) for key in ids]
        catalog(out,[v for v,n in volumes])
        export(out,[(v[0],n) for v,n in volumes])
        if (ROOT/'dist').exists():shutil.rmtree(ROOT/'dist')
        out.rename(ROOT/'dist')
