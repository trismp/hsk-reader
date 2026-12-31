"""Check that 得, 长 and 干 get the right pinyin in short example sentences.

Run after changing tools/readings.py:  python tools/check_readings.py
Each line is a sentence and the readings its marked words should get, in order.
"""
from __future__ import annotations

import sys

import build_site

CASES = {
    "得": [
        # děi: must
        ("我得想想。", "děi"), ("你得在大家面前承认。", "děi"), ("他们都得坐在那里。", "děi"),
        ("还得绕一大圈。", "děi"), ("那也得先回家。", "děi"), ("他就得说谢谢。", "děi"),
        ("那你可得回来喝喜酒。", "děi"), ("不行，得让他找别人去。", "děi"), ("“得等一会儿。”", "děi"),
        ("我得去看病。", "děi"), ("我得去领奖。", "děi"), ("我得过去看看。", "děi"), ("我得了解一下。", "děi"),
        ("我明天早上得去医院。", "děi"), ("回家还得……唉。", "děi"),
        # de: after a verb or adjective
        ("你说得对。", "de"), ("他跑得快。", "de"), ("她疼得睡不着。", "de"), ("声音小得听不见。", "de"),
        ("屋里安静得只剩下水声。", "de"), ("比别人麻烦得多。", "de"), ("雨下得很大。", "de"),
        ("她的心跳得很快。", "de"), ("她每天起得很早。", "de"), ("他病得很重。", "de"),
        ("我得承认，他说得对。", "děi de"),
        # dé: to get
        ("我得了一种怪病。", "dé"), ("镇上也得过这个病。", "dé"), ("外面的人得的是什么病？", "dé"),
        ("以后连朋友都没得做了。", "dé"),
    ],
    "长": [
        ("他长什么样？", "zhǎng"), ("你怎么长这么高了？", "zhǎng"), ("她长到二十七岁。", "zhǎng"),
        ("墙头上长着青苔。", "zhǎng"), ("你怎么越长越好看了？", "zhǎng"), ("你看，又长好了。", "zhǎng"),
        ("过了很长时间。", "cháng"), ("她的头发很长。", "cháng"), ("时间长了，肯定不行。", "cháng"),
        ("这封信越写越长。", "cháng"), ("他有一双长长的手。", "cháng cháng"), ("信不长。", "cháng"),
        ("它的脖子长得看不到头。", "cháng"),
    ],
    "干": [
        ("墨都干了。", "gān"), ("你的衣服干了。", "gān"), ("头发还没有干。", "gān"), ("他把黄河喝干了。", "gān"),
        ("他的嘴唇又干又咸。", "gān"), ("他换了一块干布。", "gān"), ("嗓子干得冒烟。", "gān"),
        ("你在干啥？", "gàn"), ("他在公司干了二十年。", "gàn"), ("我不想干了。", "gàn"),
        ("这是他自己干的。", "gàn"), ("他在里面干了三年。", "gàn"), ("她在那儿干得很好。", "gàn"),
        ("为什么不干一件大事？", "gàn"), ("你干这个多久了？", "gàn"),
    ],
}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    wrong = total = 0
    for char, cases in CASES.items():
        for sentence, expected in cases:
            toks = build_site.tokens(sentence, {}, {})
            # a longer word (长大) keeps the syllable at the same place
            got = " ".join(t[1].split()[t[0].index(char)] for t in toks if isinstance(t, list) and char in t[0])
            total += 1
            if got != expected:
                wrong += 1
                print(f"WRONG  {sentence}  expected {expected}, got {got}")
    print(f"{total - wrong} of {total} sentences read correctly")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
