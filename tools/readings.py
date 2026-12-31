"""Choose how a word is read (and so what it means) from the sentence around it.

Many characters have several readings: 看 is kàn "to look" or kān "to look after".
A single stored default is wrong somewhere, so at build time:
  1. jieba splits the sentence; words no dictionary has (划着) are split again
     into words that are in the HSK list (划 + 着).
  2. pypinyin reads the whole sentence, and jieba's part of speech settles the
     little grammar words (着 zhe, 地 de). 得, 长 and 干 have their own rules below;
     tools/check_readings.py tests them.
  3. We keep the dictionary entry whose reading matches. If none does, the
     stored default stays.
"""
from __future__ import annotations

import re
import unicodedata

import jieba
import jieba.posseg
from pypinyin import Style, pinyin

HAS_CHINESE = re.compile(r"[一-鿿]")
TONES = {"̄", "́", "̌", "̀"}  # macron, acute, caron, grave
PARTICLES = {("着", "uz"): "zhe", ("了", "ul"): "le", ("过", "ug"): "guo",
             ("地", "uv"): "de", ("的", "uj"): "de"}
# Read this way whenever they stand alone as a word
ALONE = {"都": "dōu", "没": "méi", "觉": "jiào", "缝": "féng", "划": "huá", "还": "hái", "数": "shǔ", "场": "chǎng",
         "倒": "dǎo", "切": "qiē",
         "背": "bēi", "种": "zhǒng"}
# ...unless this comes right after it: 长出来, 倒茶
BEFORE = {"倒": ("茶水酒", "dào"),
          "背": ("对后上", "bèi"), "种": ("好地了下", "zhòng"), "还": ("伞书钱。，", "huán")}
NOT_VERBS = {"没", "刚", "只", "都", "又", "也", "再", "已"}  # 没过两天: here 过 is the verb, guò

# 得 after one of these is děi "must": 我得想想, 都得坐. After anything else it stays de (说得对).
MUST_AFTER = set("""我 你 您 他 她 它 咱 我们 你们 您们 他们 她们 它们 咱们 自己 大家 谁 这个 那个 这次 那次 这 那
    就 都 也 还 又 可 总 先 才 只 必 至少 起码 可能 恐怕 大概 肯定 一定 就是 还是 可是 但是 所以 因为 如果 要是
    今天 明天 后天 今晚 早上 上午 中午 下午 晚上 现在 以后 每天 天天 了
    人 官人 男家 女家 弟 臣弟 哥 姐 妹 爸 妈 爸爸 妈妈 哥哥 姐姐 弟弟 妹妹 老师 孩子 孩子们""".split())
# dé "to get", when no verb comes before it: 得了重病, 得过这个病, 外面的人得的是什么病
GET = re.compile(r"了(?![解结])|过(?![去来年节日几一两])|的是|其|(一场|这个|这种|那种|什么)?[大重怪]?病|[大金头]?奖|冠军|第一(名|[，。！？]|$)")

# 长 is zhǎng "to grow, to look": 长什么样, 长这么大, 长到二十七, 上面长着青苔, 越长越好看
GROW = re.compile(r"[出大成满高着]|不(?!长)|得(?!看不)|什么|啥|[这那]么[大高]|到|好了|了出来|青苔|啊长"
                  r"|了(不到)?[一二两三四五六七八九十几]+(年|个月|天)|越[好漂帅大高像]")
GROW_AFTER = re.compile(r"长啊$|每[天年]$")

# 干 is gān "dry" for things that dry, unless what follows shows it means "to do": 干活, 干了三年
DRY_THING = re.compile(r"[井水线墨漆土泥柴泪汗血]|衣服|头发|嘴|嗓子|毛巾|(?<!在)[外里]面")
DO = re.compile(r"[活啥这那什过完掉坏到一最]|了?(快|一个|[一二两三四五六七八九十几])[^，。]{0,3}(年|月|天|辈子)|得[很不]?好|不了|了[^，。了]*[事活]")
DRIED = re.compile(r"[擦拧晒吹烧烘晾喝]$")          # 擦干, 喝干了
DOER = re.compile(r"[我你您他她们谁俩人]$|自己$|不想$|[想白敢]$")


def must_get_or_de(before: str, after: str) -> str:
    """得: děi "must", dé "to get", or the particle de."""
    if before == "没":
        return "dé"              # 朋友都没得做了
    starts = not before or not HAS_CHINESE.search(before)
    if starts or before in MUST_AFTER or before == "马":
        if GET.match(after):
            return "dé"
        if before != "马" and (HAS_CHINESE.match(after) or (not starts and after[:1] == "…")):
            return "děi"
    return "de"


