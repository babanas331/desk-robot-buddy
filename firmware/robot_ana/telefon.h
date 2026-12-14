// Telefon sayfası: robot kendi içinde küçük bir web sayfası yayınlar (26 Kasım 2026).
// Telefon robotla AYNI Wi-Fi'ye bağlıyken tarayıcıdan http://robot.local ya da robotun ekranında yazan adres açılır.
// Uygulama gerekmez; aile de aynı adresi açar. İsteğe bağlı kısa şifre için gizli.h'ye şunu ekle:  #define KUMANDA_PIN "1234"
#pragma once
#include <WebServer.h>
#include <ESPmDNS.h>

#ifndef KUMANDA_PIN
#define KUMANDA_PIN ""    // boş = şifresiz
#endif

static const char TELEFON_SAYFASI[] PROGMEM = R"HTML(<!doctype html>
<html lang="tr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,user-scalable=no">
<meta name="apple-mobile-web-app-capable" content="yes">
<title>Masa Robotu</title>
<style>
:root{--bg:#14181f;--fg:#eef1f5;--btn:#262e3a;--acc:#3ea6ff;--red:#e5484d;--mut:#8b96a5}
@media (prefers-color-scheme:light){:root{--bg:#f2f4f7;--fg:#14181f;--btn:#dde2ea;--mut:#5b6573}}
input{-webkit-user-select:text;user-select:text}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent;user-select:none;-webkit-user-select:none;touch-action:manipulation}
body{margin:0;background:var(--bg);color:var(--fg);font:16px system-ui,sans-serif;padding:12px max(16px,env(safe-area-inset-right)) 24px max(16px,env(safe-area-inset-left));max-width:480px;margin-inline:auto}
h1{font-size:20px;margin:6px 0 2px}
#durum{color:var(--mut);font-size:14px;min-height:20px;margin-bottom:10px}
#durum.kotu{color:var(--red)}
.izgara{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin-bottom:10px}
button{font:inherit;color:var(--fg);background:var(--btn);border:0;border-radius:14px;min-height:64px;font-size:18px}
button:active{background:var(--acc);color:#fff}
.ok{font-size:30px;touch-action:none}
.dur{background:var(--red);color:#fff;font-weight:600;touch-action:none}
.ikili{display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:10px}
.soyle{display:flex;gap:10px;margin-top:6px}
input{font:inherit;flex:1;min-width:0;padding:12px;border-radius:12px;border:1px solid var(--mut);background:var(--bg);color:var(--fg)}
.soyle button{min-height:48px;padding:0 16px}
#pin{display:none;position:fixed;inset:0;background:var(--bg);padding:24px 16px}
#pin.ac{display:block}
.not{color:var(--mut);font-size:13px;margin-top:14px}
</style></head><body>
<h1>Masa Robotu</h1>
<div id="durum">bağlanıyor...</div>
<div class="izgara">
<span></span><button class="ok" id="b_ileri">&#9650;</button><span></span>
<button class="ok" id="b_sola">&#9664;</button><button class="dur" id="b_dur">DUR</button><button class="ok" id="b_saga">&#9654;</button>
<span></span><button class="ok" id="b_geri">&#9660;</button><span></span>
</div>
<div class="ikili">
<button data-c="selam">Selam ver</button><button data-c="dans">Dans et</button>
<button data-c="dinle">Beni dinle</button><span></span>
<button data-c="seseks">Ses &minus;</button><button data-c="sesart">Ses +</button>
</div>
<div class="soyle"><input id="metin" maxlength="120" placeholder="Robota söyletmek istediğin söz"><button id="b_soyle">Söylet</button></div>
<div class="not">Yürüme tuşuna basılı tuttukça robot adım adım yürür, bırakınca mevcut adımı bitirip durur. Pil azsa ya da düştüyse yürümez.</div>
<div id="pin"><h1>Şifre</h1><p id="pinM">Robotun şifresini yaz.</p><div class="soyle"><input id="pinK" type="password" inputmode="numeric"><button id="pinB">Tamam</button></div></div>
<script>
var pin='';try{pin=localStorage.getItem('pin')||''}catch(e){}
var dEl=document.getElementById('durum');
function q(){return pin?'&p='+encodeURIComponent(pin):''}
function yaz(t,kotu){dEl.textContent=t;dEl.className=kotu?'kotu':''}
function iste(yol,say){
  return fetch(yol+q(),{cache:'no-store'}).then(function(r){
    if(r.status==401){if(pin)document.getElementById('pinM').textContent='Şifre yanlış, tekrar dene.';document.getElementById('pin').className='ac';return null}
    return r.text()}).catch(function(){yaz('Robota ulaşılamıyor',1);return null})}
var msjZ=0;
function gon(c){iste('/k?c='+c).then(function(t){if(t&&t!='ok'){msjZ=Date.now();yaz(t,!(t=='Dinliyorum'||t.indexOf('Ses')==0))}})}
function tut(id,c){
  var el=document.getElementById(id),iv=null;
  function bas(e){if(e.button>0)return;e.preventDefault();gon(c);if(!iv)iv=setInterval(function(){gon(c)},450)}
  function birak(){if(iv){clearInterval(iv);iv=null}}
  el.addEventListener('pointerdown',bas);
  ['pointerup','pointerleave','pointercancel'].forEach(function(n){el.addEventListener(n,birak)});
  el.addEventListener('contextmenu',function(e){e.preventDefault()});
}
tut('b_ileri','ileri');tut('b_geri','geri');tut('b_sola','sola');tut('b_saga','saga');
document.getElementById('b_dur').addEventListener('click',function(){gon('dur')});
document.querySelectorAll('[data-c]').forEach(function(b){b.addEventListener('click',function(){gon(b.getAttribute('data-c'))})});
document.getElementById('metin').addEventListener('keydown',function(e){if(e.key=='Enter')document.getElementById('b_soyle').click()});
document.getElementById('b_soyle').addEventListener('click',function(){
  var m=document.getElementById('metin');if(!m.value.trim())return;
  iste('/s?t='+encodeURIComponent(m.value.trim())).then(function(t){if(t){yaz(t=='ok'?'Söylüyor...':t,t!='ok');if(t=='ok')m.value=''}})});
document.getElementById('pinB').addEventListener('click',function(){
  pin=document.getElementById('pinK').value;try{localStorage.setItem('pin',pin)}catch(e){}
  document.getElementById('pin').className='';ping()});
function ping(){iste('/d').then(function(t){
  if(!t||Date.now()-msjZ<3000)return;try{var d=JSON.parse(t);yaz('Pil %'+d.pil+' · ses '+d.ses+(d.hareket?' · hareket ediyor':'')+(d.uyku?' · uyuyor':''),0)}catch(e){}})}
ping();setInterval(ping,2000);
</script></body></html>)HTML";

static WebServer telefonSunucu(80);
static volatile uint32_t telefonSon = 0;   // telefondan en son istek gelen an (Wi-Fi uykusu için)
static bool telefonBasladi = false;
static bool telefonUykuAcik = true;

static bool telefonYetkili() {
  if (!strlen(KUMANDA_PIN)) return true;
  if (telefonSunucu.arg("p") == KUMANDA_PIN) return true;
  telefonSunucu.send(401, "text/plain", "pin");
  return false;
}
