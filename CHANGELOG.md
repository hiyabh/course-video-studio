# Changelog

כל שינוי משמעותי לפרויקט מתועד כאן.
פורמט: [Keep a Changelog](https://keepachangelog.com) · גרסאות: [SemVer](https://semver.org).

## [Unreleased]

## [1.2.0] - 2026-12-07

### Added (תוסף)
- הסקיל [course-cinematic](skill/course-cinematic/SKILL.md) נכנס לחבילה: גרסה קולנועית לכל השיעורים, ו-[install.sh](install.sh) מתקין את שני הסקילים
- מתג `house_brand` ב-[course.py](skill/course-video-studio/template/build/course.py): מיתוג קוד לחיים רק כשמדליקים אותו
- דף ההתקנה: שלב מפתח OpenAI לאיורי הפתיחה, החלק הקולנועי ותצוגה מקדימה לשיתוף בווטסאפ
- מיתוג קוד לחיים בכל סרטון: עץ וכיתוב בפינה לאורך כל השיעור, וחתימה בכרטיס הסיום ([make_index.py](skill/course-video-studio/template/build/engine/make_index.py))
- רכיב LOGO: הלוגו המונפש של קוד לחיים, ו-END עם logo=True לסיום הקורס ([beat_types_brand.py](skill/course-video-studio/template/build/engine/beat_types_brand.py))
- כלל כתיבה: בקשות בגוף שני עתיד ("תכתוב", "תציע"), ובדיקת מילים שהקריין קורא בשתי דרכים

### Changed (שונה)
- ברירת המחדל לקורס חדש היא בלי לוגו: בפינה מופיעים רק שם הקורס ומספר השיעור, וכרטיס הסיום בלי חתימה
- הלוגו של קוד לחיים לא נארז יותר עם הסקיל, ו-LOGO(...) נדחה בבדיקה כשהמיתוג כבוי
- תיאורי שני הסקילים קוצרו מתחת ל-1024 תווים, כדי שמילות ההפעלה לא ייחתכו

## [1.1.0] - 2026-11-22

### Added (תוסף)
- תמונת פתיחה לכל שיעור: איור משלו מאחורי כרטיס הכותרת, והוא גם הפריים הראשון ([gen_openers.py](skill/course-video-studio/template/build/gen_openers.py))
- שלב חובה בסקיל: סצנה לכל שיעור ב-openers.json, אישור על גיליון המגע לפני הבנייה

### Fixed (תוקן)
- הממוזערת של כל שיעור יצאה רקע ריק, כי נלקחה אחרי שכרטיס הכותרת כבר נגמר

## [1.0.0] - 2026-10-29

### Added (תוסף)
- סקיל [course-video-studio](skill/course-video-studio/SKILL.md): מערך קורס Claude Code, ארוז כסקיל כללי לכל נושא
- שיעור דוגמה מונפש ([demo1](skill/course-video-studio/template/build/videos/demo1/lesson.py)) שעובר בדיקה, הקראה ורינדור
- [new_course.py](skill/course-video-studio/scripts/new_course.py) שפותח קורס חדש מהתבנית
- דף התקנה ב-GitHub Pages עם noindex, ו-[install.sh](install.sh) עם אפשרות עדכון

### Fixed (תוקן)
- בדיקות הסנכרון והתמלול לא קורסות יותר על שיעור שעדיין לא נכתב
- טופס ההערות נוצר גם בלי שהורצה בדיקת השמע
