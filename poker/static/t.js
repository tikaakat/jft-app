// 紹介リンク（rel="sponsored"）が押された回数だけを数える。送るのは「どのリンクか（id）」と「どのページか（パス）」だけ。
// Cookie、端末の情報、入力した内容は送らない。送信は sendBeacon で行い、リンクの移動を待たせない。失敗しても画面には影響させない。
(function(){
  if(window.__ptAff)return; window.__ptAff=1;
  document.addEventListener('click',function(e){
    try{
      var a=e.target&&e.target.closest&&e.target.closest('a[rel~="sponsored"][data-aff]');
      if(!a)return;
      var body=JSON.stringify({id:a.getAttribute('data-aff'),p:location.pathname});
      if(navigator.sendBeacon&&navigator.sendBeacon('/e',body))return;
      fetch('/e',{method:'POST',body:body,keepalive:true}).catch(function(){});
    }catch(err){}
  },true);
})();
