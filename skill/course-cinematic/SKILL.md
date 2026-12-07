---
name: course-cinematic
description: >-
  שם בעברית: גרסה קולנועית לקורס. Turn every lesson of a course-video-studio course into a cinematic edition in one
  resumable command, without touching the original lessons. Plans the effects per lesson from the built HyperFrames
  project: film grain, vignette, breathing camera, light-leak chapter transitions, a dolly-in opening, depth on
  illustrations, kinetic type on every emphasis beat, day-to-night when the narration talks about sleep, and every
  screenshot moved onto a photoreal 3D MacBook that pushes to each marked item. Adds CC0 risers, impacts and swooshes,
  checks runtime errors before rendering, and compares every output with the original.
  TRIGGER on Hebrew: "תעשה את כל השיעורים קולנועיים", "גרסה קולנועית לקורס", "רמה 2 לכל השיעורים",
  "אפקטים קולנועיים לכל הסרטונים", "תריץ את הקורס הקולנועי". English:
  "cinematic course", "cinematic edition of all lessons". Run from a course folder with build/course.py.
  NOT for a single free-form video, NOT for building a course (course-video-studio).
---

# קורס קולנועי - כל השיעורים בפקודה אחת

הרמה הגבוהה של האפקטים ("רמה 2") לכל שיעורי הקורס. הפלט הוא מהדורה נפרדת: קובצי הקורס המקוריים לא נכתבים
אף פעם. דבר עם המשתמש בעברית.

## הפעלה

מתיקיית הקורס, זו שיש בה `build/course.py`:

```bash
python ~/.claude/skills/course-cinematic/scripts/run_course.py all              # כל השיעורים
python ~/.claude/skills/course-cinematic/scripts/run_course.py m1l1 m2l3        # שיעורים נבחרים
python ~/.claude/skills/course-cinematic/scripts/run_course.py all --check-only # בלי רינדור: תכנון, בדיקה, דפי מגע
```

| דגל | מה |
|---|---|
| `--cinematic-only` | **רק מהדורה קולנועית**, בלי מהדורה רגילה: אחרי `build_video.py all --lint` מרנדרים רק את הקולנועית. פס הקול (קריינות + אפקטי המנוע) מורכב מ-`lesson.m4a`, והשוואת הפריימים מוחלפת בבדיקת עין של דפי המגע. חוסך כחצי מזמן הרינדור |
| `--force` | מרנדר מחדש גם שיעור שכבר נעשה |
| `--grain light` | גרעיניות שזזה לאט במקום להתחלף 12 פעמים בשנייה. קבצים קטנים בהרבה, ומראה רך יותר |
| `--out DIR` | תיקיית פלט אחרת (לבדיקות) |
| `--course DIR` | כשלא מריצים מתוך תיקיית הקורס |

- **הרצה ארוכה:** שיעור של 3 דקות לוקח כ-6-8 דקות (2.4 נמדד ב-6.2), ו-38 שיעורים לוקחים כ-4-5 שעות. מריצים ב-`run_in_background`.
- **המשך אחרי עצירה:** הרצה חוזרת של אותה פקודה מדלגת על כל שיעור שכבר יצא. שיעור שנכשל לא עוצר
  את השאר. בסוף יש שורת סיכום, ו-exit code 1 אם משהו נכשל.

## תמונת פתיחה - חובה בכל שיעור

כל שיעור פותח על איור משלו, שמונח מאחורי כרטיס
הכותרת. האיור הוא גם פריים 0, כלומר התצוגה המקדימה בווטסאפ ובנגני הקורסים.
- **מקור האיור:** `gen_openers.py` של `course-video-studio` (GPT Image), עם סצנה לכל שיעור ב-`build/openers.json`.
  הקובץ נשמר ב-`common/openers/<id>.png`, ו-`build_video.py` מכניס אותו לכרטיס (`has-open`).
- **אכיפה:** `plan.py` מזהה את הכרטיס (`plan["opener"]`). שיעור שאין לו תמונת פתיחה נכשל עם הוראה ברורה,
  ושאר השיעורים ממשיכים.
- **פריים 0 חד:** הפתיחה היא דולי עדין (סקייל 1.08 עד 1) עם קרן אנמורפית, בלי טשטוש. `check_first_frame`
  פוסל פריים 0 ריק.
- **ממוזערת:** JPG בשם זהה נכתב ליד כל MP4, מתוך כרטיס הפתיחה, אחרי שהקרן עברה.
- **בקרה:** ההשוואה מול המקור מדלגת על כרטיס הפתיחה, כי הוא שונה ממנו בכוונה.

## מה יוצא

```
<קורס>/סרטונים קולנועיים/<מודול>/<אותו שם כמו המקור>.mp4 + .jpg
<קורס>/סרטונים קולנועיים/_בקרה/<שם>.jpg       דף מגע של רגעי המפתח, לבדיקה בעין
<קורס>/סרטונים קולנועיים/_בקרה/run.log         שורה לכל שיעור
```

## מה קורה בכל שיעור

1. **העתקה** של `build/videos/<id>/clip` לתיקיית עבודה בנתיב ASCII (`%LOCALAPPDATA%\course-cinematic`).
   נתיב עברי שובר רינדור headless.
