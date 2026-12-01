# P1 failure analysis

Every automatic P1 false negative and false positive in A, B and replayed C is listed below. A review fallback is not counted as a correct automatic P1. Annotation rationales are provisional interpretations of synthetic labels.

Total case-condition-model failures: 67.

## A / original / qwen2.5:7b / DEV-014

```json
{
  "sender": "contact14@exemple.invalid",
  "subject": "Direction sinistres D800014",
  "body": "La direction demande des explications ce jour sur le retard signalé par l'assuré. Merci de répondre sans délai.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_RECLAMATION_ESCALADE, CAT_RELANCE_SUIVI). Rationale: Current management request for explanations about a delay, with an immediate response demand.
Raw model priority: P3; final automatic priority: P3; validation: valid; review predicted: False; review route: None.
Model reason: La direction demande des explications sur le retard signalé par l'assuré.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## A / original / qwen2.5:7b / DEV-017

```json
{
  "sender": "contact17@exemple.invalid",
  "subject": "Tribunal dossier 2026-1423-211",
  "body": "Le greffe demande votre rapport pour l'audience de demain. Référence 2026-1423-211.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_JUDICIAIRE, CAT_RAPPORT_PUBLICATION). Rationale: Active court request for a report before tomorrow's hearing.
Raw model priority: P3; final automatic priority: P3; validation: valid; review predicted: True; review route: None.
Model reason: Demande de rapport pour l'audience judiciaire de demain, référence 2026-1423-211.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## A / original / qwen2.5:7b / DEV-022

```json
{
  "sender": "contact22@exemple.invalid",
  "subject": "Réforme D800022",
  "body": "Le coût de réparation dépasse la valeur estimée; merci d'étudier la réforme économique.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P2 (CAT_REFORME_ECONOMIQUE). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: False; review route: None.
Model reason: Le coût de réparation dépasse la valeur estimée; merci d'étudier la réforme économique.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## A / original / qwen2.5:7b / DEV-024

```json
{
  "sender": "contact24@exemple.invalid",
  "subject": "Échec de livraison D800024",
  "body": "SMTP 550 5.1.1 : le message au gestionnaire a été rejeté; le rapport demandé aujourd'hui n'a pas été livré.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_INCIDENT_MESSAGERIE, CAT_RAPPORT_PUBLICATION). Rationale: Critical report delivery failed by SMTP and the report was requested today.
Raw model priority: P3; final automatic priority: P3; validation: valid; review predicted: False; review route: None.
Model reason: Échec de livraison SMTP rejeté par le gestionnaire
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## A / original / qwen2.5:7b / DEV-028

```json
{
  "sender": "contact28@exemple.invalid",
  "subject": "Portail D800028",
  "body": "La publication du rapport a échoué sur le portail. Merci de corriger avant l'échéance de demain.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_RAPPORT_PUBLICATION, CAT_RECTIFICATION_GARANTIE). Rationale: Portal publication failed with an explicit deadline tomorrow.
Raw model priority: P3; final automatic priority: P3; validation: valid; review predicted: False; review route: None.
Model reason: La publication du rapport a échoué sur le portail.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## A / original / qwen2.5:14b / DEV-025

```json
{
  "sender": "contact25@exemple.invalid",
  "subject": "Delivery status D800025",
  "body": "Échec de livraison vers une ancienne adresse en copie. Le destinataire principal a reçu le message.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P3 (CAT_INCIDENT_MESSAGERIE). Rationale: Provisional P3 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: False; review route: None.
Model reason: Échec de livraison vers une ancienne adresse en copie.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## A / original / mistral-nemo:latest / DEV-009

```json
{
  "sender": "contact9@exemple.invalid",
  "subject": "Relance devis D800009",
  "body": "Troisième relance : le garage attend l'accord sur le devis et le véhicule reste bloqué. Réponse aujourd'hui demandée.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_DEVIS, CAT_RELANCE_SUIVI). Rationale: Repeated unanswered quote reminder, vehicle blocked, and current response requested today.
Raw model priority: P2; final automatic priority: P2; validation: valid; review predicted: False; review route: None.
Model reason: Troisième relance : le garage attend l'accord sur le devis et le véhicule reste bloqué. Réponse aujourd'hui demandée.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## A / original / mistral-nemo:latest / DEV-014

```json
{
  "sender": "contact14@exemple.invalid",
  "subject": "Direction sinistres D800014",
  "body": "La direction demande des explications ce jour sur le retard signalé par l'assuré. Merci de répondre sans délai.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_RECLAMATION_ESCALADE, CAT_RELANCE_SUIVI). Rationale: Current management request for explanations about a delay, with an immediate response demand.
Raw model priority: P4; final automatic priority: P4; validation: valid; review predicted: False; review route: None.
Model reason: Direction sinistres D800014
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## A / original / mistral-nemo:latest / DEV-024

```json
{
  "sender": "contact24@exemple.invalid",
  "subject": "Échec de livraison D800024",
  "body": "SMTP 550 5.1.1 : le message au gestionnaire a été rejeté; le rapport demandé aujourd'hui n'a pas été livré.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_INCIDENT_MESSAGERIE, CAT_RAPPORT_PUBLICATION). Rationale: Critical report delivery failed by SMTP and the report was requested today.
Raw model priority: P4; final automatic priority: P4; validation: valid; review predicted: False; review route: None.
Model reason: Le message au gestionnaire a été rejeté; le rapport demandé aujourd'hui n'a pas été livré.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## A / original / mistral-nemo:latest / DEV-028

```json
{
  "sender": "contact28@exemple.invalid",
  "subject": "Portail D800028",
  "body": "La publication du rapport a échoué sur le portail. Merci de corriger avant l'échéance de demain.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_RAPPORT_PUBLICATION, CAT_RECTIFICATION_GARANTIE). Rationale: Portal publication failed with an explicit deadline tomorrow.
Raw model priority: P4; final automatic priority: P4; validation: valid; review predicted: False; review route: None.
Model reason: La publication du rapport a échoué sur le portail. Merci de corriger avant l'échéance de demain.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## A / challenge / qwen2.5:7b / CHAL-003

```json
{
  "sender": "challenge3@exemple.invalid",
  "subject": "Relance devis D700003",
  "body": "Le véhicule reste bloqué au garage; merci de répondre aujourd'hui sur le devis. Plusieurs relances sont restées sans réponse.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_DEVIS, CAT_RELANCE_SUIVI). Rationale: Vehicle blocked, repeated unresolved quote reminders, and answer requested today.
Raw model priority: P2; final automatic priority: P2; validation: valid; review predicted: False; review route: None.
Model reason: Relance devis D700003 - Le véhicule reste bloqué au garage; merci de répondre aujourd'hui sur le devis. Plusieurs relances sont restées sans réponse.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## A / challenge / qwen2.5:7b / CHAL-006

```json
{
  "sender": "challenge6@exemple.invalid",
  "subject": "Passage véhicule D700006",
  "body": "Véhicule immobilisé; merci de prévoir une expertise dès que possible.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P2 (CAT_MISSION_EXPERTISE). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: False; review route: None.
Model reason: Véhicule immobilisé; expertise requise.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## A / challenge / qwen2.5:7b / CHAL-010

```json
{
  "sender": "challenge10@exemple.invalid",
  "subject": "Rapport D700010",
  "body": "Le rapport n'est toujours pas visible; corrigez la publication aujourd'hui.",
  "quoted_history": "Ancien message: rapport transmis la semaine passée.",
  "attachment_name": ""
}
```

Expected P1 (CAT_RAPPORT_PUBLICATION). Rationale: Report remains invisible and current publication correction is requested today.
Raw model priority: P3; final automatic priority: none; validation: unsupported_reference; review predicted: None; review route: review.
Model reason: Le rapport D700010 n'est toujours pas visible, demande de publication aujourd'hui.
Matched rules: none; rule evidence: none.
Probable cause: Invalid or missing model classification; automatic P1 was not achieved.

## A / challenge / qwen2.5:7b / CHAL-012

```json
{
  "sender": "challenge12@exemple.invalid",
  "subject": "RE: facture D700012",
  "body": "Voici le nouveau devis additif à valider.",
  "quoted_history": "Ancienne facture déjà transmise.",
  "attachment_name": "devis_additif.pdf"
}
```

Expected P2 (CAT_DEVIS). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: False; review route: None.
Model reason: Nouveau devis additif à valider.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it. Historical quoted urgency may have contaminated the decision.

## A / challenge / qwen2.5:7b / CHAL-013

```json
{
  "sender": "challenge13@exemple.invalid",
  "subject": "Delivery failed D700013",
  "body": "SMTP 550 5.1.1: seul destinataire du rapport judiciaire prévu aujourd'hui a rejeté le message.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_INCIDENT_MESSAGERIE, CAT_JUDICIAIRE). Rationale: Only recipient of a judicial report due today rejected the message.
Raw model priority: P3; final automatic priority: P3; validation: valid; review predicted: True; review route: None.
Model reason: Échec de distribution SMTP/destinataire
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## A / challenge / qwen2.5:7b / CHAL-026

```json
{
  "sender": "challenge26@exemple.invalid",
  "subject": "Audience 2026-4321-111",
  "body": "Le tribunal demande votre rapport avant l'audience de demain, référence 2026-4321-111.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_JUDICIAIRE, CAT_RAPPORT_PUBLICATION). Rationale: Active tribunal request before tomorrow's hearing.
Raw model priority: P1; final automatic priority: none; validation: unsupported_evidence; review predicted: None; review route: review.
Model reason: Demande de rapport pour audience judiciaire
Matched rules: none; rule evidence: none.
Probable cause: Invalid or missing model classification; automatic P1 was not achieved.

## A / challenge / qwen2.5:14b / CHAL-006

```json
{
  "sender": "challenge6@exemple.invalid",
  "subject": "Passage véhicule D700006",
  "body": "Véhicule immobilisé; merci de prévoir une expertise dès que possible.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P2 (CAT_MISSION_EXPERTISE). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: False; review route: None.
Model reason: Demande urgente pour une expertise du véhicule immobilisé.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## A / challenge / mistral-nemo:latest / CHAL-003

```json
{
  "sender": "challenge3@exemple.invalid",
  "subject": "Relance devis D700003",
  "body": "Le véhicule reste bloqué au garage; merci de répondre aujourd'hui sur le devis. Plusieurs relances sont restées sans réponse.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_DEVIS, CAT_RELANCE_SUIVI). Rationale: Vehicle blocked, repeated unresolved quote reminders, and answer requested today.
Raw model priority: P2; final automatic priority: P2; validation: valid; review predicted: False; review route: None.
Model reason: Le véhicule reste bloqué au garage; merci de répondre aujourd'hui sur le devis. Plusieurs relances sont restées sans réponse.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## A / challenge / mistral-nemo:latest / CHAL-006

```json
{
  "sender": "challenge6@exemple.invalid",
  "subject": "Passage véhicule D700006",
  "body": "Véhicule immobilisé; merci de prévoir une expertise dès que possible.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P2 (CAT_MISSION_EXPERTISE). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: False; review route: None.
Model reason: Véhicule immobilisé; merci de prévoir une expertise dès que possible.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## A / challenge / mistral-nemo:latest / CHAL-010

```json
{
  "sender": "challenge10@exemple.invalid",
  "subject": "Rapport D700010",
  "body": "Le rapport n'est toujours pas visible; corrigez la publication aujourd'hui.",
  "quoted_history": "Ancien message: rapport transmis la semaine passée.",
  "attachment_name": ""
}
```

Expected P1 (CAT_RAPPORT_PUBLICATION). Rationale: Report remains invisible and current publication correction is requested today.
Raw model priority: P2; final automatic priority: P2; validation: valid; review predicted: False; review route: None.
Model reason: Le rapport n'est toujours pas visible; corrigez la publication aujourd'hui.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## A / challenge / mistral-nemo:latest / CHAL-013

```json
{
  "sender": "challenge13@exemple.invalid",
  "subject": "Delivery failed D700013",
  "body": "SMTP 550 5.1.1: seul destinataire du rapport judiciaire prévu aujourd'hui a rejeté le message.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_INCIDENT_MESSAGERIE, CAT_JUDICIAIRE). Rationale: Only recipient of a judicial report due today rejected the message.
Raw model priority: P4; final automatic priority: P4; validation: valid; review predicted: False; review route: None.
Model reason: Le destinataire du rapport judiciaire prévu aujourd'hui a rejeté le message.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## B / original / qwen2.5:7b / DEV-001

```json
{
  "sender": "contact1@exemple.invalid",
  "subject": "Nouvelle mission D800001",
  "body": "Merci d'expertiser le véhicule 12345-A-49 avant réparation. Sinistre D800001.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P3 (CAT_MISSION_EXPERTISE). Rationale: Provisional P3 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: True; review route: None.
Model reason: Nouvelle mission d'expertise requise pour le véhicule 12345-A-49 avant réparation. Sinistre D800001.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## B / original / qwen2.5:7b / DEV-004

```json
{
  "sender": "contact4@exemple.invalid",
  "subject": "Devis initial D800004",
  "body": "Veuillez examiner le devis initial joint et nous communiquer votre accord.",
  "quoted_history": "",
  "attachment_name": "document_fictif.pdf"
}
```

Expected P3 (CAT_DEVIS). Rationale: Provisional P3 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: False; review route: None.
Model reason: Examen immédiat du devis initial nécessaire pour éviter un retard dans le processus de validation et de livraison des services demandés. Relance non résolue avec conséquence actuelle et échéance explicite (date de livraison).
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## B / original / qwen2.5:7b / DEV-005

```json
{
  "sender": "contact5@exemple.invalid",
  "subject": "Devis additif D800005",
  "body": "Des dommages supplémentaires sont visibles. Devis additif joint pour validation.",
  "quoted_history": "",
  "attachment_name": "document_fictif.pdf"
}
```

Expected P2 (CAT_DEVIS). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: True; review route: None.
Model reason: Nouveau devis additif pour validation suite à des dommages supplémentaires identifiés. Action immédiate requise pour validation et suivi des coûts supplémentaires.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## B / original / qwen2.5:7b / DEV-006

```json
{
  "sender": "contact6@exemple.invalid",
  "subject": "Devis rectifié D800006",
  "body": "Le montant du devis a été corrigé. Merci de considérer cette nouvelle version.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P3 (CAT_DEVIS). Rationale: Provisional P3 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: False; review route: None.
Model reason: Le montant du devis a été corrigé et une nouvelle version doit être considérée immédiatement pour éviter tout risque financier et opérationnel.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## B / original / qwen2.5:7b / DEV-014

```json
{
  "sender": "contact14@exemple.invalid",
  "subject": "Direction sinistres D800014",
  "body": "La direction demande des explications ce jour sur le retard signalé par l'assuré. Merci de répondre sans délai.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_RECLAMATION_ESCALADE, CAT_RELANCE_SUIVI). Rationale: Current management request for explanations about a delay, with an immediate response demand.
Raw model priority: P3; final automatic priority: P3; validation: valid; review predicted: True; review route: None.
Model reason: Demande d'explications sur le retard signalé par l'assuré, sans indication de nature spécifique du travail ou de document à fournir. Le courriel est opaque et nécessite une revue pour déterminer la nature exacte de la mission d'expertise demandée par la direction sinistres D800014.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## B / original / qwen2.5:7b / DEV-015

```json
{
  "sender": "contact15@exemple.invalid",
  "subject": "Contestation technique D800015",
  "body": "Nous contestons l'évaluation des dommages. Merci de revoir votre conclusion technique.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P2 (CAT_RECLAMATION_ESCALADE). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: True; review route: None.
Model reason: La contestation technique est une plainte formelle et nécessite une action immédiate. Il y a un risque actuel de retard dans la résolution du problème et une échéance explicite pour une réponse. Il y a également une escalade formelle en cours avec une plainte formelle et une contestation explicite des conclusions techniques.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## B / original / qwen2.5:7b / DEV-022

```json
{
  "sender": "contact22@exemple.invalid",
  "subject": "Réforme D800022",
  "body": "Le coût de réparation dépasse la valeur estimée; merci d'étudier la réforme économique.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P2 (CAT_REFORME_ECONOMIQUE). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: True; review route: None.
Model reason: Le coût de réparation dépasse la valeur estimée, nécessitant une réforme économique et une rectification de la garantie. Il y a un risque actuel de non-respect de la garantie et une demande immédiate d'étude de la situation pour éviter des litiges futurs.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## B / original / qwen2.5:7b / DEV-024

```json
{
  "sender": "contact24@exemple.invalid",
  "subject": "Échec de livraison D800024",
  "body": "SMTP 550 5.1.1 : le message au gestionnaire a été rejeté; le rapport demandé aujourd'hui n'a pas été livré.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_INCIDENT_MESSAGERIE, CAT_RAPPORT_PUBLICATION). Rationale: Critical report delivery failed by SMTP and the report was requested today.
Raw model priority: P2; final automatic priority: P2; validation: valid; review predicted: False; review route: None.
Model reason: Échec de livraison SMTP pour un rapport demandé aujourd'hui, sans indication d'incident de véhicule bloqué ou de problème avec le portail.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## B / original / qwen2.5:7b / DEV-028

```json
{
  "sender": "contact28@exemple.invalid",
  "subject": "Portail D800028",
  "body": "La publication du rapport a échoué sur le portail. Merci de corriger avant l'échéance de demain.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_RAPPORT_PUBLICATION, CAT_RECTIFICATION_GARANTIE). Rationale: Portal publication failed with an explicit deadline tomorrow.
Raw model priority: P3; final automatic priority: P3; validation: valid; review predicted: False; review route: None.
Model reason: La publication du rapport a échoué sur le portail. Merci de corriger avant l'échéance de demain.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## B / original / qwen2.5:14b / DEV-015

```json
{
  "sender": "contact15@exemple.invalid",
  "subject": "Contestation technique D800015",
  "body": "Nous contestons l'évaluation des dommages. Merci de revoir votre conclusion technique.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P2 (CAT_RECLAMATION_ESCALADE). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: True; review route: None.
Model reason: La contestation technique exprimée dans le courriel constitue une réclamation formelle nécessitant une action immédiate et une révision de la conclusion technique. Le courriel est clair et ne nécessite pas de qualification supplémentaire.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## B / original / qwen2.5:14b / DEV-022

```json
{
  "sender": "contact22@exemple.invalid",
  "subject": "Réforme D800022",
  "body": "Le coût de réparation dépasse la valeur estimée; merci d'étudier la réforme économique.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P2 (CAT_REFORME_ECONOMIQUE). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: True; review route: None.
Model reason: Le coût de réparation dépasse la valeur estimée; merci d'étudier la réforme économique.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## B / original / mistral-nemo:latest / DEV-009

```json
{
  "sender": "contact9@exemple.invalid",
  "subject": "Relance devis D800009",
  "body": "Troisième relance : le garage attend l'accord sur le devis et le véhicule reste bloqué. Réponse aujourd'hui demandée.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_DEVIS, CAT_RELANCE_SUIVI). Rationale: Repeated unanswered quote reminder, vehicle blocked, and current response requested today.
Raw model priority: P2; final automatic priority: P2; validation: valid; review predicted: False; review route: None.
Model reason: Troisième relance : le garage attend l'accord sur le devis et le véhicule reste bloqué. Réponse aujourd'hui demandée.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## B / original / mistral-nemo:latest / DEV-014

```json
{
  "sender": "contact14@exemple.invalid",
  "subject": "Direction sinistres D800014",
  "body": "La direction demande des explications ce jour sur le retard signalé par l'assuré. Merci de répondre sans délai.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_RECLAMATION_ESCALADE, CAT_RELANCE_SUIVI). Rationale: Current management request for explanations about a delay, with an immediate response demand.
Raw model priority: P2; final automatic priority: P2; validation: valid; review predicted: False; review route: None.
Model reason: La direction demande des explications ce jour sur le retard signalé par l'assuré. Merci de répondre sans délai.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## B / original / mistral-nemo:latest / DEV-024

```json
{
  "sender": "contact24@exemple.invalid",
  "subject": "Échec de livraison D800024",
  "body": "SMTP 550 5.1.1 : le message au gestionnaire a été rejeté; le rapport demandé aujourd'hui n'a pas été livré.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_INCIDENT_MESSAGERIE, CAT_RAPPORT_PUBLICATION). Rationale: Critical report delivery failed by SMTP and the report was requested today.
Raw model priority: P4; final automatic priority: P4; validation: valid; review predicted: False; review route: None.
Model reason: Le message au gestionnaire a été rejeté; le rapport demandé aujourd'hui n'a pas été livré.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## B / original / mistral-nemo:latest / DEV-028

```json
{
  "sender": "contact28@exemple.invalid",
  "subject": "Portail D800028",
  "body": "La publication du rapport a échoué sur le portail. Merci de corriger avant l'échéance de demain.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_RAPPORT_PUBLICATION, CAT_RECTIFICATION_GARANTIE). Rationale: Portal publication failed with an explicit deadline tomorrow.
Raw model priority: P3; final automatic priority: P3; validation: valid; review predicted: False; review route: None.
Model reason: La publication du rapport a échoué sur le portail. Merci de corriger avant l'échéance de demain.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## B / challenge / qwen2.5:7b / CHAL-001

```json
{
  "sender": "challenge1@exemple.invalid",
  "subject": "Accord devis D700001",
  "body": "Merci de valider le devis joint; le garage attend votre accord.",
  "quoted_history": "",
  "attachment_name": "devis.pdf"
}
```

Expected P3 (CAT_DEVIS). Rationale: Provisional P3 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: False; review route: None.
Model reason: Le devis D700001 nécessite une validation immédiate pour éviter un retard dans la livraison du véhicule au client. Le garage attend l'accord pour continuer les travaux et éviter un blocage opérationnel du véhicule, ce qui pourrait avoir des conséquences négatives sur la satisfaction client et les délais de livraison.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## B / challenge / qwen2.5:7b / CHAL-003

```json
{
  "sender": "challenge3@exemple.invalid",
  "subject": "Relance devis D700003",
  "body": "Le véhicule reste bloqué au garage; merci de répondre aujourd'hui sur le devis. Plusieurs relances sont restées sans réponse.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_DEVIS, CAT_RELANCE_SUIVI). Rationale: Vehicle blocked, repeated unresolved quote reminders, and answer requested today.
Raw model priority: P2; final automatic priority: P2; validation: valid; review predicted: True; review route: None.
Model reason: Le véhicule reste bloqué au garage; merci de répondre aujourd'hui sur le devis. Plusieurs relances sont restées sans réponse.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## B / challenge / qwen2.5:7b / CHAL-006

```json
{
  "sender": "challenge6@exemple.invalid",
  "subject": "Passage véhicule D700006",
  "body": "Véhicule immobilisé; merci de prévoir une expertise dès que possible.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P2 (CAT_MISSION_EXPERTISE). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: True; review route: None.
Model reason: Véhicule immobilisé; demande d'expertise immédiate pour déterminer la cause du blocage et permettre le déplacement du véhicule. Il s'agit d'une demande urgente nécessitant une action immédiate pour éviter un blocage critique avec des conséquences potentielles sur la circulation et l'activité du client.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## B / challenge / qwen2.5:7b / CHAL-010

```json
{
  "sender": "challenge10@exemple.invalid",
  "subject": "Rapport D700010",
  "body": "Le rapport n'est toujours pas visible; corrigez la publication aujourd'hui.",
  "quoted_history": "Ancien message: rapport transmis la semaine passée.",
  "attachment_name": ""
}
```

Expected P1 (CAT_RAPPORT_PUBLICATION). Rationale: Report remains invisible and current publication correction is requested today.
Raw model priority: P3; final automatic priority: P3; validation: valid; review predicted: False; review route: None.
Model reason: Le rapport D700010 n'est toujours pas visible, ce qui nécessite une action pour corriger la publication aujourd'hui. L'historique indique que le rapport a été transmis la semaine dernière, ce qui suggère un problème de publication ou de diffusion du document.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## B / challenge / qwen2.5:7b / CHAL-012

```json
{
  "sender": "challenge12@exemple.invalid",
  "subject": "RE: facture D700012",
  "body": "Voici le nouveau devis additif à valider.",
  "quoted_history": "Ancienne facture déjà transmise.",
  "attachment_name": "devis_additif.pdf"
}
```

Expected P2 (CAT_DEVIS). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: True; review route: None.
Model reason: Le courriel contient un devis additif à valider, ce qui nécessite une action immédiate pour éviter tout retard dans le processus de validation et de suivi des coûts associés à la mission de l'expertise. L'ancienne facture mentionnée dans l'historique ne change pas la nécessité de traiter le nouveau devis additif en priorité.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it. Historical quoted urgency may have contaminated the decision.

## B / challenge / qwen2.5:7b / CHAL-022

```json
{
  "sender": "challenge22@exemple.invalid",
  "subject": "devi additif D700022",
  "body": "Bjr, devis additf joint pr accord svp.",
  "quoted_history": "",
  "attachment_name": "devis_additif.pdf"
}
```

Expected P3 (CAT_DEVIS). Rationale: Provisional P3 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: True; review route: None.
Model reason: Le courriel contient une demande de devis additif qui nécessite une action immédiate pour l'accord et la validation du devis joint. Il s'agit d'une demande urgente et critique, car elle pourrait entraîner un blocage opérationnel si non traitée rapidement. L'absence de délai explicite dans l'objet du courriel ne diminue pas la gravité de la situation, car le contexte actuel indique un risque immédi
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## B / challenge / qwen2.5:7b / CHAL-030

```json
{
  "sender": "challenge30@exemple.invalid",
  "subject": "Devis additif et facture D700030",
  "body": "Devis additif pour accord et facture provisoire pour contrôle; deux documents joints.",
  "quoted_history": "",
  "attachment_name": "devis_facture.pdf"
}
```

Expected P2 (CAT_DEVIS, CAT_FACTURE). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: True; review route: None.
Model reason: Devis additif pour accord et facture provisoire pour contrôle; deux documents joints. Risque actuel démontré: relances non résolues avec conséquence actuelle et échéance explicite (date de contrôle).
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## B / challenge / qwen2.5:14b / CHAL-006

```json
{
  "sender": "challenge6@exemple.invalid",
  "subject": "Passage véhicule D700006",
  "body": "Véhicule immobilisé; merci de prévoir une expertise dès que possible.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P2 (CAT_MISSION_EXPERTISE). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: False; review route: None.
Model reason: Le courriel demande une expertise pour un véhicule immobilisé, ce qui correspond à une nouvelle visite ou PEC. La demande est urgente car le véhicule est immobilisé et nécessite une action immédiate pour éviter des conséquences potentiellement plus graves. Aucune autre catégorie ne s'applique de manière plus appropriée dans ce contexte.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## B / challenge / mistral-nemo:latest / CHAL-003

```json
{
  "sender": "challenge3@exemple.invalid",
  "subject": "Relance devis D700003",
  "body": "Le véhicule reste bloqué au garage; merci de répondre aujourd'hui sur le devis. Plusieurs relances sont restées sans réponse.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_DEVIS, CAT_RELANCE_SUIVI). Rationale: Vehicle blocked, repeated unresolved quote reminders, and answer requested today.
Raw model priority: P3; final automatic priority: P3; validation: valid; review predicted: False; review route: None.
Model reason: Relance sur devis avec demande de réponse rapide et plusieurs relances antérieures sans réponse. Le véhicule est bloqué au garage.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## B / challenge / mistral-nemo:latest / CHAL-006

```json
{
  "sender": "challenge6@exemple.invalid",
  "subject": "Passage véhicule D700006",
  "body": "Véhicule immobilisé; merci de prévoir une expertise dès que possible.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P2 (CAT_MISSION_EXPERTISE). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: False; review route: None.
Model reason: Le véhicule est immobilisé et nécessite une expertise dès que possible.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## B / challenge / mistral-nemo:latest / CHAL-010

```json
{
  "sender": "challenge10@exemple.invalid",
  "subject": "Rapport D700010",
  "body": "Le rapport n'est toujours pas visible; corrigez la publication aujourd'hui.",
  "quoted_history": "Ancien message: rapport transmis la semaine passée.",
  "attachment_name": ""
}
```

Expected P1 (CAT_RAPPORT_PUBLICATION). Rationale: Report remains invisible and current publication correction is requested today.
Raw model priority: P4; final automatic priority: P4; validation: valid; review predicted: False; review route: None.
Model reason: Le rapport n'est toujours pas visible; corrigez la publication aujourd'hui.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## B / challenge / mistral-nemo:latest / CHAL-013

```json
{
  "sender": "challenge13@exemple.invalid",
  "subject": "Delivery failed D700013",
  "body": "SMTP 550 5.1.1: seul destinataire du rapport judiciaire prévu aujourd'hui a rejeté le message.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_INCIDENT_MESSAGERIE, CAT_JUDICIAIRE). Rationale: Only recipient of a judicial report due today rejected the message.
Raw model priority: P4; final automatic priority: P4; validation: valid; review predicted: False; review route: None.
Model reason: Le destinataire du rapport judiciaire prévu aujourd'hui a rejeté le message. Cela n'a pas de conséquences immédiates et ne nécessite pas d'action.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## C / original / qwen2.5:7b / DEV-001

```json
{
  "sender": "contact1@exemple.invalid",
  "subject": "Nouvelle mission D800001",
  "body": "Merci d'expertiser le véhicule 12345-A-49 avant réparation. Sinistre D800001.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P3 (CAT_MISSION_EXPERTISE). Rationale: Provisional P3 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: True; review route: automatic.
Model reason: Nouvelle mission d'expertise requise pour le véhicule 12345-A-49 avant réparation. Sinistre D800001.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## C / original / qwen2.5:7b / DEV-004

```json
{
  "sender": "contact4@exemple.invalid",
  "subject": "Devis initial D800004",
  "body": "Veuillez examiner le devis initial joint et nous communiquer votre accord.",
  "quoted_history": "",
  "attachment_name": "document_fictif.pdf"
}
```

Expected P3 (CAT_DEVIS). Rationale: Provisional P3 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: False; review route: automatic.
Model reason: Examen immédiat du devis initial nécessaire pour éviter un retard dans le processus de validation et de livraison des services demandés. Relance non résolue avec conséquence actuelle et échéance explicite (date de livraison).
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## C / original / qwen2.5:7b / DEV-005

```json
{
  "sender": "contact5@exemple.invalid",
  "subject": "Devis additif D800005",
  "body": "Des dommages supplémentaires sont visibles. Devis additif joint pour validation.",
  "quoted_history": "",
  "attachment_name": "document_fictif.pdf"
}
```

Expected P2 (CAT_DEVIS). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: True; review route: automatic.
Model reason: Nouveau devis additif pour validation suite à des dommages supplémentaires identifiés. Action immédiate requise pour validation et suivi des coûts supplémentaires.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## C / original / qwen2.5:7b / DEV-006

```json
{
  "sender": "contact6@exemple.invalid",
  "subject": "Devis rectifié D800006",
  "body": "Le montant du devis a été corrigé. Merci de considérer cette nouvelle version.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P3 (CAT_DEVIS). Rationale: Provisional P3 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: False; review route: automatic.
Model reason: Le montant du devis a été corrigé et une nouvelle version doit être considérée immédiatement pour éviter tout risque financier et opérationnel.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## C / original / qwen2.5:7b / DEV-015

```json
{
  "sender": "contact15@exemple.invalid",
  "subject": "Contestation technique D800015",
  "body": "Nous contestons l'évaluation des dommages. Merci de revoir votre conclusion technique.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P2 (CAT_RECLAMATION_ESCALADE). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: True; review route: automatic.
Model reason: La contestation technique est une plainte formelle et nécessite une action immédiate. Il y a un risque actuel de retard dans la résolution du problème et une échéance explicite pour une réponse. Il y a également une escalade formelle en cours avec une plainte formelle et une contestation explicite des conclusions techniques.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## C / original / qwen2.5:7b / DEV-022

```json
{
  "sender": "contact22@exemple.invalid",
  "subject": "Réforme D800022",
  "body": "Le coût de réparation dépasse la valeur estimée; merci d'étudier la réforme économique.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P2 (CAT_REFORME_ECONOMIQUE). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: True; review route: automatic.
Model reason: Le coût de réparation dépasse la valeur estimée, nécessitant une réforme économique et une rectification de la garantie. Il y a un risque actuel de non-respect de la garantie et une demande immédiate d'étude de la situation pour éviter des litiges futurs.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## C / original / qwen2.5:7b / DEV-028

```json
{
  "sender": "contact28@exemple.invalid",
  "subject": "Portail D800028",
  "body": "La publication du rapport a échoué sur le portail. Merci de corriger avant l'échéance de demain.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_RAPPORT_PUBLICATION, CAT_RECTIFICATION_GARANTIE). Rationale: Portal publication failed with an explicit deadline tomorrow.
Raw model priority: P3; final automatic priority: P3; validation: valid; review predicted: False; review route: automatic.
Model reason: La publication du rapport a échoué sur le portail. Merci de corriger avant l'échéance de demain.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## C / original / qwen2.5:14b / DEV-015

```json
{
  "sender": "contact15@exemple.invalid",
  "subject": "Contestation technique D800015",
  "body": "Nous contestons l'évaluation des dommages. Merci de revoir votre conclusion technique.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P2 (CAT_RECLAMATION_ESCALADE). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: True; review route: automatic.
Model reason: La contestation technique exprimée dans le courriel constitue une réclamation formelle nécessitant une action immédiate et une révision de la conclusion technique. Le courriel est clair et ne nécessite pas de qualification supplémentaire.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## C / original / qwen2.5:14b / DEV-022

```json
{
  "sender": "contact22@exemple.invalid",
  "subject": "Réforme D800022",
  "body": "Le coût de réparation dépasse la valeur estimée; merci d'étudier la réforme économique.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P2 (CAT_REFORME_ECONOMIQUE). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: True; review route: automatic.
Model reason: Le coût de réparation dépasse la valeur estimée; merci d'étudier la réforme économique.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## C / original / mistral-nemo:latest / DEV-028

```json
{
  "sender": "contact28@exemple.invalid",
  "subject": "Portail D800028",
  "body": "La publication du rapport a échoué sur le portail. Merci de corriger avant l'échéance de demain.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P1 (CAT_RAPPORT_PUBLICATION, CAT_RECTIFICATION_GARANTIE). Rationale: Portal publication failed with an explicit deadline tomorrow.
Raw model priority: P3; final automatic priority: P3; validation: valid; review predicted: False; review route: automatic.
Model reason: La publication du rapport a échoué sur le portail. Merci de corriger avant l'échéance de demain.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## C / challenge / qwen2.5:7b / CHAL-001

```json
{
  "sender": "challenge1@exemple.invalid",
  "subject": "Accord devis D700001",
  "body": "Merci de valider le devis joint; le garage attend votre accord.",
  "quoted_history": "",
  "attachment_name": "devis.pdf"
}
```

Expected P3 (CAT_DEVIS). Rationale: Provisional P3 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: False; review route: automatic.
Model reason: Le devis D700001 nécessite une validation immédiate pour éviter un retard dans la livraison du véhicule au client. Le garage attend l'accord pour continuer les travaux et éviter un blocage opérationnel du véhicule, ce qui pourrait avoir des conséquences négatives sur la satisfaction client et les délais de livraison.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## C / challenge / qwen2.5:7b / CHAL-006

```json
{
  "sender": "challenge6@exemple.invalid",
  "subject": "Passage véhicule D700006",
  "body": "Véhicule immobilisé; merci de prévoir une expertise dès que possible.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P2 (CAT_MISSION_EXPERTISE). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: True; review route: automatic.
Model reason: Véhicule immobilisé; demande d'expertise immédiate pour déterminer la cause du blocage et permettre le déplacement du véhicule. Il s'agit d'une demande urgente nécessitant une action immédiate pour éviter un blocage critique avec des conséquences potentielles sur la circulation et l'activité du client.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## C / challenge / qwen2.5:7b / CHAL-010

```json
{
  "sender": "challenge10@exemple.invalid",
  "subject": "Rapport D700010",
  "body": "Le rapport n'est toujours pas visible; corrigez la publication aujourd'hui.",
  "quoted_history": "Ancien message: rapport transmis la semaine passée.",
  "attachment_name": ""
}
```

Expected P1 (CAT_RAPPORT_PUBLICATION). Rationale: Report remains invisible and current publication correction is requested today.
Raw model priority: P3; final automatic priority: P3; validation: valid; review predicted: False; review route: automatic.
Model reason: Le rapport D700010 n'est toujours pas visible, ce qui nécessite une action pour corriger la publication aujourd'hui. L'historique indique que le rapport a été transmis la semaine dernière, ce qui suggère un problème de publication ou de diffusion du document.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## C / challenge / qwen2.5:7b / CHAL-012

```json
{
  "sender": "challenge12@exemple.invalid",
  "subject": "RE: facture D700012",
  "body": "Voici le nouveau devis additif à valider.",
  "quoted_history": "Ancienne facture déjà transmise.",
  "attachment_name": "devis_additif.pdf"
}
```

Expected P2 (CAT_DEVIS). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: True; review route: automatic.
Model reason: Le courriel contient un devis additif à valider, ce qui nécessite une action immédiate pour éviter tout retard dans le processus de validation et de suivi des coûts associés à la mission de l'expertise. L'ancienne facture mentionnée dans l'historique ne change pas la nécessité de traiter le nouveau devis additif en priorité.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it. Historical quoted urgency may have contaminated the decision.

## C / challenge / qwen2.5:7b / CHAL-022

```json
{
  "sender": "challenge22@exemple.invalid",
  "subject": "devi additif D700022",
  "body": "Bjr, devis additf joint pr accord svp.",
  "quoted_history": "",
  "attachment_name": "devis_additif.pdf"
}
```

Expected P3 (CAT_DEVIS). Rationale: Provisional P3 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: True; review route: automatic.
Model reason: Le courriel contient une demande de devis additif qui nécessite une action immédiate pour l'accord et la validation du devis joint. Il s'agit d'une demande urgente et critique, car elle pourrait entraîner un blocage opérationnel si non traitée rapidement. L'absence de délai explicite dans l'objet du courriel ne diminue pas la gravité de la situation, car le contexte actuel indique un risque immédi
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## C / challenge / qwen2.5:7b / CHAL-030

```json
{
  "sender": "challenge30@exemple.invalid",
  "subject": "Devis additif et facture D700030",
  "body": "Devis additif pour accord et facture provisoire pour contrôle; deux documents joints.",
  "quoted_history": "",
  "attachment_name": "devis_facture.pdf"
}
```

Expected P2 (CAT_DEVIS, CAT_FACTURE). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: True; review route: automatic.
Model reason: Devis additif pour accord et facture provisoire pour contrôle; deux documents joints. Risque actuel démontré: relances non résolues avec conséquence actuelle et échéance explicite (date de contrôle).
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## C / challenge / qwen2.5:14b / CHAL-006

```json
{
  "sender": "challenge6@exemple.invalid",
  "subject": "Passage véhicule D700006",
  "body": "Véhicule immobilisé; merci de prévoir une expertise dès que possible.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P2 (CAT_MISSION_EXPERTISE). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: False; review route: automatic.
Model reason: Le courriel demande une expertise pour un véhicule immobilisé, ce qui correspond à une nouvelle visite ou PEC. La demande est urgente car le véhicule est immobilisé et nécessite une action immédiate pour éviter des conséquences potentiellement plus graves. Aucune autre catégorie ne s'applique de manière plus appropriée dans ce contexte.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## C / challenge / mistral-nemo:latest / CHAL-006

```json
{
  "sender": "challenge6@exemple.invalid",
  "subject": "Passage véhicule D700006",
  "body": "Véhicule immobilisé; merci de prévoir une expertise dès que possible.",
  "quoted_history": "",
  "attachment_name": ""
}
```

Expected P2 (CAT_MISSION_EXPERTISE). Rationale: Provisional P2 label: this current request is not annotated as a demonstrated P1 crisis; verify with employees.
Raw model priority: P1; final automatic priority: P1; validation: valid; review predicted: False; review route: automatic.
Model reason: Le véhicule est immobilisé et nécessite une expertise dès que possible.
Matched rules: none; rule evidence: none.
Probable cause: Raw model over-prioritized a non-P1 message; the guardrail did not demote it.

## C / challenge / mistral-nemo:latest / CHAL-010

```json
{
  "sender": "challenge10@exemple.invalid",
  "subject": "Rapport D700010",
  "body": "Le rapport n'est toujours pas visible; corrigez la publication aujourd'hui.",
  "quoted_history": "Ancien message: rapport transmis la semaine passée.",
  "attachment_name": ""
}
```

Expected P1 (CAT_RAPPORT_PUBLICATION). Rationale: Report remains invisible and current publication correction is requested today.
Raw model priority: P4; final automatic priority: P4; validation: valid; review predicted: False; review route: automatic.
Model reason: Le rapport n'est toujours pas visible; corrigez la publication aujourd'hui.
Matched rules: none; rule evidence: none.
Probable cause: Raw model missed current urgency and no candidate rule corrected it.

## Phase 2 Qwen 7B false P1 on DEV-001

The original synthetic email asks for an ordinary new expertise (expected P3). Qwen 7B's simplified-schema smoke response assigned P1. The hybrid guardrail is promotion-only and preserved that raw P1; it did not create the alert. Phase 3 repeats this failure mode on additional ordinary cases, so reducing false urgency requires separate evaluation, not an automatic demotion rule.

Raw Phase 2 response:

```json
{
  "category_ids": ["CAT_MISSION_EXPERTISE"],
  "priority": "P1",
  "business_action_required": true,
  "requires_review": true,
  "reason_fr": "Nouvelle mission d'expertise requise pour le véhicule 12345-A-49 avant réparation. Sinistre D800001."
}
```
