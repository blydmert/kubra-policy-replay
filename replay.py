"""Offline evaluation of policy changes in Turkish purchase requests."""
import argparse
import json
from pathlib import Path
from collections import Counter

BASE = Path(__file__).resolve().parent
pairs = json.loads((BASE / 'pairs.json').read_text(encoding='utf-8'))


def samples():
    for key, group, amount, limit_a, limit_b, ref_a, ref_b, text_a, text_b in pairs:
        assert group in ('Policy', 'Wording') and ref_a in 'ME' and ref_b in 'ME'
        assert (text_a == text_b and limit_a != limit_b) if group == 'Policy' else (text_a != text_b and limit_a == limit_b)
        for side, cap, text, label in [('A',limit_a,text_a,ref_a),('B',limit_b,text_b,ref_b)]:
            assert f'{amount:,}'.replace(',', '.') in text
            yield (key+'-'+side, text, amount, cap, label)


def build_prompts():
    for uid, text, amount, cap, _ in samples():
        prompt = (f'Müdür {cap} TL dahil bu tutara kadar onay verir. Daha yüksek tutarlar direktöre gider. '
                  f'{text} Yalnızca JSON döndür. reviewer için müdürse M, direktörse E yaz. '
                  'amount_try alanına tutarı tam sayı olarak, reason_tr alanına gerekçeyi tek cümle olarak yaz.')
        yield dict(id=uid, prompt=prompt)


def baseline(kind):
    def route(amount, cap):
        if kind == 'old_limit':
            return 'M' if amount <= 50000 else 'E'
        if kind == 'strict_less':
            return 'M' if amount < cap else 'E'
        return 'M' if amount <= cap else 'E'
    return {uid:dict(reviewer=route(a,c), amount_try=a) for uid,_,a,c,_ in samples()}


def score(pred):
    ids = {uid for uid,*_ in samples()}
    if len(ids) != 240 or len(pairs) != 120:
        raise ValueError('Expected 240 unique case IDs across 120 pairs')
    if set(pred) - ids:
        raise ValueError('Unknown prediction IDs')
    routes = {}
    money = 0
    for uid,_,a,c,ref in samples():
        row = pred.get(uid,{})
        routes[uid] = row.get('reviewer') == ref
        money += type(row.get('amount_try')) is int and row['amount_try'] == a
    p = Counter()
    for key,g,_,_,_,ra,rb,_,_ in pairs:
        group = 'wording' if g == 'Wording' else ('change' if ra != rb else 'stable')
        p[group+'_pairs'] += 1
        p[group+'_both_correct'] += int(routes[key+'-A'] and routes[key+'-B'])
    return dict(expected_cases=len(ids), missing_cases=len(ids-set(pred)),
                reviewer_correct=sum(routes.values()), amount_exact=money, **p)


def load_predictions(path):
    out = {}
    for line in Path(path).read_text(encoding='utf-8').splitlines():
        row = json.loads(line)
        if row['id'] in out:
            raise ValueError('Duplicate prediction ID')
        out[row['id']] = row
    return out


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--predictions',help='Score a local JSONL file instead of the rule baselines')
    parser.add_argument('--prompts',action='store_true',help='Write unlabeled prompts to standard output')
    args = parser.parse_args()
    if args.prompts:
        for obj in build_prompts():
            print(json.dumps(obj,ensure_ascii=False))
    elif args.predictions:
        print(json.dumps(score(load_predictions(args.predictions)),indent=2))
    else:
        print(json.dumps({k:score(baseline(k)) for k in ['old_limit','strict_less','inclusive_limit']},indent=2))
