# Audit de sécurité n°1 – outil de collecte (version 1.8 → 1.9)

Date : 2026-12-08. Agent : securite. Périmètre : `app_collecte/` (app.js, envoi.js, outils.js, index.html,
sw.js, config.js, serveur.py) et `app_collecte/google_drive/Code.gs` (script Google déployé, adresse `/exec`
publique). Aucun test contre le vrai service Google ni contre les sites publiés : uniquement le code et de faux
services Google en local (`tests/test_code_gs.js`).

## Ce qu'un inconnu peut faire aujourd'hui

L'adresse `/exec` et la clé de projet sont lisibles dans `config.js` sur le site public. N'importe qui peut donc
envoyer des requêtes au script, qui écrit dans le Drive du porteur avec ses droits. Il ne peut **rien lire** :
le script ne renvoie jamais de contenu du Drive ni de la feuille (seulement `ok` ou un message d'erreur).

## Problèmes trouvés

### Important 1 – Remplir le Drive du porteur, y déposer n'importe quel fichier (CORRIGÉ dans le code, à redéployer)

Scénario : une personne lit `config.js`, écrit un petit programme qui envoie en boucle des « prises » de 20 Mo
avec des identifiants au hasard. Le script acceptait n'importe quel contenu (pas seulement un WAV), sans limite
de nombre. Les 15 Go gratuits du compte Google (partagés avec Gmail et Photos) se remplissent en quelques
centaines d'envois : la collecte s'arrête, les e-mails du porteur aussi. Le même moyen permet de déposer dans le
Drive du porteur des fichiers qui ne sont pas des enregistrements (programmes, images, contenus illégaux),
nommés `.wav`.

Correction (`Code.gs`) :
- seul un WAV **exactement** comme ceux de l'application est accepté (RIFF/WAVE, PCM 16 bits, mono, 16 000 Hz,
  en-tête de 44 octets, tailles cohérentes ; format inchangé depuis la version 1.1) ;
- taille maximale d'une prise : 8 Mo au lieu de 20 Mo (l'application s'arrête à 60 s, soit moins de 2 Mo) ;
- plafonds par jour (UTC), tous téléphones confondus : 3 000 prises, 1 Go, 100 nouvelles fiches locuteur.
  Réglables en haut de `Code.gs`.
- au-delà du plafond, le script répond un texte non JSON : **toutes** les versions de l'application (même les
  anciennes, déjà installées) le prennent pour une coupure de réseau, gardent tout sur le téléphone et
  réessaient 60 s plus tard. Rien n'est perdu ni renvoyé en boucle (vérifié par un test).

Limite qui reste : un inconnu peut épuiser le plafond du jour ; les vrais envois sont alors retardés (pas perdus)
jusqu'au lendemain. Le dégât maximal tombe à environ 1 Go par jour au lieu d'illimité.

### Important 2 – Fausses données dans le corpus (NON corrigé, hors de l'outil)

