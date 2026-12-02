import { useMemo, useState } from "react";
import { Plus, RotateCcw, Search, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Checkbox } from "@/components/ui/checkbox";
import { Dialog, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle } from "@/components/ui/dialog";
import type { CorrectableValues, MessageDetail, Priority, Taxonomy } from "@/lib/api";
import { FIELD_LABEL, PRIORITY_TONE } from "@/lib/labels";
import { cn } from "@/lib/utils";
import { ErrorNotice } from "./ErrorNotice";

type Draft = CorrectableValues;
const fold = (s: string) => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();
const same = (a: unknown, b: unknown) => JSON.stringify(a) === JSON.stringify(b);

function Segmented<T extends string | boolean | null>({ label, value, options, onChange }: {
  label: string; value: T; options: { value: T; label: React.ReactNode }[]; onChange: (v: T) => void;
}) {
  return (
    <div role="radiogroup" aria-label={label} className="inline-flex w-fit rounded-md border border-line-strong p-0.5">
      {options.map((o) => (
        <button key={String(o.value)} type="button" role="radio" aria-checked={value === o.value} onClick={() => onChange(o.value)}
          className={cn("inline-flex h-7 items-center gap-1.5 rounded px-2.5 text-ui transition-colors",
            value === o.value ? "bg-accent font-medium text-white" : "text-ink-2 hover:bg-hover")}>
          {o.label}
        </button>
      ))}
    </div>
  );
}

