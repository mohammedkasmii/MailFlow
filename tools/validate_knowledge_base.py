#!/usr/bin/env python3
"""Offline integrity checks. Does NOT validate business rules or evaluate models."""
import argparse
import collections
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KB = ROOT / 'knowledge-base'
NAMES = ['taxonomy', 'classification_rules', 'priority_rules', 'business_glossary', 'sender_patterns', 'extraction_patterns', 'attachment_types', 'edge_cases', 'open_questions']
PRIORITIES = {'P1', 'P2', 'P3', 'P4'}
STATUS = 'PENDING_HUMAN_VALIDATION'
errors = []
checks = collections.Counter()


def check(condition, message, group='structure'):
    checks[group] += 1
    if not condition:
        errors.append(message)


def reject_duplicate_keys(pairs):
    out = {}
    for k, v in pairs:
        if k in out:
            raise ValueError('Duplicate JSON key: ' + k)
        out[k] = v
    return out


def read(path):
    with path.open(encoding='utf-8') as f:
        return json.load(f, object_pairs_hook=reject_duplicate_keys)


def unique_ids(rows, field, name):
    ids = [x[field] for x in rows]
    check(len(ids) == len(set(ids)), f'{name}: duplicate IDs', 'identifiers')
    return set(ids)


def walk(o):
    if isinstance(o, dict):
        yield o
        for v in o.values():
            yield from walk(v)
    elif isinstance(o, list):
        for v in o:
            yield from walk(v)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--core-only', action='store_true', help='Skip private original source copies and evaluation data (excluded from Git).')
    args = parser.parse_args()
    d = {n: read(KB / (n + '.json')) for n in NAMES}
    if not args.core_only:
        d['email_test_dataset'] = read(ROOT / 'evaluation/email_test_dataset.json')
    manifest = None if args.core_only else read(ROOT / 'research/source_manifest.json')
    sources = {x['source_id'] for x in manifest['sources']} if manifest else {'A1','A2','A3','J1','J2','J3','J4','J5','S1','S2','DESIGN','MPR-20261128','REV-A-20261130','REV-B-20261128','INT-20261130','GWS-20261130','STUDIO-20261130'}
    tax = d['taxonomy']; cats = unique_ids(tax['categories'], 'id', 'categories')
    subs = unique_ids([s for c in tax['categories'] for s in c['subcategories']], 'id', 'subcategories')
    dimensions = tax['dimensions']
    intents = set(dimensions['intent_ids']); flags = set(dimensions['flags']); docs = set(dimensions['document_types'])
    families = unique_ids(d['sender_patterns']['sender_families'], 'family_id', 'sender families')
    rules = d['classification_rules']['rules']
    unique_ids(rules, 'rule_id', 'rules')
    unique_ids(d['business_glossary']['terms'], 'term_id', 'glossary')
    unique_ids(d['extraction_patterns']['patterns'], 'pattern_id', 'extraction')
    unique_ids(d['attachment_types']['types'], 'type_id', 'attachment types')
    unique_ids(d['edge_cases']['cases'], 'case_id', 'edge cases')
    unique_ids(d['open_questions']['questions'], 'question_id', 'questions')
    check(unique_ids(d['priority_rules']['levels'], 'level_id', 'priority') == PRIORITIES, 'Priority levels inconsistent')
    check(set(dimensions['priority_ids']) == PRIORITIES, 'Taxonomy priority levels inconsistent')
    labels = [c['gmail_label_candidate'] for c in tax['categories'] if c['gmail_label_candidate']]
    labels += [p['gmail_label'] for p in d['priority_rules']['levels']]
    check(len(labels)==len(set(labels)), 'Duplicate managed labels')
    check(all(x.startswith('MailFlow/') for x in labels), 'Label outside MailFlow namespace')
    check(all(x is None for x in d['priority_rules']['policy']['thresholds'].values()), 'Unconfirmed threshold enabled')
    for name, data in d.items():
        check(data['metadata']['production_enabled'] is False, name + ': production enabled')
        check(data['metadata']['validation_status'] == STATUS, name + ': not marked draft')
        for o in walk(data):
            if 'production_enabled' in o:
                check(o['production_enabled'] is False, name + ': enabled row')
            for key in ['category_ids','proposed_categories','associated_categories','compatible_categories','frequently_confused_with','typical_request_types','provisional_category_ids']:
                if key in o and isinstance(o[key], list):
                    check(set(o[key]) <= cats, f'{name}: unknown category in {key}: {set(o[key])-cats}', 'references')
            for key, allowed in [('intent_ids',intents),('flags',flags),('flags_candidates',flags),('document_type_ids',docs),('sender_family_ids',families)]:
                if key in o and isinstance(o[key], list):
                    check(set(o[key]) <= allowed, f'{name}: invalid {key}', 'references')
            for key in ['priority','source_priority','default_priority_candidate']:
                if key in o:
                    check(o[key] in PRIORITIES, f'{name}: invalid {key}', 'references')
            if 'source_id' in o:
                check(o['source_id'] in sources, f'{name}: unknown source ID', 'references')
    # Phase 4.1 (2026-11-30) structures: focus views, disabled floors, provenance vocabulary.
    versions = {data['metadata']['schema_version'] for name, data in d.items() if name != 'email_test_dataset'}
    check(len(versions) == 1, f'Inconsistent KB schema versions: {versions}')
    sub_parent = {s['id']: c['id'] for c in tax['categories'] for s in c['subcategories']}
    vocab = set(tax['metadata'].get('provenance_values', {})) | {'PENDING'}
    for view in tax.get('employee_focus_views', {}).get('views', []):
        vid = view['view_id']
        check(set(view['category_ids']) <= cats, f'{vid}: unknown category', 'references')
        check(set(view.get('related_category_ids', [])) <= cats, f'{vid}: unknown related category', 'references')
        for s in view['subcategory_ids']:
            check(sub_parent.get(s) in view['category_ids'], f'{vid}: subcategory {s} outside its categories', 'references')
        check(set(view.get('related_subcategory_ids', [])) <= subs, f'{vid}: unknown related subcategory', 'references')
        check(set(view.get('document_type_ids', [])) <= docs, f'{vid}: unknown document type', 'references')
        check(view['mapping_validation'] == 'PENDING_VALIDATION', f'{vid}: mapping marked validated without evidence')
    view_ids = {v['view_id'] for v in tax.get('employee_focus_views', {}).get('views', [])}
    for floor in d['priority_rules']['policy'].get('category_priority_floors', []):
        fid = floor['floor_id']
        check(floor['enabled'] is False, f'{fid}: floor enabled before validation')
        check(floor['view_id'] in view_ids, f'{fid}: unknown view', 'references')
        for key in ['floor_candidate', 'workshop_proposal']:
            if key in floor:
                check(floor[key] is None or floor[key] in PRIORITIES, f'{fid}: invalid {key}', 'references')
        check(floor['floor_provenance'] != 'EMPLOYEE_CONFIRMED', f'{fid}: proposed floor marked employee-confirmed')
    for name, data in d.items():
        for o in walk(data):
            for key, value in o.items():
                if (key == 'provenance' or key.endswith('_provenance')) and isinstance(value, str):
                    tokens = set(re.findall(r'\b[A-Z][A-Z_]{3,}\b', value))
                    check(bool(tokens) and tokens <= vocab, f'{name}: unknown provenance value {value!r}', 'references')
    # Phase 4.2: unvalidated mechanisms stay disabled and cannot change counters or priority.
    for name, data in d.items():
        for o in walk(data):
            for key in ('enabled', 'affects_workload_counters', 'affects_priority'):
                if key in o:
                    check(o[key] is False, f'{name}: {key} must be false before validation')
    grouping = [r for r in rules if r['rule_id'] == 'HEUR_REMINDER_GROUPING']
    if grouping:
        g = grouping[0]
        check('default_priority_candidate' not in g, 'HEUR_REMINDER_GROUPING: unvalidated default priority present')
        check(g.get('enabled') is False and g.get('affects_workload_counters') is False,
              'HEUR_REMINDER_GROUPING: must be disabled and counter-neutral')
        # Phase 4.3.1: any edge case that allows grouping must require request-instance identity.
        for case in d['edge_cases']['cases']:
            behaviour = case['expected_behavior'].casefold()
            if 'regroup' in behaviour:
                check('instance' in behaviour or 'pas de regroupement' in behaviour,
                      f"{case['case_id']}: grouping guidance must require request-instance identity")
        # Phase 4.2.1: merging requires a validated request-instance identity.
        check(g.get('request_instance_identity_required') is True,
              'HEUR_REMINDER_GROUPING: request-instance identity must be required')
    solution = d['priority_rules']['policy'].get('reminder_grouping', {}).get('proposed_solution')
    if solution is not None:
        check(solution['enabled'] is False and solution['affects_workload_counters'] is False,
              'reminder_grouping.proposed_solution must be disabled and counter-neutral')
        identity = solution.get('request_instance_identity') or {}
        check(identity.get('required') is True, 'reminder_grouping: request_instance_identity.required must be true')
        check(identity.get('validated_method') is None or identity.get('status') == 'VALIDATED',
              'reminder_grouping: an identity method cannot be set before validation')
        insufficient = ' '.join(identity.get('insufficient_evidence', [])).casefold()
        for term in ('fil', 'dossier', 'type de demande'):
            check(term in insufficient, f'reminder_grouping: {term!r} must be listed as insufficient evidence')
    for label, targets in tax.get('experimental_mappings', {}).get('workspace_studio_poc_20261130', {}).get('labels', {}).items():
        check(set(targets) <= cats, f'Studio mapping {label}: unknown category', 'references')
    for p in d['extraction_patterns']['patterns']:
        pattern = re.compile(p['regex'], re.IGNORECASE)
        for s in p['positive_synthetic_examples']:
            check(bool(pattern.search(s)), f'{p["pattern_id"]}: positive fixture failed: {s}', 'regex_fixtures')
        for s in p['negative_synthetic_examples']:
            check(not pattern.search(s), f'{p["pattern_id"]}: negative fixture failed: {s}', 'regex_fixtures')
    if not args.core_only:
        e = d['email_test_dataset']; a = e['records']; b = e['supplementary_evidence']
        sim_ids = unique_ids(a, 'case_id', 'simulation'); ann_ids = unique_ids(b, 'case_id', 'annex')
        check(len(a)==50 and len(b)==33 and not sim_ids & ann_ids, 'Dataset size or IDs mismatch')
        check(all(r['human_annotation'] is None and r['eligible_for_accuracy_scoring'] is False for r in a+b), 'Unvalidated records incorrectly eligible for scoring')
        check(all(set(r['possible_overlap_with']) <= sim_ids for r in b), 'Invalid overlap reference', 'references')
        check(collections.Counter(r['gemini_annotation']['priority'] for r in a)=={'P1':10,'P2':17,'P3':12,'P4':11}, 'Simulation priority totals mismatch')
        for k,total in [('business_action_required',39),('requires_review',8),('thread_context_needed',24),('attachment_consultation_recommended',24)]:
            check(sum(r['gemini_annotation'][k] is True for r in a)==total, f'Simulation {k} totals mismatch')
        check(collections.Counter(r['gemini_annotation']['method'] for r in a)=={'Règle déterministe':26,'Intelligence artificielle':20,'Vérification humaine':4}, 'Simulation method totals mismatch')
        for src in manifest['sources']:
            if src.get('bundled'):
                path = ROOT / src['path']
                check(hashlib.sha256(path.read_bytes()).hexdigest()==src['sha256'], f'Original changed: {src["path"]}', 'source_hashes')
                read(path)
    print('Resources:', len(d), '| categories:',len(cats),'| subcategories:',len(subs),'| rules:',len(rules))
    if not args.core_only:
        print('Evidence: 50 simulation records + 33 annex records; 0 human-validated.')
    print('Checks:',sum(checks.values()),dict(checks))
    if errors:
        for e in errors:print('FAIL:',e)
        return 1
    print('PASS — structural integrity, cross-references, synthetic regex fixtures'+(' and original JSON hashes' if not args.core_only else '')+'.')
    print('NOT validated: business accuracy, real email patterns, model performance, privacy/compliance, production readiness.')
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
