import { XCircle } from "lucide-react";
import { explain } from "@/lib/api";

/** Plain-French error for the operator; the technical diagnostic stays available, folded away. */
export function ErrorNotice({ error, title }: { error: unknown; title?: string }) {
  const { message, technical } = explain(error);
  return (
    <div role="alert" className="rounded-md border border-danger-line bg-danger-soft px-3 py-2.5 text-ui text-danger">
      <div className="flex gap-2">
        <XCircle className="mt-px size-4 shrink-0" />
        <div className="min-w-0">
          {title && <p className="font-semibold">{title}</p>}
          <p>{message}</p>
          {technical && (
            <details className="mt-1 text-meta text-ink-3">
              <summary className="cursor-pointer select-none">Détails techniques</summary>
              <code className="mt-1 block break-all font-mono">{technical}</code>
            </details>
          )}
        </div>
      </div>
    </div>
  );
}
