function fsAtmosphere(value){
 const actual=String(value||'').split(/预报|预计|可能|或许|也许|明天|将要|即将|将有|恐怕|快要/)[0]
   .replace(/(?:没有|无|未见|不再|未下|没下|并未|不下)(?:降|大|小)?[雨雪雾]/g,'')
   .replace(/(?:大|细|小|暴)?(?:雨|雪)(?:已经|刚刚|刚|已)?(?:停|过|后|歇|止|霁)|雾(?:已|渐)?(?:散|退)/g,'');
 const sky=actual.split(/转为|转成|渐转|转|放晴后/).at(-1);
 if(/花瓣|花雨|落樱|樱吹雪|桃花雪/.test(sky))return 'petal';
 if(/光雨|星雨|流星|光屑|光尘|孢子|萤光|发光花粉|金色花粉|光点/.test(sky))return 'glow';
 if(/暴雪|飘雪|小雪|大雪|风雪|细雪|降雪|雪花|飞雪|中雪|冰晶|下雪/.test(sky)||sky.trim()==='雪')return 'snow';
 if(/暴雨|大雨|倾盆|雷雨|雷阵雨|骤雨|瓢泼/.test(sky))return 'pour';
 if(/雨|细霖/.test(sky)&&!/雨停|雨后|雨过|雨歇|雨霁|雨云|欲雨|雨水残留|将雨/.test(sky))return 'rain';
 if(/雾|岚气|烟霭|云海|霜气/.test(sky))return 'mist';
 if(/晴|日照|阳光|晨曦|暖阳|夕照/.test(sky))return 'sun';
 return '';
}
