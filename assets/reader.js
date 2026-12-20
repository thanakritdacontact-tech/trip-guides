const jump = document.querySelector('#jump');
if (jump) {
  jump.onchange = () => { location.hash = jump.value };
  const sheets = [...document.querySelectorAll('.sheet')];
  function current() {
    const page = sheets.findLast(p => p.getBoundingClientRect().top <= 100) || sheets[0];
    jump.value = page.id;
  }
  window.addEventListener('scroll',current,{passive:true});
  current();
  const dialog = document.querySelector('dialog');
  const close = () => dialog.close();
  dialog.onclick = e => {if (e.target === dialog || e.target.closest('button')) close()};
  document.querySelectorAll('main img').forEach(img => {
    img.onclick = () => {
      dialog.querySelector('img').src = img.src;
      dialog.querySelector('p').textContent = img.alt;
      dialog.showModal();
    };
    img.onkeydown = e => {
      if (e.key === 'Enter' || e.key === ' ') {e.preventDefault(); img.click()}
    };
  });
  document.querySelector('#share').onclick = async () => {
    const url = location.href.split('#')[0] + '#' + jump.value;
    try {
      if(navigator.share) return await navigator.share({title:document.title,url});
      await navigator.clipboard.writeText(url);
      const toast = document.querySelector('output');
      toast.hidden=false;
      toast.textContent='คัดลอกลิงก์หน้านี้แล้ว';
      setTimeout(()=>toast.hidden=true,2200);
    } catch(e) {if(e.name !== 'AbortError') prompt('คัดลอกลิงก์',url)}
  };
}
