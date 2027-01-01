"""Synthetic Turkish command corpus: disjoint train/test templates."""
import random
# Each intent has independent training and test phrasings. {n} is an integer slot.
TEMPLATES = {
 "kalk": (["kalk", "{n} metreye kalk", "{n} metre yükselerek kalk", "kalkış yap", "havalan", "irtifa {n} metre kalk"], ["{n} metre kalkış yap", "havaya kalk", "kalk ve yüksel"]),
 "in": (["in", "iniş yap", "yere in", "in aşağı", "yere iniş yap", "drone iniş yapsın"], ["hemen iniş yap", "yere alçal ve in", "in lütfen"]),
 "eve_dön": (["eve dön", "başlangıca dön", "kalkış yerine dön", "eve geri dön", "başlangıç noktasına dön", "üsse dön"], ["kalktığın yere dön", "eve dön lütfen"]),
 "bekle": (["dur", "bekle", "olduğun yerde bekle", "hareket etmeden dur", "burada bekle", "konumunu koru"], ["yerinde bekle", "burada dur lütfen"]),
 "git:ileri": (["{n} metre ileri git", "ileri {n} metre git", "{n} metre ileri ilerle", "ileri doğru {n} metre", "{n} metre öne git", "öne {n} metre"], ["ileri {n} metre ilerle", "{n} metre öne doğru git"]),
 "git:geri": (["{n} metre geri git", "geri {n} metre git", "{n} metre geriye gel", "geri doğru {n} metre", "{n} metre arkaya git", "geriye {n} metre"], ["geri {n} metre ilerle", "{n} metre arkaya doğru git"]),
 "git:sol": (["{n} metre sola git", "sola {n} metre git", "{n} metre sola kay", "sola doğru {n} metre", "{n} metre sol tarafa git", "sola {n} metre kay"], ["sola {n} metre ilerle", "{n} metre sol tarafa kay"]),
 "git:sağ": (["{n} metre sağa git", "sağa {n} metre git", "{n} metre sağa kay", "sağa doğru {n} metre", "{n} metre sağ tarafa git", "sağa {n} metre kay"], ["sağa {n} metre ilerle", "{n} metre sağ tarafa kay"]),
 "irtifa:artır": (["{n} metre yüksel", "{n} metre yukarı çık", "yukarı {n} metre çık", "irtifayı {n} metre artır", "{n} metre yükselir misin", "{n} metre yukarı git"], ["yukarıya {n} metre çık", "{n} metre daha yüksel"]),
 "irtifa:azalt": (["{n} metre alçal", "{n} metre aşağı in", "aşağı {n} metre in", "irtifayı {n} metre azalt", "{n} metre alçalır mısın", "{n} metre aşağı git"], ["aşağıya {n} metre in", "{n} metre daha alçal"]),
 "dön:sağ": (["{n} derece sağa dön", "sağa {n} derece dön", "sağa doğru {n} derece dön", "{n} derece sağa çevir", "sağ tarafa {n} derece dön", "sağa dönüş {n} derece"], ["{n} derece sağa doğru dön", "sağa {n} derece çevir"]),
 "dön:sol": (["{n} derece sola dön", "sola {n} derece dön", "sola doğru {n} derece dön", "{n} derece sola çevir", "sol tarafa {n} derece dön", "sola dönüş {n} derece"], ["{n} derece sola doğru dön", "sola {n} derece çevir"]),
 "hız": (["hızı saniyede {n} metre yap", "hız {n} metre saniye", "hızı {n} yap", "hızını {n} yap", "yavaşla", "saniyede {n} metre hız"], ["hızı saniyede {n} metreye ayarla", "hız {n} olsun"]),
 "onay": (["onayla", "onay ver", "evet onayla", "komutu onayla", "onaylıyorum", "kabul et"], ["onay ver lütfen", "işlemi onayla"]),
 "iptal": (["iptal", "iptal et", "komutu iptal et", "vazgeç", "işlemi iptal et", "reddet"], ["iptal et lütfen", "komuttan vazgeç"]),
 "reddet": (["merhaba", "hava güzel", "nasılsın", "bugün günlerden ne", "kahve içelim", "uçak nedir", "motoru çalıştır", "kalkma", "ileri gitme", "iki metre", "sağa dönme", "kalk ve in", "eve dönme", "bu bir deneme"], ["günaydın", "ders kaçta", "drone nasıl çalışıyor", "beş metre", "motoru durdur", "merhaba arkadaşım", "inme", "ileri git ve sola dön"]),
}
NUM_WORDS={1:"bir",2:"iki",3:"üç",4:"dört",5:"beş",6:"altı",7:"yedi",8:"sekiz",9:"dokuz",10:"on",30:"otuz",45:"kırk beş",60:"altmış",90:"doksan",180:"yüz seksen"}
def corpus(split):
    result=[]
    for label, pair in TEMPLATES.items():
        templates = pair[split=="test"]
        nums = [30,45,90,180] if label.startswith("dön:") else [1,2,3] if label=="hız" else [1,2,3,4,5]
        for template in templates:
            if "{n}" not in template:
                result.append((template,label, None))
                continue
            for n in nums:
                for form in [str(n),NUM_WORDS[n]]:
                    result.append((template.format(n=form),label,n))
    # No duplicate training examples or shared literal train/test samples.
    return list(dict.fromkeys(result))
