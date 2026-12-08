# Accord des personnes enregistrées – projet MONIA

**L'accord se fait dans l'outil de collecte** (depuis la version 1.5) : la personne lit ou écoute le texte ci-dessous, coche « J'ai compris et j'accepte », puis enregistre à voix haute « Je m'appelle [son vrai prénom et son vrai nom], j'accepte que mes enregistrements soient utilisés pour le projet MONIA » (le vrai nom, depuis l'outil 1.8 : preuve d'accord plus solide). Aucun message séparé n'est nécessaire.

L'enregistrement d'accord est une donnée **PRIVÉE**, puisqu'il contient le vrai nom de la personne :
- dans le Drive, c'est le fichier `ACCORD_…wav` du dossier de la personne ;
- dans l'export, il se trouve dans `enregistrements/_accords/` ;
- il ne doit jamais être partagé.

La date et la version du texte sont gardées dans la fiche du locuteur (`accord_date`, `accord_version`). Si on change le texte, il faut changer la version dans l'outil (`VERSION_ACCORD` dans `app_collecte/outils.js`) et le texte dans `app_collecte/index.html`.

## Versions

- **accord_v2** (depuis le 2026-12-08, outil 1.6) : les enregistrements restent **privés**. Ils peuvent seulement être partagés avec des chercheurs ou des partenaires, sans nom, pour la recherche ou des outils gratuits. La voix d'une personne n'est pas utilisée pour fabriquer une voix artificielle qui lui ressemble sans un accord séparé.
- **accord_v1** (outil 1.5, et messages envoyés avant) : prévoyait une publication libre sur Internet (CC BY-NC). Les personnes qui ont donné cet accord restent couvertes. Le projet appliquera la règle la plus protectrice (v2) à **tous** les enregistrements.

## Texte de l'accord (accord_v2)

> J'accepte d'enregistrer ma voix en Waci pour le projet MONIA. J'ai compris que :
> - ces enregistrements servent à construire un traducteur gratuit entre le Waci et le français, et à faire avancer la recherche sur la langue Waci ;
> - ils sont gardés en privé par le responsable du projet : ils ne sont pas mis en libre accès sur Internet ;
> - ils pourront être partagés avec des chercheurs ou des partenaires, sans mon nom, seulement pour la recherche ou pour des outils gratuits, jamais pour les vendre ;
> - ma voix ne sera pas utilisée pour fabriquer une voix artificielle qui me ressemble, sauf si je donne un autre accord pour cela ;
> - je peux arrêter quand je veux ;
> - je peux demander que mes enregistrements ne soient plus utilisés.
>
> Votre vrai nom n'apparaîtra jamais. Seuls un code, votre sexe, votre tranche d'âge et votre région accompagnent vos enregistrements. Votre surnom reste privé chez le responsable du projet.
>
> Le traducteur construit avec ces enregistrements pourra, lui, être partagé gratuitement. Si des enregistrements ont déjà été partagés avec un chercheur, une demande de retrait vaut pour l'avenir.

## Voix artificielle

Seule la voix du porteur du projet (la voix principale) sert à la synthèse vocale. C'est son propre choix, noté dans `docs/decisions.md` le 2026-12-06.
