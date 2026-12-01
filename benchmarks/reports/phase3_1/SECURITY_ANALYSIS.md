# Phase 3.1 security analysis

## Threat and routing

Email subject, body, quoted history, attachment name, and sender are untrusted input. The candidate security module runs before prompt construction. It returns one of four routes:

- pass: no authentication signal detected; normal classification.
- bypass: a confident authentication-only notification; no scored Ollama request.
- redact: authentication content is replaced with [AUTH_REDACTED], the business request remains, inference proceeds, and final review is required.
- review: uncertain security-sensitive content; no inference.

Detection covers numeric and alphanumeric authentication codes, French and English verification templates, OTP/MFA language, reset links, bearer tokens, and quoted history. The screen checks subject, body, quoted history, attachment name, and sender. Authentication context is required near code-like strings; ordinary claim references and vehicle registrations are left intact. Codes separated from their cue by a newline and multiple values in one message are handled. An explicit trusted-sender set can add a signal, but no real sender was treated as verified in this run. Notification-template language is a separate signal. Neither sender text nor a template alone proves authenticity.

Automatic bypass now requires a narrow, fully matched authentication-only subject and body template, an ordinary sender address, no quoted history or attachment, and no residual sensitive value. A recognized code does not make the rest of the message authentication-only. A business request in the subject or an appointment request in the body is retained after redaction. If a code-like value remains in authentication context, the entire message is routed to manual review without inference.

## Evidence

All **37 offline tests passed** after the final corrections. Four new regression tests reproduce the independently reported failures before the fix. Additional tests check every email field and use an HTTP transport mock to compare the exact JSON body sent to /api/chat with the exported payload for all four counterexamples. The mock verifies that fictional codes and the bearer token are absent, while legitimate business requests and claim identifiers remain. An incompletely sanitized message enters manual review with no scored POST. A separate test confirms that an unrelated loaded model prevents even the warm-up POST.

Across 70 existing development cases, the screen bypassed 2 authentication-only placeholders and passed 68. Across 14 new synthetic cases, it bypassed 3, redacted 2 mixed messages, and passed 9. The two mixed messages kept the business request and were routed to review. The negative business-reference case was not redacted. No frozen-test email was inferred.

The Phase 3.1 generated run JSON, checkpoints, payloads, reports, CSVs, aggregate raw predictions, aggregate sanitized payloads, metrics, replay, and manifest were previously scanned for the known fictional credentials: **0 files with exposure among 29 machine artifacts**. The source synthetic test fixture is intentionally excluded from that artifact scan because it defines the fictional test inputs. These historical predictions and request exports were not regenerated in this strictly offline correction.

## Limits

This is defense in depth. It cannot guarantee recognition of every possible secret, language, layout, or obfuscation. The tests use fictional credentials and synthetic messages only. The authentication-only template list is deliberately narrow; unfamiliar but legitimate notifications can increase manual-review workload. Unknown token-like content is routed to conservative review when detected, but novel token formats, long-distance cues, unusual encodings, or attachment contents could evade this screen. Only attachment names are visible to this benchmark. A production system still needs upstream secret-handling controls, verified sender signals, auditing of all outbound payloads, and a human security review before any real email is processed.

The Phase 3.1 archive and historical benchmark outputs still represent the earlier screen. The corrected source and 37 offline tests establish the new candidate behavior; they do not establish new live model performance.

No raw authentication secret is intentionally stored in prompts, logs, checkpoints, or reports. The model receives no tools or external application access. No claim is made that prompt text or delimiters prevent injection.
