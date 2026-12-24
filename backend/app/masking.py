import re

# 원문은 그대로 저장하고 화면에 내보낼 때만 가린다. 음식 이름처럼 다른 뜻으로도 쓰는 말은 넣지 않는다.
_SLURS = re.compile("쩐라|전라디언|개쌍도|짱깨|쪽바리")


def mask(text: str) -> str:
    return _SLURS.sub(lambda m: "○" * len(m.group()), text)