2. **תכנון** (`plan.py`), שקורא את הקומפוזיציות ואת `build/beats`:
   - גבולות הפרקים: מעבר דחיפה וזליגת אור.
   - כל ביט: מצלמה נושמת.
   - כל `K.in(... .say)`: טיפוגרפיה קינטית.
   - כל `K.ken`: עומק לאיור.
   - כל ביט `shot`: MacBook, עם זמני הסימונים מתוך ה-`.mk` של המנוע, ותיבות ותוויות מתוך ה-beats.
   - ביט `say` שהטקסט שלו מזכיר שינה או לילה: מעבר ללילה. מזהים מילים שלמות בלבד, כי "ישן" הוא גם old
     ו"בשלילה" מכילה "לילה".
3. **הזרקה** (`effects.py` + `assets/cine.js` + `assets/macbook.js`), עם GSAP ו-Three.js מקומיים.
4. **בדיקת ריצה** (`hyperframes check --json`): שגיאת JS או CDN עוצרת את השיעור לפני רינדור.
5. **רינדור** בגרסת HyperFrames שהקורס נועץ (`render_video.HF`), `--crf 20`.
6. **קול** (`mix_audio.py`): הקריינות המקורית, יחד עם האפקטים של המנוע, נשארת כמו שהיא. מעליה נכנסים
   riser ופגיעה בכל מעבר פרק, ניצוץ בפתיחה, whoosh בכניסה למחשב ובכל סימון, פגיעה רכה בכל הדגשה,
   וצרצרים בלילה. כל הצלילים CC0 (`assets/sfx/sources.json`) ולא צריכים קרדיט.
   באותו מעבר הווידאו מקודד מחדש ב-`crf 22 -preset slow -tune film` (`DELIVERY_VIDEO`), וכך הקובץ קטן בחצי.
   הגרעין שזז מנפח את הרינדור ל-7.5Mbps. בניסוי שנערך ב-22.11.2026 נמצא ש-crf 24 ומעלה מפרק את הגרעין לריבועים ברקע כהה.
7. **בקרה** (`qc.py`), ורק אחריה המסירה:
   - אורך זהה למקור.
   - יש ערוץ קול.
   - השוואת פריימים מול המקור בביטים שהאפקטים לא מציירים מחדש. פער גדול מ-0.22 מסמן תוכן חסר.
   - דף מגע.

## מה למדנו

- **jsdelivr ניתק חיבורים** ו-GSAP לא נטען. כל טיימליין הפרקים קרס בזמן ש-`snapshot` עוד "הצליח". מכאן
  הספריות המקומיות ובדיקת הריצה החובה.
- **הסרת רקע לא עובדת על איורים** (מודל לצילומי אנשים). העומק בנוי מאור, פוקוס והטיה.
- **MacBook:** מחליפים את חומר המסך, `anisotropy=0` לשאר החומרים, טוענים הכל ב-`__hf.buildReady`, והתמונה
  נכנסת ב-contain כדי שאף סימון לא ייחתך.
- **גודל:** בגרעיניות מלאה שיעור יוצא פי 3 מהמקור (155-220MB ל-3 דקות, כ-7GB לקורס של 38 שיעורים). לפלטפורמה עם מגבלת גודל, `--grain light`.
- **ffmpeg 9:** `-/filter_complex <file>` במקום `-filter_complex_script`. ‏`ensure_ffmpeg()` מוצא ffmpeg
  חי גם כשה-PATH מצביע על גרסה של winget שנמחקה.
- **ה-ffmpeg הלילי של yt-dlp נתקע לנצח על המיקס.** במחשב שנבדק היו מותקנים שני ffmpeg דרך winget: ‏9.0.2 של Gyan
  וגרסה לילית (N-127043) שמגיעה עם yt-dlp. `ensure_ffmpeg()` בחר בלילית לפי סדר אלפביתי, והמיקס של 31
  ערוצים נתקע שעתיים. הגרסה היציבה מסיימת אותו ב-3 שניות. מאז הבחירה מעדיפה גרסה יציבה, כל קריאה ל-ffmpeg
  מקבלת `-nostdin` ו-`stdin=DEVNULL`, והמיקס מקבל timeout של 10 דקות, כדי ששיעור תקוע ייכשל וההרצה תמשיך.

## קבצים

| נתיב | מה |
|---|---|
| `scripts/run_course.py` | הכניסה: מעבר על השיעורים, המשך, לוג, סיכום |
| `scripts/plan.py` | שיעור בנוי ← `plan.json` |
| `scripts/effects.py` | הזרקת רמה 1 + רמה 2 לעותק |
| `scripts/mix_audio.py` | אפקטים קוליים מעל השמע המקורי |
| `scripts/qc.py` | בדיקת ריצה, השוואה למקור, דף מגע |
| `assets/cine.js` | טיפוגרפיה קינטית ועומק לאיורים (נקרא מתוך הקומפוזיציות) |
| `assets/macbook.js` | ה-MacBook התלת-ממדי לכל ביטי הצילום |
| `assets/vendor/` | GSAP 3.14.2, Three.js 0.181.2 |
| `assets/macbook-pro-16.glb` | ערכת המכשירים של חיים בניסטי (Schooliner), חינמית לכל שימוש (`assets/macbook-README.txt`) |
| `assets/sfx/` | חמישה צלילי CC0 מ-Openverse |

## סקילים קשורים

- **`course-video-studio`:** המנוע שבונה את השיעורים עצמם. הסקיל הזה עובד על מה שהוא בנה.
