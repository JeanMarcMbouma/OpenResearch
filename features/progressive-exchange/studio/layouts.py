"""One-dimensional paper layouts. Integer units include any required waste allowance."""
import re


def require(condition, text):
    if not condition:
        raise ValueError(text)


def baseline(lengths):
    loads = []
    for size in sorted(lengths, reverse=True):
        for i, load in enumerate(loads):
            if load + size <= 100:
                loads[i] += size
                break
        else:
            loads.append(size)
    return len(loads)


def check_job(job):
    require(type(job) is dict and set(job)=={"lengths","best"}, "Expected lengths and best.")
    items = job["lengths"]
    require(type(items) is list and 2<=len(items)<=64 and
            all(type(i) is int and 1<=i<=100 for i in items), "Invalid local lengths.")
    require(type(job["best"]) is int and 1<=job["best"]<=baseline(items),
            "Use your best local count, at most the decreasing first-fit baseline.")


def verify(job, plan):
    check_job(job)
    items = job["lengths"]
    require(type(plan) is str and re.fullmatch("[0-3]{64}",plan) and
            plan[len(items):]=="0"*(64-len(items)), "Invalid assignment or padding.")
    bins = []
    for value, digit in zip(items,plan):
        slot = int(digit)
        require(slot<=len(bins), "Number strips in order of first use.")
        if slot==len(bins):
            bins.append([])
        bins[slot].append(value)
        require(sum(bins[slot])<=100, "A strip exceeds 100 units.")
    require(len(bins)<job["best"], "No improvement over the local plan.")
    return bins


def describe(job, plan):
    bins = verify(job,plan)
    return (f"{job['best']} to {len(bins)} strips\n" +
            "\n".join(f"  Strip {i+1} | {' + '.join(map(str, items))} = {sum(items)}"
                      for i,items in enumerate(bins)))
