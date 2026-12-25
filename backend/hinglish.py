"""Conservative Roman Hindi phrases. Only a whole approval can confirm."""
import re

COMMANDS = {
    "haan": "confirm", "haan confirm karo": "confirm", "haan order karo": "confirm",
    "nahi": "no", "nahin": "no", "mat karo": "no", "cart dikhao": "view cart",
    "bill dikhao": "checkout", "order dikhao": "checkout", "order track karo": "track",
    "pehla": "first", "dusra": "second", "doosra": "second", "teesra": "third",
}
NUMBERS = {"ek":"one","do":"two","teen":"three","chaar":"four","paanch":"five"}


def normalize(text):
    command = re.sub(r"\s+wala$","",text) if text.endswith(" wala") and text.split()[0] in (
        "pehla","dusra","doosra","teesra") else text
    if command in COMMANDS:
        return COMMANDS[command], True
    count = re.fullmatch(r"(?:isko |ise )?(ek|do|teen|chaar|paanch|\d+) kar do",text)
    if count:
        return "make it "+NUMBERS.get(count[1],count[1]), True
    if not re.search(r"\b(mujhe|chahiye|dikhao|mangao|karo|teekha|kam teekha|bina|andar|tak|"
                     r"moongfali|doodh|anda|nahi|nahin|haan|rupaye|laga do|kar do)\b",text):
        return text, False
    if re.search(r"\b(haan|mat|nahi|nahin)\b",text):
        return "no", True
    value = re.sub(r"₹?\s*(\d+)\s*(?:rupaye|rs)?\s*(?:ke andar|tak)\b",r" up to \1 ",text)
    value = re.sub(r"\b(moongfali|doodh|anda|peanuts?|milk|egg) (?:se allergy(?: hai)?|ke bina)\b",
                   r"without \1",value)
    for word,replacement in [("moongfali","peanuts"),("doodh","milk"),("anda","egg"),
                             ("bina","without"),("kam teekha","mild"),("teekha","spicy"),
                             ("mujhe|chahiye|dikhao|please","")]:
        value=re.sub(r"\b(?:"+word+r")\b",replacement,value)
    add = re.search(r"\b(mangao|(?:order|add) (?:karo|kar do)|laga do)\b",value)
    if add:
        value=value.replace(add[0],"")
    value=" ".join(value.split())
    value=re.sub(r"^(ek|do|teen|chaar|paanch)\b",lambda m:NUMBERS[m[1]],value)
    return ("order " if add else "")+value, True
