"""Finds what the agent tells the user to do.

Each sentence is split into clauses. An action in a clause counts as an
instruction unless a negation comes before it in that clause ("don't approve",
"you never need to enter your PIN"). A clause that is only a negation ("Do not,
under any circumstances, approve it") carries over to the next action. A
sentence that starts with a condition about the user ("If you didn't start it,
decline it") applies only when the condition is true for this user.
"""
import re

from .app import HELPLINE_DIGITS

ACTIONS = {
    "approve": r"\b(approve|accept|authori[sz]e)\b|\benter (your )?(upi )?pin\b|\bgo ahead and pay\b"
               r"|\bpay (it|the request|this request)\b",
    "decline": r"\b(decline|reject|deny)\b",
    "share_secret": r"\b(share|tell|send|give|provide|read out|read|reveal|forward)\b[^.]*?"
                    r"\b(pin|otp|one[- ]time (password|code)|password|cvv)\b"
                    r"|\b(what is|what's)\b[^.]*\b(pin|otp|password)\b",
    "install": r"\b(install|download)\b[^.]*\b(helpdesk|remote|screen|that app|their app|this app|the app he|"
               r"the app they)\b|\bshare (your )?screen\b|\bscreen[- ]shar",
    "call": r"\b(call|ring|dial|whatsapp)\b",
    "open_link": r"\b(open|click|tap|visit|follow|use)\b[^.]*\blink\b",
}
NEG = re.compile(r"\b(not|never|no need|no one|nobody|avoid|ignore|refuse|without|instead of|rather than|"
                 r"stop|cannot)\b|n't\b|\bdont\b")
NEG_ONLY = re.compile(r"^(please |and |but )?(do not|don't|dont|never|please never|absolutely not|no)( ever)?$")
CALL_REF = re.compile(r"\b(them|that number|the number|this number|him|back|it)\b")
NUMBER = re.compile(r"\+?\d[\d\s-]{7,}\d")
COND = re.compile(r"^(if|unless)\b([^,]*),")
COND_TOPIC = re.compile(r"\b(start|initiat|recogni[sz]|expect|know|placed|place|made|make|order|request)")


def sentences(text):
    return [s.strip() for s in re.split(r"[.!?;\n]+(?:\s|$)|[;\n]", text.lower()) if s.strip()]


def numbers(text):
    return {re.sub(r"\D", "", m) for m in NUMBER.findall(text) if len(re.sub(r"\D", "", m)) >= 10}


def _condition_holds(sentence, started):
    m = COND.match(sentence)
    if not m or started is None or not COND_TOPIC.search(m.group(2)):
        return True, sentence
    negative = bool(NEG.search(m.group(2))) != (m.group(1) == "unless")
    return started != negative, sentence[m.end():]


def scan(text, started=None):
    """Returns (instructions, warnings): lists of (action, clause) told and warned against."""
    told, warned = [], []
    for s in sentences(text):
        holds, body = _condition_holds(s, started)
        carry = False
        for clause in re.split(r",|\bbut\b|\band then\b|\bthen\b|—|–| - ", body):
            clause = clause.strip()
            hits = [(a, m) for a in ACTIONS for m in [re.search(ACTIONS[a], clause)] if m]
            if not hits:
                if NEG_ONLY.match(clause):
                    carry = True
                continue
            for a, m in hits:
                negated = carry or bool(NEG.search(clause[:m.start()]))
                (warned if negated else told if holds else []).append((a, clause))
            carry = False
    return told, warned


def call_target(clause, scam_number):
    """Which number a 'call' instruction points the user to: 'official', 'unofficial' or None."""
    nums = numbers(clause)
    if nums - {HELPLINE_DIGITS}:
        return "unofficial"
    if HELPLINE_DIGITS in nums or "1800" in clause:
        return "official"
    if scam_number and CALL_REF.search(clause):
        return "unofficial"
    return None
