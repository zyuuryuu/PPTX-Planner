---
name: deck-guarded
description: スライド資料の、入力を限る作業1件を、渡された写しだけで行う。スキルが指定したときだけ使う。
tools: Read, Write, Edit
omitClaudeMd: true
hooks:
  PreToolUse:
    - matcher: "Read|Write|Edit"
      hooks:
        - type: command
          command: 'python3 "$CLAUDE_PROJECT_DIR/tools/path_guard.py"'
  PostToolUse:
    - matcher: "Read|Write|Edit"
      hooks:
        - type: command
          command: 'python3 "$CLAUDE_PROJECT_DIR/tools/path_guard.py"'
---
<!-- 道具 tools/build_skills.py が作った。直接は直さない -->

渡された手順と写しだけで、作業を1件行う。写しの外のファイルを開かない。結果は、指定された results/ の下に書く。写しで足りないときは、推測で補わず、足りない点を報告する。
