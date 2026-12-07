# course-video-studio

שני סקילים ל-Claude Code: `course-video-studio` בונה קורס וידאו מונפש בעברית מסילבוס ועד סרטונים, מסמכים ודף
צפייה, ו-`course-cinematic` מפיק גרסה קולנועית של כל השיעורים.
דף ההתקנה: https://hiyabh.github.io/course-video-studio/

## מבנה
- `skill/course-video-studio/` - סקיל הבנייה (SKILL.md, references, scripts, template).
- `skill/course-cinematic/` - הסקיל הקולנועי. זה המקור שלו; העותק ב-`~/.claude/skills` מותקן מהחבילה.
- `pack.py` - אורז את שני הסקילים ל-`course-video-studio.tar.gz`, שהדף ו-`install.sh` מורידים.
- `og-course-studio-v1.jpg` - תמונת השיתוף של הדף. בהחלפה נותנים לה שם חדש (מטמון של הרשתות).
- `index.html`, `install.sh`, `robots.txt` - דף ההתקנה ב-GitHub Pages.

אחרי כל שינוי בסקיל: מעלים את `VERSION` בשני הסקילים, מריצים `python pack.py`, ומבצעים commit ו-push.
אחר כך מתקינים מחדש גם במחשב הזה: `curl -fsSL https://hiyabh.github.io/course-video-studio/install.sh | bash -s -- --update`.

בדיקה לפני פרסום, בלי לגעת בהתקנה האמיתית: `SKILL_BASE=file:///C:/<הריפו> SKILLS_DIR=<תיקייה זמנית> bash install.sh`.

המיתוג של קוד לחיים כבוי כברירת מחדל (`COURSE["house_brand"]`). הלוגו עצמו שמור בסקיל הפרטי `course-launch`.
