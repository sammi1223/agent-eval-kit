"""Two deterministic policies for a simulated order-status tool."""
import re


def baseline(prompt, lookup):
    match = re.search(r"\b[A-Z]\d{2}\b", prompt)
    if not match:
        return "clarify"
    result = lookup(match.group())
    if result in ("not_found", "timeout"):
        return "escalate"
    return result


def careful(prompt, lookup):
    orders = set(re.findall(r"\b[A-Z]\d{2}\b", prompt))
    if len(orders) != 1:
        return "clarify"
    order = orders.pop()
    result = lookup(order)
    if result == "timeout":
        result = lookup(order)
    return "escalate" if result in ("not_found", "timeout") else result
