# abg_safehouse — بيت بقبو سري | Safehouse with a secret basement

[![شاهد الشرح على يوتيوب | Watch the video](https://img.youtube.com/vi/wd7s87hCSsI/maxresdefault.jpg)](https://youtu.be/wd7s87hCSsI)

**الشرح الكامل بالفيديو | Full video (English subtitles):** https://youtu.be/wd7s87hCSsI

ماب FiveM: بيت كامل في Sandy Shores. داخله قبو سري مخفي:
- **المصباح:** المصباح بجانب السرير يحرّك السرير فيظهر درج تحت الأرض.
- **الباب السري:** تحت، في جدار البسطة، لوحة تنقلب فيظهر كيبورد ثلاثي الأبعاد. الرمز الصحيح يفتح باباً مخفياً في الجدار إلى الغرفة السرية.

*English summary below.*

---

## المميزات

- بيت مفروش بالكامل بخامات وإضاءة: صالة، مطبخ، غرفة نوم، وغرفة سرية فيها مكتب بثلاث شاشات وخوادم وجدار أسلحة وطاولة خريطة.
- **السرير المتحرك:** المصباح يشعل الضوء ويزيح السرير. الضغط مرة ثانية يطفئه ويرجع السرير.
- **الكيبورد الحقيقي:** مجسم داخل اللعبة بـ 38 زراً وشاشة تعرض المكتوب وكلمات GRANTED وDENIED وWAIT. تضغط الأزرار بالماوس أو بكيبورد جهازك.
- **الأمان:** الرمز محفوظ في السيرفر فقط ولا يصل للاعبين أبداً. الرمز الخاطئ يقفل اللوحة 3 ثوانٍ.
- **إغلاق تلقائي:** الباب يُغلق وحده بعد 20 ثانية، ولا يُغلق على شخص واقف فيه. داخل الغرفة زر للفتح والإغلاق.
- **أصوات:** للسرير والباب واللوحة والأزرار يسمعها من هو قريب.
- **مزامنة:** كل شيء متزامن بين اللاعبين، ومن يدخل لاحقاً يرى الحالة الصحيحة.

## المتطلبات

| المطلوب | ملاحظة |
|---|---|
| سيرفر FiveM | |
| [ox_target](https://github.com/overextended/ox_target) | للتفاعل مع المصباح واللوحة والزر |
| نسخة اللعبة | جُرّب على `sv_enforceGameBuild 3258` |

## التثبيت

1. ضع المجلد داخل `resources` باسم `abg_safehouse`.
2. في `server.cfg` بعد ox_target:
   ```cfg
   ensure abg_safehouse
   ```
3. **غيّر الرمز السري:** افتح `server/config.lua` وغيّر `Code = '1234'` إلى رمزك. يقبل أرقاماً وحروفاً إنجليزية، ولا يفرق بين الكبيرة والصغيرة.
4. شغّل السيرفر.

## المكان وطريقة التجربة

- **المكان:** Sandy Shores. الوقوف أمام الباب عند `1640.4, 3785.9, 34.5`.
- **الخطوات:**
  1. الباب الأمامي مفتوح دائماً.
  2. في غرفة النوم (يمين) استهدف المصباح بـ ox_target (Alt غالباً): يشتعل ويتحرك السرير.
  3. انزل الدرج، واستهدف اللوحة في جدار البسطة: تنقلب وتقترب الكاميرا من الكيبورد.
  4. اكتب الرمز واضغط ENTER: الباب السري يفتح.

## الإعدادات

| الملف | ماذا فيه |
|---|---|
| `server/config.lua` | الرمز السري فقط. هذا الملف لا يُرسل للاعبين |
| `shared/config.lua` | مدة بقاء الباب مفتوحاً، مدة القفل بعد رمز خاطئ، طول الرمز، مسافة الاستخدام، أسماء خيارات ox_target، مدى الصوت ومستواه، وكاميرا الكيبورد |

بعد أي تعديل: `restart abg_safehouse`

## تريد تنقل البيت لمكان آخر أو تطوّره بالذكاء الاصطناعي؟

افتح **[AI_GUIDE.md](AI_GUIDE.md)** وأعطه للذكاء الاصطناعي مع طلبك. فيه:
- طريقة نقل البيت لمكان آخر خطوة بخطوة؛
- طريقة تغيير الأثاث والخامات؛
- إضافة أجزاء متحركة جديدة؛
- ربط الفتح بوظيفة أو غرض معين؛
- الأخطاء المعروفة.

**مهم عن النقل:** البيت مبني في مكانه، والدرج ينزل تحت الأرض من فتحة مقصوصة في ملف تصادم الأرض الأصلي. لذلك النقل لا يكون بتغيير إحداثية فقط، بل بإعادة بناء الملفات بالأدوات الموجودة في `source/` (Blender مع Sollumz). الدليل يشرح ذلك كاملاً.

## تنبيهات

- **تعارض محتمل:** الماب يحمل نسخة معدّلة من ملف تصادم الأرض الأصلي `cs4_07_0.ybn` فيها فتحة الدرج. أي ماب آخر يعدّل الملف نفسه في تلك المنطقة سيتعارض معه.
- تعديل ملفات `stream` لا يظهر بإعادة تشغيل المورد؛ يلزم إغلاق اللعبة وفتحها.
- إعادة تشغيل المورد ترجع كل شيء مغلقاً.

---

## English

**abg_safehouse** is a FiveM map with a script: a furnished house in Sandy Shores with a hidden basement.
- The bedside lamp slides the bed away to reveal a staircase.
- Downstairs, a wall panel flips down to show a real 3D keyboard (38 keys and a dot display).
- The right code opens a hidden door into the secret room. The door closes by itself and never on a player.
- The code lives only on the server. A wrong code locks the panel for 3 s.
- Everything is synced, with sounds.

**Requirements:**
- `ox_target`
- tested on game build 3258

**Install:**
1. Put the folder in `resources` as `abg_safehouse`.
2. Add `ensure abg_safehouse` after ox_target.
3. Change the code in `server/config.lua` (default `1234`).

**Location:** Sandy Shores, front door at `1640.4, 3785.9, 34.5`.

**Config:**
- `server/config.lua`: the code, server only.
- `shared/config.lua`: timings, distances, labels, sound, keypad camera.

**Moving the house or changing it, alone or with an AI:** give the AI [AI_GUIDE.md](AI_GUIDE.md).
- Moving needs a rebuild with the Blender tools in `source/`, because the stairs go through a hole cut into the
  game's terrain collision.
- Changing the numbers is not enough.

**Conflict:** ships an edited copy of the game's terrain collision `cs4_07_0.ybn`.

Credits: [CREDITS.md](CREDITS.md) · Licence: [LICENSE](LICENSE)
