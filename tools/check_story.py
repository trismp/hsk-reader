"""Check a story's narration against the story itself.

    python tools/check_story.py paper-ring red-birthmark

1. ERROR: a line says "three characters" but the quoted words next to it have two.
2. CHECK: lists every line that states an age, a number of years/months, or refers
   back to something said or done earlier. A program can't judge these, so each one
   must be compared by hand with the scene it points to before publishing.
3. KNOWS: lists every line where someone knows, remembers or was told something.
   For each, ask: how could this person know it, and does the story show that?
"""
import re
import sys
from pathlib import Path

STORIES = Path(__file__).resolve().parent.parent / "content" / "stories"
NUM = {c: i for i, c in enumerate("零一二三四五六七八九十")} | {"两": 2}
COUNT = re.compile(r"([二两三四五六七八九十])个字[^“”\n。]{0,6}[“‘]([^”’]+)[”’]")
KNOWS = re.compile(r"只跟|只有.{1,6}知道|从来没|第一次|记得|听说|听.{1,6}说|说过|告诉|知道|认出|看出来|怎么会|发现")
CLAIM = re.compile(
    r"[一二两三四五六七八九十]+(?:多)?(?:岁|年|个月|个星期)|半岁|半年"
    r"|开头|上次|当年|以前(?:说|在)|你(?:不是)?说(?:过|我)|跟.{0,6}(?:一样|时候)")


def check(story_id: str) -> int:
    text = (STORIES / f"{story_id}.md").read_text(encoding="utf-8")
    errors = 0
    print(f"== {story_id}")
    for number, line in enumerate(text.splitlines(), 1):
        for m in COUNT.finditer(line):
            actual = len(re.findall(r"[\u4e00-\u9fff]", m[2]))
            if actual != NUM[m[1]]:
                errors += 1
                print(f"ERROR line {number}: says {m[1]}个字 but “{m[2]}” has {actual}")
        if CLAIM.search(line) and not re.match(r"\w+: ", line):
            print(f"CHECK line {number}: {line[:90]}")
        if KNOWS.search(line) and not re.match(r"\w+: ", line):
            print(f"KNOWS line {number}: {line[:140]}")
    return errors


if __name__ == "__main__":
    sys.exit(1 if sum(check(s) for s in sys.argv[1:]) else 0)