export function CorrectionDialog({ open, onOpenChange, message, taxonomy, saving, error, onSave }: {
  open: boolean; onOpenChange: (open: boolean) => void; message: MessageDetail; taxonomy: Taxonomy;
  saving: boolean; error: unknown;
  onSave: (body: { set?: Partial<CorrectableValues>; revert?: string[] }) => void;
}) {
  const initial = useMemo<Draft>(() => ({
    primary_category_id: message.primary_category_id, category_ids: message.category_ids,
    subcategory_ids: message.subcategory_ids, priority: message.priority, action_required: message.action_required,
    review_required: message.review_required,
  }), [message]);
  const [draft, setDraft] = useState<Draft>(initial);
  const [query, setQuery] = useState("");
  const corrected = Object.keys(message.corrections);
  const parentOf = useMemo(() => new Map(taxonomy.categories.flatMap((c) => c.subcategories.map((s) => [s.id, c.id] as const))), [taxonomy]);
  const catName = (id: string) => taxonomy.categories.find((c) => c.id === id)?.name_fr ?? id;

  const addCategory = (id: string) => setDraft((d) => d.category_ids.includes(id) || d.category_ids.length >= 4 ? d
    : { ...d, category_ids: [...d.category_ids, id], primary_category_id: d.primary_category_id ?? id });
  const removeCategory = (id: string) => setDraft((d) => {
    const cats = d.category_ids.filter((c) => c !== id);
    return { ...d, category_ids: cats, subcategory_ids: d.subcategory_ids.filter((s) => parentOf.get(s) !== id),
      primary_category_id: d.primary_category_id === id ? cats[0] ?? null : d.primary_category_id };
  });
  const toggleSub = (id: string) => setDraft((d) => {
    if (d.subcategory_ids.includes(id)) return { ...d, subcategory_ids: d.subcategory_ids.filter((s) => s !== id) };
    const parent = parentOf.get(id)!;
    if (!d.category_ids.includes(parent) && d.category_ids.length >= 4) return d;
    const cats = d.category_ids.includes(parent) ? d.category_ids : [...d.category_ids, parent];
    return { ...d, category_ids: cats, subcategory_ids: [...d.subcategory_ids, id], primary_category_id: d.primary_category_id ?? parent };
  });

  const results = useMemo(() => {
    const q = fold(query.trim());
    if (!q) return taxonomy.categories.filter((c) => !draft.category_ids.includes(c.id)).map((c) => ({ kind: "cat" as const, id: c.id, label: c.name_fr, parent: "" }));
    const out: { kind: "cat" | "sub"; id: string; label: string; parent: string }[] = [];
    for (const c of taxonomy.categories) {
      if (fold(c.name_fr).includes(q) && !draft.category_ids.includes(c.id)) out.push({ kind: "cat", id: c.id, label: c.name_fr, parent: "" });
      for (const s of c.subcategories) {
        if (fold(s.name_fr).includes(q) && !draft.subcategory_ids.includes(s.id)) out.push({ kind: "sub", id: s.id, label: s.name_fr, parent: c.name_fr });
      }
    }
    return out.slice(0, 30);
  }, [query, taxonomy, draft.category_ids, draft.subcategory_ids]);

  const changes: Partial<CorrectableValues> = {};
  const classificationChanged = !same(draft.category_ids, initial.category_ids) ||
    !same([...draft.subcategory_ids].sort(), [...initial.subcategory_ids].sort()) || draft.primary_category_id !== initial.primary_category_id;
  if (classificationChanged) Object.assign(changes, {
    primary_category_id: draft.primary_category_id, category_ids: draft.category_ids, subcategory_ids: draft.subcategory_ids,
  });
  if (draft.priority !== initial.priority && draft.priority) changes.priority = draft.priority;
  if (draft.action_required !== initial.action_required) changes.action_required = draft.action_required;
  if (draft.review_required !== initial.review_required) changes.review_required = draft.review_required;
  const problem = classificationChanged && draft.category_ids.length === 0 ? "Sélectionnez au moins une catégorie." : null;
  const nothing = Object.keys(changes).length === 0;

  return (
    <Dialog open={open} onOpenChange={onOpenChange}>
      <DialogContent className="max-w-[760px]">
        <DialogHeader>
          <DialogTitle>Corriger la classification</DialogTitle>
          <DialogDescription>
            Vos corrections remplacent les valeurs automatiques, restent appliquées après une nouvelle analyse et sont enregistrées dans l'historique.
          </DialogDescription>
        </DialogHeader>

        <div className="min-h-0 flex-1 space-y-5 overflow-y-auto px-5 py-4">
          <div className="grid grid-cols-[128px_minmax(0,1fr)] items-center gap-x-4 gap-y-3">
            <span className="text-ui text-ink-3">Priorité</span>
            <Segmented label="Priorité" value={draft.priority} onChange={(v) => setDraft((d) => ({ ...d, priority: v }))}
              options={taxonomy.priorities.map((p) => ({ value: p.id as Priority | null, label: (
                <><span className={cn("size-2 rounded-full", PRIORITY_TONE[p.id].dot, draft.priority === p.id && "ring-1 ring-white")} />{p.label}</>
              ) }))} />
            <span className="text-ui text-ink-3">Action requise</span>
            <Segmented label="Action requise" value={draft.action_required} onChange={(v) => setDraft((d) => ({ ...d, action_required: v }))}
              options={[{ value: true, label: "Oui" }, { value: false, label: "Non" }, { value: null, label: "Inconnue" }]} />
          </div>

          <div>
            <div className="mb-1.5 flex items-baseline justify-between">
              <h3 className="text-ui font-semibold text-ink">Catégories</h3>
              <span className="text-meta text-ink-3">{draft.category_ids.length} sur 4 au maximum ; cliquez sur le rond pour choisir la principale</span>
            </div>
            {draft.category_ids.length === 0 ? (
              <p className="rounded-md border border-dashed px-3 py-3 text-ui text-ink-3">Aucune catégorie. Recherchez-en une ci-dessous.</p>
            ) : (
              <ul className="divide-y rounded-md border">
                {draft.category_ids.map((cid) => {
                  const cat = taxonomy.categories.find((c) => c.id === cid);
                  const primary = draft.primary_category_id === cid;
                  return (
                    <li key={cid} className="px-3 py-2">
                      <div className="flex items-center gap-2">
                        <button type="button" role="radio" aria-checked={primary} aria-label={`Définir « ${catName(cid)} » comme catégorie principale`}
                          onClick={() => setDraft((d) => ({ ...d, primary_category_id: cid }))}
                          className={cn("grid size-4 place-items-center rounded-full border", primary ? "border-accent" : "border-line-strong hover:border-ink-3")}>
                          {primary && <span className="size-2 rounded-full bg-accent" />}
                        </button>
                        <span className="flex-1 text-ui font-medium text-ink">{catName(cid)}</span>
                        {primary && <span className="text-meta text-accent">Principale</span>}
                        <button type="button" onClick={() => removeCategory(cid)} aria-label={`Retirer « ${catName(cid)} »`}
                          className="rounded p-0.5 text-ink-3 hover:bg-hover hover:text-ink"><X className="size-4" /></button>
                      </div>
                      {cat && cat.subcategories.length > 0 && (
                        <div className="mt-1.5 flex flex-wrap gap-1.5 pl-6">
                          {cat.subcategories.map((s) => {
                            const on = draft.subcategory_ids.includes(s.id);
                            return (
                              <button key={s.id} type="button" aria-pressed={on} onClick={() => toggleSub(s.id)}
                                className={cn("rounded border px-2 py-0.5 text-meta transition-colors",
                                  on ? "border-accent bg-accent-soft font-medium text-accent" : "border-line text-ink-2 hover:bg-hover")}>
                                {s.name_fr}
                              </button>
                            );
                          })}
                        </div>
                      )}
                    </li>
                  );
                })}
              </ul>
            )}

            <label className="relative mt-3 block">
              <Search className="pointer-events-none absolute left-2.5 top-2 size-4 text-ink-3" />
              <input value={query} onChange={(e) => setQuery(e.target.value)} aria-label="Rechercher une catégorie ou une sous-catégorie"
                placeholder="Ajouter : rechercher une catégorie ou une sous-catégorie (ex. arrêt, devis, épave)"
                className="h-8 w-full rounded-md border border-line-strong pl-8 pr-3 text-ui placeholder:text-ink-3 focus:border-focus focus:outline-none focus:ring-2 focus:ring-focus/25" />
            </label>
            <ul className="mt-1.5 max-h-44 overflow-y-auto rounded-md border" aria-label="Résultats">
              {results.length === 0 && <li className="px-3 py-2 text-ui text-ink-3">Aucun résultat.</li>}
              {results.map((r) => (
                <li key={r.id}>
                  <button type="button" disabled={draft.category_ids.length >= 4 && (r.kind === "cat" || !draft.category_ids.includes(parentOf.get(r.id) ?? ""))}
                    onClick={() => (r.kind === "cat" ? addCategory(r.id) : toggleSub(r.id))}
                    className="flex w-full items-center gap-2 px-3 py-1.5 text-left text-ui hover:bg-hover disabled:cursor-not-allowed disabled:opacity-50">
                    <Plus className="size-3.5 text-ink-3" />
                    <span className="text-ink">{r.label}</span>
                    {r.kind === "sub" && <span className="truncate text-meta text-ink-3">dans {r.parent}</span>}
                  </button>
                </li>
              ))}
            </ul>
          </div>

          <label className="flex items-center gap-2 text-ui text-ink">
            <Checkbox checked={draft.review_required} onCheckedChange={(v) => setDraft((d) => ({ ...d, review_required: v === true }))} />
            Laisser cet e-mail dans « À vérifier »
          </label>

          {problem && <p className="text-ui text-danger">{problem}</p>}
          {error != null && <ErrorNotice error={error} title="La correction n'a pas été enregistrée." />}
        </div>

        <DialogFooter className="justify-between">
          <div>
            {corrected.length > 0 && (
              <Button variant="ghost" size="sm" disabled={saving} onClick={() => onSave({ revert: corrected })}
                title={`Champs corrigés : ${corrected.map((k) => FIELD_LABEL[k] ?? k).join(", ")}`}>
                <RotateCcw />Rétablir les valeurs automatiques
              </Button>
            )}
          </div>
          <div className="flex gap-2">
            <Button variant="outline" size="sm" onClick={() => onOpenChange(false)} disabled={saving}>Annuler</Button>
            <Button size="sm" onClick={() => onSave({ set: changes })} disabled={saving || nothing || problem !== null}>
              {saving ? "Enregistrement…" : "Enregistrer la correction"}
            </Button>
          </div>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
