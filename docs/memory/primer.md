# course-video-studio - Session Primer
Last Updated: 2026-12-07 - v1.2.0: שני סקילים בחבילה אחת (בנייה + קולנועי), מיתוג קוד לחיים כבוי כברירת מחדל.
יומן מלא: `~/.claude/skills/session-journal/logs/2026-12-07-course-video-studio.md`

**מיקוד נוכחי:** שיתוף עם האח בלבד. הדף https://hiyabh.github.io/course-video-studio/ עם noindex. הריפו ציבורי
ו**בלי topic `claude-skill`** (אסור להוסיף, אחרת הסנכרון היומי של claude-skills יכניס אותו לדף הראשי).

- **מקור אחד:** `skill/course-video-studio` ו-`skill/course-cinematic` הם המקור. גם אצל חייא הסקילים מותקנים
  מהחבילה (`install.sh --update`), ולא נערכים ב-`~/.claude/skills`. `course-launch` נשאר פרטי ב-`~/.claude/skills`.
- **מיתוג:** `COURSE["house_brand"]` (ברירת מחדל False). הלוגו `tree-dark.png` יושב ב-`course-launch/assets/brand/`,
  ו-`course-launch/references/production.md` §1 מורה להדליק את המתג ולהעתיק את הלוגו בכל קורס של קוד לחיים.
- **עדכון גרסה:** `VERSION` בשני הסקילים, `python pack.py` (מנרמל ל-LF), commit ו-push, ואז התקנה מחדש במחשב.
- **בדיקה בלי לגעת בהתקנה:** `SKILL_BASE=file:///C:/Users/hiya/projects/course-video-studio SKILLS_DIR=<scratch> bash install.sh`.
  המסווג חוסם החלפת HOME ושרת http מקומי. בלי מפתח Gemini: תזמון מדומה ושמע שקט (סקריפט ב-scratchpad של 07.12).
- **פער פתוח:** המנוע בקורסים עצמם (קלוד בכרום, בינה מלאכותית, גרוק) התפתח מעבר לתבנית: `beat_types_web.py`,
  `web_*.py` ועוד ~20 קבצים שונים. כדאי למזג לתבנית בסשן נפרד, עם בדיקה על שיעור אמיתי.
- **החלטה פתוחה:** אם ירצו פרטיות אמיתית, להפוך את הריפו לפרטי ולהזמין את האח כ-collaborator (Pages ייפסק בתוכנית חינמית).