Scénario : la même personne crée une fiche locuteur avec `consentement = oui` et envoie de vrais WAV (bruit,
autre langue, voix d'une autre personne). Rien ne les distingue des vraies données : `entrainement/pilote.py`
garde toutes les prises actives des locuteurs « d'accord ». Les modèles seraient entraînés sur des données
fausses, et un faux fichier `ACCORD` pourrait apparaître.

Ce n'est pas réparable côté réception (impossible de savoir qui envoie sans compte ni code personnel).
Recommandation (à confier à l'agent ingenieur-entrainement) : dans le rangement et l'entraînement, ne garder que
les codes locuteurs **validés à la main par le porteur** (liste blanche des personnes qu'il a invitées et dont il
a écouté l'accord). À plus long terme : un code d'invitation par personne, donné de vive voix.

### Mineur 3 – Formules dans la feuille précédées d'espaces (CORRIGÉ par précaution)

Le script neutralisait déjà les textes commençant par `= + - @` (une formule comme `IMAGE` ou `IMPORTXML` pourrait
envoyer les surnoms vers un autre site quand le porteur ouvre la feuille). Un texte commençant par un espace, une
tabulation ou un retour à la ligne puis `=` n'était pas neutralisé. Je n'ai pas pu vérifier si Google Sheets
l'interprète comme formule ; la protection couvre maintenant ce cas.

### Mineur 4 – Avertissement de l'export dépassé (CORRIGÉ, application 1.9)

Le fichier `_accords/NE_PAS_PUBLIER.txt` de l'export ZIP disait que l'accord contient le « surnom ». Depuis la
1.8, il contient le **vrai nom**. Une personne qui manipule l'export pouvait sous-estimer la sensibilité. Texte
corrigé ; `INSTALLATION.md` aussi.

### Mineur 5 – Export ZIP partagé par messagerie

Le bouton « Partager » de l'export propose WhatsApp, e-mail, etc. Le ZIP contient le dossier `_accords` (vrais
noms). Depuis l'envoi automatique vers Drive, l'export n'est plus nécessaire pour les locuteurs. Recommandation :
demander aux locuteurs de ne pas utiliser l'export ; option possible plus tard : export sans les accords. Non
modifié (choix d'usage à faire par le porteur).

### Mineur 6 – Ancienne adresse sur le site personnel

Sur l'ancienne adresse, l'outil partage son « origine » (le même site au sens du navigateur) avec toute autre
page publiée par le compte GitHub personnel du porteur. Une telle page pourrait lire la base locale (surnoms,
voix, accords). Aucune autre page n'a été vue, mais cela n'a pas été vérifié en ligne. Recommandation : ne publier
aucune autre page GitHub Pages sur le compte personnel, et faire passer les 4 personnes actuelles sur la nouvelle
adresse de l'organisation (origine séparée) dès que possible.

### Mineur 7 – Modifier une fiche ou le statut d'une prise

Avec le code d'une personne **et** l'identifiant complet de son téléphone (8 caractères au hasard, plus de
4 milliards de possibilités), un inconnu pourrait réécrire sa fiche (surnom, consentement) ou marquer ses prises
« rejetées » (les fichiers ne sont jamais effacés). Ces identifiants ne sont publiés nulle part (vérifié dans les
dépôts locaux et leur historique). Règle à garder : ne jamais publier de nom de fichier Drive complet
(`<id>_v1_<appareil>_<n>.wav`) ni d'identifiant d'appareil complet.

## Points vérifiés sans problème

- Aucun `innerHTML` ni contenu non échappé : surnom, phrases, messages du serveur passent par `textContent`.
- Aucun script ou contenu externe (pas de CDN) ; seul envoi : l'adresse `/exec` de `config.js`.
- Service worker : ne met en cache que les fichiers du site lui-même, jamais les envois vers Google.
- Le surnom ne part que dans la requête « locuteur » ; jamais dans les noms de fichiers ni dans les CSV d'export.
- Identifiants (`code`, `appareil`, `uid`) filtrés par `motSur_` : pas de chemin dangereux dans le Drive.
- Historique git du dépôt de l'outil et du miroir de l'organisation : adresses e-mail anonymes, aucun secret
  (la clé de projet est publique par conception), aucun identifiant d'appareil.
- `serveur.py` n'écoute que sur l'ordinateur lui-même (127.0.0.1).
- `tests/`, `test.zip`, `sinus.wav` ne sont pas publiés (ignorés par git ; la publication part du dernier commit).

## Fichiers modifiés

- `app_collecte/google_drive/Code.gs` : vérification WAV, taille maximale, plafonds du jour, formules.
- `app_collecte/outils.js` : texte de `NE_PAS_PUBLIER.txt` (vrai nom).
- `app_collecte/app.js` : VERSION 1.9 ; `app_collecte/sw.js` : cache `monia-collecte-v10`.
- `app_collecte/google_drive/INSTALLATION.md` : accord avec le vrai nom, plafonds.
- `app_collecte/tests/test_code_gs.js` (23 vérifications ajoutées), `app_collecte/tests/test_outils.js` (1 ajoutée).

Tests lancés : `node tests\test_outils.js .`, `node tests\test_envoi.js`, `node tests\test_code_gs.js` : tous OK.

## Ce que le porteur doit faire (non fait)

Redéployer `Code.gs` **en gardant la même adresse** :

1. Sur le PC, ouvrez `C:\Users\HP\Desktop\MONIA\app_collecte\google_drive\Code.gs` avec le Bloc-notes.
   Faites **Ctrl + A** puis **Ctrl + C**.
2. Allez sur https://script.google.com et ouvrez le projet **MONIA**.
3. Cliquez dans le texte de `Code.gs`, faites **Ctrl + A** puis **Ctrl + V**. Cliquez sur la disquette
   **Enregistrer**.
4. En haut à droite : **Déployer** → **Gérer les déploiements**.
5. Cliquez sur le **crayon** (Modifier) du déploiement existant.
6. Dans « Version », choisissez **Nouvelle version**, puis **Déployer**. Si Google redemande l'autorisation,
   acceptez comme la première fois.
7. **Ne cliquez pas** sur « Nouveau déploiement » : cela créerait une nouvelle adresse et les téléphones
   n'enverraient plus au bon endroit.
8. Vérification : ouvrez l'adresse `/exec` dans un onglet ; vous devez voir `{"ok":true,"service":"MONIA"}`.
   Puis faites un enregistrement d'essai depuis le téléphone et vérifiez qu'il arrive dans le Drive.

Ensuite : publier l'application 1.9 (commit, puis `outils\publier_outil_org.ps1`) ; cela peut se faire avant ou
après le redéploiement, les deux versions sont compatibles.

À faire de temps en temps : regarder dans la feuille `MONIA_suivi` s'il y a des fiches ou des prises inconnues.

## Ce qui n'a pas été vérifié

- Le comportement réel de Google : octets signés de `base64Decode`, réponse texte de `ContentService`, quotas
  propres à Google, interprétation par Sheets d'un texte « espace + = ».
- Que la version déployée sur le compte Google est bien celle du fichier `Code.gs` local.
- Les sites publiés et les dépôts distants (seulement les copies locales et leur historique).
- Les réglages du compte Google et du compte GitHub (double authentification, partage du Drive et de la feuille).
- Les carnets et scripts de `entrainement/` (sauf la lecture du consentement dans `pilote.py`) : audit séparé à
  prévoir (surnom, fichiers écrits dans le Drive, archives ZIP, code téléchargé).