def long_or_grow(left: str, after: str) -> str:
    return "zhǎng" if GROW.match(after) or GROW_AFTER.search(left) else "cháng"


def dry_or_do(left: str, after: str) -> str:
    clause = re.split(r"[，。！？：；“”]", left)[-1]
    if re.search(r"没有?全?$", clause) and re.match(r"[，。！？]|的(?!事|活)", after):
        return "gān"             # 头发还没有干
    if DRIED.search(clause) or after.startswith(("干净", "净", "柴", "布", "的布")):
        return "gān"
    if DO.match(after) or DOER.search(clause):
        return "gàn"
    if DRY_THING.search(clause) or re.search(r"又$", clause) or re.match(r"了的|了[，。也]|、[^，。]*湿", after):
        return "gān"
    return "gàn"


def same(a: str, b: str, loose: bool = False) -> bool:
    """Same reading? loose: a missing (neutral) tone matches any tone, dōng xi = dōng xī."""
    xs, ys = (unicodedata.normalize("NFD", s.lower()).split() for s in (a, b))
    if len(xs) != len(ys):
        return False
    for x, y in zip(xs, ys):
        if x == y:
            continue
        bx, by = ("".join(c for c in s if c not in TONES) for s in (x, y))
        if not (loose and bx == by and (x == bx or y == by)):
            return False
    return True


def read_words(tokens: list[str]) -> list[str]:
    """Like read_chars, but phrases never cross word borders (都|会 is not 都会 "city")."""
    return [r for w in tokens for r in read_chars(w)]


def read_chars(text: str) -> list[str]:
    """One reading per character of text (the character itself if it isn't Chinese)."""
    out = [p[0] for p in pinyin(text, style=Style.TONE, errors=lambda s: [[c] for c in s])]
    return out if len(out) == len(text) else [""] * len(text)


def pick(options: list, default: str, heard: str, is_name: bool = False):
    """The [pinyin, meanings] option that matches what we heard in the sentence, or None."""
    if not heard.strip():
        return None
    if " " in default and same(default, heard, loose=True):
        heard = default  # keep the everyday neutral tone: gù shi, not gù shì
    if is_name:
        return next((o for o in options if o[0][:1].isupper()), None)
    everyday = [o for o in options if not o[0][:1].isupper()]
    for loose in (False, True):
        for o in everyday:
            if same(o[0], heard, loose):
                return o
    return None


def words(text: str, is_known, split) -> list[tuple[str, str]]:
    """[(word, reading heard in this sentence)] for a piece of text."""
    pieces = jieba.lcut(text)
    heard = read_words(pieces)
    flags, pos = {}, 0
    for p in jieba.posseg.lcut(text):
        flags[pos, p.word] = p.flag
        pos += len(p.word)
    out, pos = [], 0
    for word in pieces:
        parts = [word] if is_known(word) else (split(word) or [word])
        for k, part in enumerate(parts):
            said = " ".join(heard[pos:pos + len(part)])
            flag = flags.get((pos, part))
            before = out[-1][0] if out else ""
            after_verb = before not in NOT_VERBS and (
                k or flags.get((pos - len(before), before), "").startswith("v"))
            if part == "过" and not after_verb:
                said = "guò"     # 过了一会儿, 没过两天
            elif part == "地" and len(before) > 1 and before[-1] == before[-2]:
                said = "de"      # 慢慢地, 整整齐齐地
            elif part == "着" and before in ("不", "得"):
                said = "zháo"    # 睡不着, 睡得着
            elif part == "得":
                said = must_get_or_de(before, text[pos + 1:])
            elif part == "长":
                said = long_or_grow(text[:pos], text[pos + 1:])
            elif part == "干" and text[pos + 1:pos + 2] != "干" and text[pos - 1:pos] != "干":  # 干干净净: as heard
                said = dry_or_do(text[:pos], text[pos + 1:])
            elif part in ALONE:
                follows, other = BEFORE.get(part, ("", ""))
                nxt = text[pos + 1:pos + 2]
                said = other if nxt and nxt in follows else ALONE[part]
            elif (part, flag) in PARTICLES:
                said = PARTICLES[part, flag]
            elif part == "过" and k == 1 and len(parts) == 2:
                said = "guo"     # 用过, 来过: "have done before"
            out.append((part, said))
            pos += len(part)
    return out
