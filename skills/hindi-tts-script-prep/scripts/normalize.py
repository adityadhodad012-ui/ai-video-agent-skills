#!/usr/bin/env python3
"""Basic Hindi TTS text prep: symbols, punctuation spacing, small numbers."""
import re, sys

ONES = ["शून्य","एक","दो","तीन","चार","पाँच","छह","सात","आठ","नौ","दस",
        "ग्यारह","बारह","तेरह","चौदह","पंद्रह","सोलह","सत्रह","अठारह","उन्नीस","बीस"]
TENS = {30:"तीस",40:"चालीस",50:"पचास",60:"साठ",70:"सत्तर",80:"अस्सी",90:"नब्बे"}

def hindi_number(n):
    if n < len(ONES):
        return ONES[n]
    if n < 100:
        tens, rem = divmod(n, 10)
        base = TENS.get(tens * 10)
        if base is None:
            return str(n)
        return base if rem == 0 else f"{base} {ONES[rem]}"
    if n < 1000:
        h, rem = divmod(n, 100)
        return f"{ONES[h]} सौ" + (f" {hindi_number(rem)}" if rem else "")
    return str(n)  # leave large figures for a human to phrase

def normalize(text):
    text = text.replace("%", " प्रतिशत").replace("₹", "रुपये ").replace("&", " और ")
    text = re.sub(r"\b\d{1,3}\b", lambda m: hindi_number(int(m.group())), text)
    text = re.sub(r"\s+([,।?!])", r"\1", text)          # no space before punctuation
    text = re.sub(r"([,।?!])(\S)", r"\1 \2", text)      # one space after
    text = re.sub(r"[ \t]+", " ", text)
    return text.strip()

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: normalize.py <script.txt>")
    print(normalize(open(sys.argv[1], encoding="utf-8").read()))
