# MONIA – Plus de données, et cadre légal de la collecte de voix

Recherche faite le 8 décembre 2026 par l'agent « chercheur ». Suite de [etape1_recherche.md](etape1_recherche.md) et [sans_ecriture_waci.md](sans_ecriture_waci.md).

Conventions :
- chaque affirmation a un lien ;
- « non vérifié » = je n'ai pas pu le confirmer à la source ;
- « source secondaire » = blog, cabinet d'avocats ou résumé, pas le texte officiel ;
- « estimation » = mon calcul ou mon avis, pas un chiffre publié.

**Avertissement : la partie B n'est pas un avis juridique.** Je n'ai pas pu lire directement le texte officiel du Livre V du Code du numérique : les PDF officiels ([SGG](https://sgg.gouv.bj/doc/loi-2017-20/download), [AFAPDP](https://www.afapdp.org/wp-content/uploads/2018/06/Benin-Loi-2017-20-Portant-code-du-numerique-en-Republique-du-Benin.pdf)) sont compressés et illisibles par mes outils. Les numéros d'articles viennent donc surtout de sources secondaires. Pour confirmer, il faut s'adresser à l'APDP (coordonnées au §B.1.8) ou à un juriste béninois.

---

# PARTIE A – Comment obtenir plus de données pour le Waci

## A.1 Jeux de données existants

### A.1.1 Omnilingual ASR Corpus, `wci_Latn` (Meta) – seul jeu de données Waci trouvé
- Fiche : [facebook/omnilingual-asr-corpus](https://huggingface.co/datasets/facebook/omnilingual-asr-corpus). Licence **CC-BY-4.0** : tout usage autorisé, y compris la modification (par exemple ajouter une traduction), à condition de citer la source.
- Colonnes vues dans les [données](https://datasets-server.huggingface.co/rows?dataset=facebook/omnilingual-asr-corpus&config=wci_Latn&split=train&offset=0&length=3) : `speaker_id`, `prompt` (question posée **en anglais**), `duration`, `raw_text` (transcription Waci), `iso_639_3 = wci`, `glottocode = waci1239`. **Aucune colonne pays ou région.**
- **Durée réelle** (calculée à partir des statistiques officielles du serveur Hugging Face) :
  - train : 308 extraits, durée moyenne 76,1 s, donc **environ 6,5 h**, 8 locuteurs (spk01, 02, 04, 05, 07, 09, 10, 12) ([statistiques train](https://datasets-server.huggingface.co/statistics?dataset=facebook/omnilingual-asr-corpus&config=wci_Latn&split=train)) ;
  - test : 67 extraits, moyenne 80,6 s, donc **environ 1,5 h**, 2 locuteurs (spk06, spk11) ([statistiques test](https://datasets-server.huggingface.co/statistics?dataset=facebook/omnilingual-asr-corpus&config=wci_Latn&split=test)) ;
  - dev : 95 extraits ; statistiques indisponibles (erreur du serveur) ; **environ 2 h (estimation)**.
  - **Total : environ 10 h, au moins 10 locuteurs.** Cohérent avec le tableau de Meta qui indique 6,4 h d'entraînement pour `wci_Latn` ([per_language_results_table_7B_llm_asr.csv](https://raw.githubusercontent.com/facebookresearch/omnilingual-asr/main/per_language_results_table_7B_llm_asr.csv)).
- **Pays / région des locuteurs : non trouvé.** L'article de Meta dit seulement que des « organisations locales » ont recruté et **rémunéré** des locuteurs natifs, objectif « 10 heures, 10 locuteurs par langue », et que les transcriptions n'étaient pas toujours faites par les locuteurs eux-mêmes ([arXiv 2511.09690, §3.3.3](https://arxiv.org/html/2511.09690v1)). Aucune mention du Bénin ni du Togo dans la partie lue. Le porteur peut juger lui-même en écoutant quelques extraits.
- **Valeur pour MONIA** :
  1. affiner un jour Omnilingual ASR sur le Waci (déjà vu par le modèle : gain modeste) ;
  2. **idée nouvelle (estimation)** : le porteur écoute des extraits et tape leur sens en français. On obtiendrait des **paires Waci écrit (par Meta) + français**, utiles pour entraîner le traducteur texte (NLLB) dans les deux sens. La licence CC-BY-4.0 l'autorise (en citant Meta). Effort : extraits longs (≈ 80 s), donc sans doute 10 à 15 min de travail par extrait (estimation) ; on peut commencer par 20 extraits pour tester.

### A.1.2 Langues gbe proches – parole

| Jeu | Langue | Contenu | Licence | Utilisable ? | Lien |
|---|---|---|---|---|---|
| Common Voice | **Éwé (`ee`), Mina (`gej`), Adja (`ajg`)** existent sur la plateforme ; **ni Fon, ni Waci** | phrases lues | CC0 (Mina, vu à l'étape 1) | Oui, mais faible utilité directe | [API langues Common Voice](https://commonvoice.mozilla.org/api/v1/languages), [Mina 27.0](https://mozilladatacollective.com/datasets/cmu5s953o0045nq074il2j052) |
| WAXAL (Google), configs `ewe_asr`, `ewe_tts` | Éwé | `ewe_asr` : 203 000 extraits ; `ewe_tts` : 1 520 extraits ; collecte Université du Ghana | **CC-BY-4.0** pour l'éwé | Oui | [google/WaxalNLP](https://huggingface.co/datasets/google/WaxalNLP) |
| Article du corpus éwé de l'Université du Ghana | Éwé | 1 130 h de parole, 1 937 locuteurs, 107 h transcrites (chiffres repris d'un résumé de recherche ; PDF non lisible ici, **à vérifier**) ; semble être la source de WAXAL éwé (même nombre d'extraits, 203 336) | voir WAXAL | — | [ICNLSP 2025](https://aclanthology.org/2025.icnlsp-1.32) |
| FLEURS | — | pas d'éwé, ni fon, ni Waci (vérifié à l'étape 1) | — | Non | [google/fleurs](https://huggingface.co/datasets/google/fleurs) |
| ALFFA Fongbe | Fon | parole lue | dépôt marqué **MIT**, mais rien de précis sur la partie fongbe | À confirmer | [ALFFA_PUBLIC](https://github.com/besacier/ALFFA_PUBLIC) |
| FFSTC / FFSTC 2 | Fon → français (parole + traduction) | 61 h ; publié sur Hugging Face par l'organisation **GbeBenin** (33 668 lignes, 5,66 Go) | **aucune licence indiquée** (fiche incomplète) : sans licence, tous droits réservés par défaut | **Non sans autorisation des auteurs** | [GbeBenin/FFSTC-2](https://huggingface.co/datasets/GbeBenin/FFSTC-2), [IWSLT 2025](https://aclanthology.org/2025.iwslt-1.13) |
| Eyaa-Tom (Umbaji, Lomé) | 11 langues du Togo (dont éwé ; mina dans les articles) + français à accent togolais | 1 010 extraits visibles ; accès complet sur demande | **CC-BY-NC-4.0** | Oui (non commercial) ; accès complet : écrire à contact@umbaji.org | [Umbaji/Eyaa-Tom](https://huggingface.co/datasets/Umbaji/Eyaa-Tom), [AfricaNLP 2026](https://aclanthology.org/2026.africanlp-main.28) |
| African Next Voices | — | pas de langue du Bénin/Togo trouvée (sites : Kenya, Nigeria, Afrique du Sud) | — | Non | [NTU / The Conversation](https://www.ntu.edu.sg/cas/news-events/news/detail/african-languages-for-ai--the-project-that-s-gathering-a-huge-new-dataset) |

Valeur : ces données servent surtout à un **pré-entraînement** de modèles de parole « gbe » (piste D du document `sans_ecriture_waci.md`). Pour la cascade actuelle (Omnilingual + NLLB), le gain direct est **faible** (estimation) : Omnilingual a déjà vu 133 h d'éwé et 28 h de mina.

### A.1.3 Textes éwé–français et fon–français

| Corpus | Paires | Licence | Lien |
|---|---|---|---|
| OPUS, éwé–français : **NLLB v1** | 1 039 385 paires (extraites automatiquement du web, qualité variable) | ODC-BY + « conditions de la source d'origine » | [API OPUS ee-fr](https://opus.nlpl.eu/opusapi/?source=ee&target=fr&preprocessing=moses&version=latest), [allenai/nllb](https://huggingface.co/datasets/allenai/nllb) |
| OPUS, éwé–français : **bible-uedin** | 8 004 | textes bibliques : droit d'auteur de l'éditeur ; licence **non vérifiée** | même lien API |
| OPUS, éwé–français : QED, wikimedia | 166 et 213 | non vérifiée | même lien API |
| MAFAND-MT (Masakhane) | fr-ewe : ~2 000 train / 1 400 dev / 1 560 test ; fr-fon : ~2 600 / 1 200 / 1 600 | **CC-BY-NC 4.0** | [masakhane/mafand](https://huggingface.co/datasets/masakhane/mafand) |
| FFR (fon–français) | ~160 000 fragments | licence **non trouvée** sur OPUS ; publié « en accès public » d'après l'article | [arXiv 2006.09217](https://arxiv.org/abs/2006.09217) |
| Fon French Daily Dialogues (Zenodo) | dialogues fon–français | **CC-BY-4.0** | [Zenodo 4432712](https://zenodo.org/records/4432712) |

- **Textes Waci** : seul le Nouveau Testament (Wycliffe Togo / Bénin), sous droit d'auteur ([find.bible WCIWYT](https://find.bible/bibles/WCIWYT/)) : demande d'autorisation déjà préparée. **Dictionnaire ou lexique Waci–français : non trouvé** (comme à l'étape 1).
- Valeur : NLLB a **déjà** été entraîné sur des données de ce type ; refaire un passage sur l'éwé–français avant l'affinage Waci donnerait un gain **incertain** (estimation). Priorité basse.

### A.1.4 Radios et médias
- **Aucune radio diffusant en Waci trouvée.** Seules traces : Radio Mono FM 97.7 et une radio rurale à Lalo (Mono), langue de diffusion non indiquée ([DeWorm3](https://depts.washington.edu/deworm3/wordpress/wp-content/uploads/2020/07/DeWorm3_Emission-radio-Mono-FM_2018_English_translation.pdf), [Université de Bielefeld](https://www.uni-bielefeld.de/fakultaeten/soziologie/fakultaet/arbeitsbereiche/ab6/ag_sozialanthropologie/working_paper/wp321.pdf)).
- Conditions d'usage : **non trouvées**. Une émission de radio appartient à la radio (droit d'auteur) et contient la voix de personnes qui n'ont pas donné leur accord pour l'IA. Il faudrait un accord écrit de la radio, et de toute façon ces enregistrements n'ont ni texte ni traduction.
- Valeur : **faible** pour MONIA aujourd'hui (estimation).

## A.2 Partenariats possibles

| Partenaire | Pourquoi | Statut vérifié | Lien |
|---|---|---|---|
| **Équipe GbeBenin / D. F. Kponou, E. C. Ezin, F. Laleye** (Bénin, avec Y. Estève, Avignon) | Ils ont construit FFSTC (fon → français) **avec la même méthode que MONIA** ; pourraient partager FFSTC et conseiller | Articles 2024 et 2025 ; affiliations non affichées sur la page ACL | [IWSLT 2025](https://aclanthology.org/2025.iwslt-1.13), [GbeBenin sur HF](https://huggingface.co/GbeBenin) |
| **Université d'Abomey-Calavi** : Département des Sciences du Langage et de la Communication, laboratoire **LABODYLCAL** (dir. Flavien Gbéto) | Linguistes des langues gbe (fon, ajagbe, wemegbe…) ; pourraient aider pour l'écriture du Waci | Existence confirmée (colloque 2023) ; aucune équipe TAL trouvée | [Colloque LABODYLCAL](https://uac.bj/wp-content/uploads/2023/02/2eme_colloque_rentree_scientifique_LABODYLCAL.pdf) |
| **Umbaji** (Lomé) + Université de Lomé | Données togolaises (éwé, mina), synthèse vocale ; contact public | Actif en 2026 | [Eyaa-Tom](https://huggingface.co/datasets/Umbaji/Eyaa-Tom) |
| **SIL Togo-Bénin / Wycliffe Bénin et Togo** | Auteurs du NT en Waci : texte + audio aligné possible ; connaissent l'orthographe Waci | SIL au Togo depuis 1967 et au Bénin depuis 1982 (selon un document de Wycliffe Suisse) | [Wycliffe Suisse](https://de.wycliffe.ch/wp-content/uploads/2016/06/Waaba_FR-2023.pdf), [find.bible](https://find.bible/bibles/WCIWYT/) |
| **Masakhane** | Communauté ouverte (Slack, réunions), conseils ; projet ancien de synthèse vocale à partir de Bibles audio, dont l'éwé | Plus de 3 000 membres Slack (article 2025) ; procédure d'adhésion | [masakhane-community](https://github.com/masakhane-io/masakhane-community), [Nekoto et al. 2020](https://aclanthology.org/2020.findings-emnlp.195) |
| **Lacuna Fund** (financement) | Finance des jeux de données ouverts en Afrique | **Existe encore.** Appel actuel (clos le 13 nov. 2026) : *utiliser* les jeux de données Lacuna, pas en créer. Candidats : associations, instituts de recherche, entreprises sociales – **pas les particuliers**. Données exigées **ouvertes** (incompatible avec la décision « enregistrements privés », à rediscuter si un jour). | [lacunafund.org/apply](https://lacunafund.org/apply/) |

## A.3 Augmentation de données et données synthétiques
- **Changer la vitesse** (×0,9, ×1,0, ×1,1) : technique simple qui a donné ~4,3 % d'amélioration relative sur 4 tâches de reconnaissance vocale ([Ko et al., Interspeech 2015](https://www.isca-archive.org/interspeech_2015/ko15_interspeech.html)). Gratuit, quelques lignes de code.
- **Ajouter du bruit** : corpus de bruits **MUSAN**, licence **CC BY 4.0** ([OpenSLR 17](https://www.openslr.org/17/)). Aussi **SpecAugment** (masquer des morceaux du spectre) ([arXiv 1904.08779](https://arxiv.org/abs/1904.08779)).
- Limite pour MONIA : la cascade actuelle utilise Omnilingual **sans l'entraîner** ; l'augmentation audio ne sert donc qu'au jour où l'on affine un modèle de parole (piste D, ou affinage d'Omnilingual). Elle **ne crée pas de nouveau sens** : utile pour la robustesse (bruit de marché, téléphone), pas pour le vocabulaire.
- **Rétro-traduction** (back-translation) : on fait traduire par la machine des phrases françaises vers le Waci écrit (Waci « machine »), puis on s'en sert comme paires d'entraînement supplémentaires pour le sens Waci → français ([Sennrich et al., ACL 2016](https://aclanthology.org/P16-1009)). Possible seulement quand le traducteur français → Waci écrit (modèle n°2, côté texte) existera. Gain probable mais risque d'apprendre ses propres erreurs avec si peu de données (estimation).
- Autre astuce sans coût : utiliser **les 2 à 5 transcriptions Omnilingual** d'une même phrase dite par des personnes différentes comme exemples d'entraînement séparés (déjà le cas si plusieurs locuteurs) : c'est la meilleure « augmentation » réelle.

## A.4 Recruter plus de locuteurs
- C'est le levier principal : le pilote n°2 est passé de BLEU 4,9 à 12,0 en passant de 84 à 244 phrases d'entraînement ([compte rendu](../../evaluations/2026-12-08_pilote_2_waci_vers_francais.md)).
- Méthodes (estimations, aucune source spécifique au Waci) : famille élargie, voisins, églises, associations de ressortissants du Mono, élèves et étudiants originaires d'Athiémé, Grand-Popo, Comè, Lokossa (zones Waci : **non vérifié** pour chaque commune) ; un « ambassadeur » par village qui aide les plus âgés à utiliser l'outil.
- Rémunération : Meta a **rémunéré** ses locuteurs ([arXiv 2511.09690](https://arxiv.org/html/2511.09690v1)) ; Common Voice repose sur des **bénévoles**. Aucune source trouvée sur un tarif « juste » au Bénin. Recommandation (estimation) : petit dédommagement fixe et identique pour tous (crédit téléphonique, ou somme forfaitaire par série de 50 phrases), annoncé **avant**, sans lien avec le fait d'accepter ou non (la personne peut arrêter et garder ce qui a été promis pour le travail déjà fait).
- Éthique : diversité (femmes, hommes, âges, villages, Bénin et Togo si possible), pas de pression familiale, explication orale **en Waci** de l'accord, **pas de mineurs** pour l'instant (voir B.1.6), retour à la communauté (présenter le traducteur aux personnes enregistrées, citer la communauté) ([Nekoto et al. 2020, recherche participative](https://aclanthology.org/2020.findings-emnlp.195)).

## A.5 Classement pour MONIA (rapport effort / gain, estimations)

**Court terme (dans les semaines qui viennent)**
1. **Plus de locuteurs sur les mêmes 304 phrases, puis de nouvelles phrases** : effort moyen (organisation), gain élevé, coût faible. Priorité n°1.
2. **Le porteur traduit à l'oral ou à l'écrit en français quelques extraits du corpus Omnilingual `wci_Latn`** (CC-BY-4.0) : nouvelles paires Waci écrit – français, et réponse à « ces locuteurs sont-ils du Bénin ? ». Effort moyen, gain moyen à élevé pour le traducteur texte. Tester sur 20 extraits.
3. **Augmentation vitesse + bruit (MUSAN)** au moment où l'on affine un modèle de parole : effort faible, gain modeste.

**Moyen terme (quelques mois)**
4. **Contacter l'équipe GbeBenin (FFSTC) et Umbaji** : conseils, accès FFSTC 2 et Eyaa-Tom complet. Effort faible (un message), gain moyen.
5. **Nouveau Testament audio + texte Waci** (Wycliffe/FCBH) : déjà en cours ; gain élevé **si** autorisation (≈ 1 voix, texte aligné).
6. **Rétro-traduction** une fois le modèle français → Waci écrit disponible.
7. **Masakhane / LABODYLCAL** : conseils et éventuels relecteurs de Waci écrit.
8. **Financement (Lacuna Fund ou autre)** : seulement avec une structure (association) ou un partenaire institutionnel, et en acceptant une publication ouverte : à rediscuter.

**Bas (pas maintenant)** : corpus éwé–français texte (NLLB les a déjà vus), radios (droits + pas de traduction), Common Voice éwé/mina (Omnilingual les connaît déjà).

---

# PARTIE B – Cadre légal et éthique

## B.1 Bénin

### B.1.1 Les textes
- **Loi n° 2017-20 du 20 avril 2018 portant code du numérique**, **Livre V** (articles 379 à 490 environ) sur les données personnelles ([texte officiel, SGG](https://sgg.gouv.bj/doc/loi-2017-20/download) ; découpage selon [OSIRIS](https://www.osiris.sn/Decryptage-de-la-Loi-portant-Code.html)), modifiée par la **loi n° 2020-35 du 6 janvier 2021** (qui touche surtout la composition de l'APDP, selon [OSIRIS](https://osiris.sn/Code-du-numerique-au-Benin.html)).
- L'ancienne **loi n° 2009-09** existe toujours dans les résumés (complétée par le Livre V) ([DLA Piper](https://www.dlapiperdataprotection.com/index.html?c=BJ&t=law)). Son état exact (abrogée ou non) : **non vérifié**.
- Autorité : **APDP** (Autorité de Protection des Données à caractère Personnel).

### B.1.2 La voix est-elle une donnée personnelle ? Biométrique ?
- **Donnée personnelle : oui.** Selon DLA Piper, la définition de l'article 1er du Code inclut le **son** et l'image ([DLA Piper](https://www.dlapiperdataprotection.com/index.html?c=BJ&t=law), source secondaire). Les enregistrements de MONIA sont donc des données personnelles, d'autant plus que l'enregistrement d'accord contient le vrai nom.
- **Biométrique : incertain.** La définition béninoise des « données biométriques » n'a **pas** pu être lue. Selon une source secondaire, l'**article 407** soumet à **autorisation préalable** les traitements « comportant des données biométriques » ([résultat de recherche citant le guide APDP et des commentaires](https://archive.apdp.bj/wp-content/uploads/2022/01/GUIDE-DE-MISE-EN-CONFORMITE_Pt_YD_revu.pdf), **non vérifié dans le texte**). L'APDP a un « **Formulaire de Biométrie** » ([page Procédures APDP](https://archive.apdp.bj/procedures/)). Dans de nombreuses lois (par exemple le RGPD européen), une voix n'est « biométrique » que si elle est traitée **pour reconnaître qui parle** ; MONIA ne fait pas cela. Mais rien ne confirme que l'APDP lit sa loi ainsi : **à demander à l'APDP**.
- La voix n'est pas dans la liste des données **sensibles** (origine ethnique, santé, religion, etc.) donnée par [DLA Piper](https://www.dlapiperdataprotection.com/index.html?c=BJ&t=law). Attention cependant : une **langue** peut indiquer une origine ethnique. Le fichier des locuteurs ne contient pas d'ethnie : garder cette règle.

### B.1.3 Faut-il déclarer ou demander une autorisation ?
- **Règle générale** : l'**article 405** impose, avant de commencer, une **déclaration préalable** à l'APDP pour les traitements des « organismes publics ou privés », ou l'inscription dans un registre tenu par une personne désignée ([guide APDP via résumé de recherche](https://archive.apdp.bj/wp-content/uploads/2022/01/GUIDE-DE-MISE-EN-CONFORMITE_Pt_YD_revu.pdf) ; [DLA Piper](https://www.dlapiperdataprotection.com/index.html?c=BJ&t=law)). La page officielle de l'APDP dit : « Tout responsable de traitement de données a le devoir de faire une déclaration » ([Procédures APDP](https://archive.apdp.bj/procedures/)) – **confirmé par l'APDP**.
- **Autorisation préalable** (article 407, source secondaire) pour notamment : données **biométriques** ; **transfert de données vers un État tiers** (point 6, selon [Bovo Digital, 2026](https://www.bovo-digital.tech/blog/code-du-numerique-benin-messages-whatsapp-prospection-2026)). La page APDP confirme qu'une **autorisation** est requise pour les données **sensibles**, et qu'il faut joindre un **formulaire de transfert** en cas de transfert vers un pays étranger ([Procédures APDP](https://archive.apdp.bj/procedures/)).
- **Exceptions** :
  - **usage purement personnel ou familial** : exclu du champ de la loi de 2009 (article 3) selon [DLA Piper](https://www.dlapiperdataprotection.com/index.html?c=BJ&t=law) ; une exclusion « domestique » existe aussi pour le Bénin selon la fiche de [dataprotection.africa](https://dataprotection.africa/wp-content/uploads/2019/10/Benin-Factsheet.pdf) (article non indiqué). **Mon avis (non juridique)** : MONIA ne rentre probablement **pas** dans cette exception, car on enregistre des personnes extérieures au foyer, on prévoit de partager avec des chercheurs et de diffuser un outil.
  - **recherche** : l'article 383 dispenserait certaines activités de recherche de l'obligation de **consentement** (pas des formalités), sous réserve de règles déontologiques ([DLA Piper](https://www.dlapiperdataprotection.com/index.html?c=BJ&t=law)). Sans intérêt pour MONIA, qui recueille de toute façon le consentement.
  - **dispenses de déclaration** : articles 408, 410, 411, 417 (comptabilité, paie, fournisseurs, ou présence d'un délégué à la protection des données) ([DLA Piper](https://www.dlapiperdataprotection.com/index.html?c=BJ&t=law)) : aucune ne semble couvrir MONIA (estimation).
  - **Particulier sans structure** : l'article 405 parle d'« organismes publics ou privés ». Qu'un **particulier** porteur d'un projet non commercial soit concerné : **non tranché par les sources trouvées**. À demander à l'APDP.
- **Conclusion prudente** : il est **probable** qu'une **déclaration** soit due, et **possible** qu'une **autorisation** le soit (transfert vers les serveurs Google à l'étranger ; voix éventuellement « biométrique »). **Ce n'est pas confirmé** : la seule façon de le savoir est de poser la question à l'APDP.

### B.1.4 Transfert hors du Bénin (Google Drive, Colab, chercheurs étrangers)
- Google n'a **aucun centre de données en Afrique** d'après sa liste officielle (États-Unis, Europe, Asie, Amérique du Sud) ([Google, emplacements](https://datacenters.google/locations/)). Les audios dans Google Drive et traités dans Colab sont donc **hors du Bénin**.
- Règle (source secondaire) : **article 391** : transfert autorisé seulement si l'APDP constate un niveau de protection suffisant dans le pays destinataire **et** si le responsable a obtenu son **autorisation préalable** ; **article 392** : exceptions, dont le **consentement exprès** de la personne au transfert ([Bovo Digital](https://www.bovo-digital.tech/blog/code-du-numerique-benin-messages-whatsapp-prospection-2026) ; [DLA Piper](https://www.dlapiperdataprotection.com/index.html?c=BJ&t=law) mentionne aussi des clauses contractuelles). **Non vérifié dans le texte officiel.**
- Conséquence pratique (estimation) : au minimum, **dire clairement dans l'accord** que les enregistrements sont stockés et traités sur des serveurs de Google situés hors du Bénin, et recueillir un **accord exprès** pour cela ; puis demander à l'APDP si un formulaire de transfert est quand même requis.

### B.1.5 Information des personnes, conservation, droits
- **Information obligatoire** (résumé DLA Piper, article non cité) : identité et **coordonnées du responsable**, **finalités**, **catégories de données**, **destinataires**, **droits** des personnes ([DLA Piper](https://www.dlapiperdataprotection.com/index.html?c=BJ&t=law)). Les transferts hors du pays et la durée de conservation figurent habituellement dans ce type de liste (**non vérifié** pour le Bénin).
- **Conservation** : pas plus longtemps que nécessaire (article 383) ; le registre des traitements doit indiquer les **délais d'effacement** (article 435) ([DLA Piper](https://www.dlapiperdataprotection.com/index.html?c=BJ&t=law)).
- **Droits** : accès (avec copie), retrait du consentement à tout moment, opposition, rectification et effacement (réponse sous **45 jours** selon DLA Piper), portabilité, plainte ([DLA Piper](https://www.dlapiperdataprotection.com/index.html?c=BJ&t=law)). Plainte possible auprès de l'APDP ([Procédures APDP](https://archive.apdp.bj/procedures/)).
- **Sécurité** : mesures techniques adaptées (article 426) ; violation de données à signaler « sans délai » à l'APDP (article 427) ([DLA Piper](https://www.dlapiperdataprotection.com/index.html?c=BJ&t=law)).
- **Sanctions** : jusqu'à 50 millions de FCFA (première infraction) ([DLA Piper](https://www.dlapiperdataprotection.com/index.html?c=BJ&t=law)).

### B.1.6 Mineurs
- **Article précis du Code sur le consentement des mineurs : non trouvé.** La majorité est à 18 ans dans les textes vus (ex. [politique MTN MoMo](https://www.mtn.bj/wp-content/uploads/2025/12/Politique%20de%20confidentialit%C3%A9%20MTN%20MOMO%20V3%20-%20signed.pdf) ; [Code de l'enfant, loi 2015-08](https://www.prb.org/app/uploads/2019/06/Loi-2015-08-portant-code-de-lenfant-en-Republique-du-Benin.pdf), non lu en détail).
- Recommandation (estimation) : **ne pas enregistrer de moins de 18 ans** pour l'instant. Si un jour c'est utile : accord écrit d'un parent **et** accord de l'enfant, après avis de l'APDP.

### B.1.7 Démarches concrètes auprès de l'APDP (ce qui est confirmé)
D'après la page officielle [Procédures](https://archive.apdp.bj/procedures/) :
1. Télécharger sur le site de l'APDP (ou retirer au siège) le **formulaire** de déclaration / demande d'autorisation ; si besoin, le **formulaire de transfert** et le **formulaire de biométrie**.
2. L'envoyer au **Président de l'APDP** avec une lettre (« requête ») qui décrit **la finalité** et **le public visé**.
3. Répondre aux questions éventuelles de l'APDP.
4. **Délai** : « L'APDP dispose de 2 (deux) mois pour donner suite à la requête. »
- **Coût : non indiqué** sur la page. **Formulaire en ligne : non trouvé** (le nouveau site [service.apdp.bj](https://service.apdp.bj/) ne s'affiche pas sans JavaScript ; il s'agit peut-être d'un guichet en ligne, **non vérifié**).
- Rapport annuel des traitements à envoyer avant le **30 juin** (page d'accueil de l'[archive APDP](https://archive.apdp.bj/)) : s'applique-t-il à un particulier ? **à vérifier**.

### B.1.8 Contacts
- APDP, téléphone (+229) 21 32 57 88 / 69 55 00 00, **numéro vert 150** ([Contact APDP](https://archive.apdp.bj/contact/)). L'adresse e-mail affichée (« contact@archive.apdp.bj ») semble déformée par la page d'archive : **à vérifier**. Les numéros béninois sont passés à 10 chiffres fin 2024 (ajout de « 01 ») : **non vérifié**, essayer les deux formes ou le numéro vert.

## B.2 Togo (si des locuteurs y vivent)
- **Loi n° 2019-014 du 29 octobre 2019** relative à la protection des données à caractère personnel ([Journal officiel, copie AFAPDP](https://www.afapdp.org/wp-content/uploads/2020/02/TOGO-JOS_29_10_2019-64E-ANNEE-N%C2%B026-TER.pdf)) ; autorité : **IPDCP** (Instance de Protection des Données à Caractère Personnel), créée par l'article 55, organisation fixée par le décret n° 2020-111/PR ; activités lancées à Lomé le **28 mars 2025** (selon des articles de presse : [Afrique IT News](https://afriqueitnews.com/tech-media/donnees-personnelles-togo-lance-son-bouclier-numerique-avec-lipdcp/), [allAfrica 2026](https://fr.allafrica.com/stories/202601310167.html)).
- Selon un résumé ([Droit Médias Finance](https://droitmediasfinance.com/index.php/actualites/droit-tech-fintech/54-togo-que-dit-la-loi-relative-a-la-protection-des-donnees-a-caractere-personnel), source secondaire) : déclaration préalable (article 6, récépissé en 1 mois maximum) ; **autorisation** pour les données biométriques, génétiques, de santé, pénales ; droit à l'information (article 35) ; droit d'accès (article 39).
- Site officiel de l'IPDCP et formulaire : **non trouvés**. Une presse de 2026 évoque une volonté de stocker les données des Togolais **au Togo** ([allAfrica](https://fr.allafrica.com/stories/202601310167.html)) : à surveiller.
- Question non tranchée : si une personne vivant au Togo s'enregistre via l'outil d'un particulier béninois, quelle loi s'applique ? **À demander à l'APDP et à l'IPDCP.** En attendant (estimation) : appliquer à tout le monde le même accord, complété (voir B.4).

## B.3 Éthique de la recherche
- **Comité d'éthique obligatoire ?** Au Bénin, le cadre trouvé concerne la **recherche en santé** : loi n° 2010-40 et Comité national d'éthique pour la recherche en santé (CNERS) ([loi 2010-40](https://sgg.gouv.bj/doc/loi-2010-40/download)). **Aucune obligation trouvée** pour un projet de langue, non médical, mené par un particulier. Mais un partenaire universitaire ou une revue scientifique peut **exiger** un avis éthique : à prévoir si MONIA publie un article ou s'associe à une université (à vérifier auprès de l'université concernée).
- **Bonnes pratiques** (sources : [Nekoto et al. 2020](https://aclanthology.org/2020.findings-emnlp.195), pratique de Meta [arXiv 2511.09690](https://arxiv.org/html/2511.09690v1), le reste = estimation) :
  1. consentement **éclairé** : expliquer l'accord **à voix haute en Waci**, laisser le temps de poser des questions ;
  2. **liberté** : pouvoir refuser ou arrêter sans gêne, même en famille ;
  3. **minimisation** : ne garder que ce qui sert (pas de vrai nom ailleurs que dans l'accord vocal) ;
  4. **rémunération** juste et annoncée à l'avance, ou bénévolat clairement assumé ;
  5. **retour à la communauté** : présenter le traducteur, citer les contributeurs (par leur code s'ils le souhaitent), rendre l'outil gratuit ;
  6. **sécurité** : comptes Google protégés (double authentification), partage avec des chercheurs par accord écrit (qui précise : pas de revente, pas de voix artificielle, suppression à la fin).

## B.4 Le texte accord_v2 couvre-t-il ce que la loi demande ?

Comparaison du texte ([accord_locuteur.md](../accord_locuteur.md)) avec la liste d'informations de B.1.5 (sources secondaires).

| Élément | Présent dans accord_v2 ? | Commentaire |
|---|---|---|
| Finalité | **Oui** | traducteur gratuit + recherche sur le Waci |
| Base : consentement | **Oui** | case + accord vocal |
| Destinataires | **En partie** | « chercheurs ou partenaires » mentionnés ; **Google (stockage Drive, calcul Colab) non mentionné** ; GitHub non concerné (pas d'audio) |
| **Transfert hors du Bénin** | **Non** | rien sur les serveurs Google à l'étranger, ni sur les chercheurs à l'étranger ; pas d'**accord exprès** au transfert |
| **Identité et coordonnées du responsable** | **Non** | seulement « le responsable du projet » ; aucun moyen de contact (téléphone, e-mail) |
| Catégories de données | **En partie** | code, sexe, âge, région, surnom cités ; **non dits** : l'accord vocal contient le **vrai nom**, la date, le type d'appareil |
| **Durée de conservation** | **Non** | aucune durée (ex. « jusqu'à la fin du projet, au plus tard en 20XX », ou « tant que le traducteur est maintenu ») |
| Droit d'arrêter / retirer | **Oui** | « je peux arrêter » ; « ne plus être utilisés » |
| **Droit d'accès (copie)** | **Non** | |
| **Droit de rectification** (ex. tranche d'âge erronée) | **Non** | |
| **Droit d'effacement** explicite | **En partie** | « ne plus être utilisés » ≠ effacement ; or la règle du projet est « on ne supprime jamais » → **contradiction à régler** : prévoir l'effacement sur demande de la personne (la loi prime sur la règle interne) |
| **Droit d'opposition** | **En partie** | couvert de fait par le retrait |
| **Droit de plainte auprès de l'APDP** | **Non** | |
| **Comment exercer ses droits** (à qui, délai) | **Non** | |
| **Modèles déjà entraînés** | **Non** | dire que retirer ses enregistrements n'efface pas un modèle déjà entraîné, mais qu'ils ne serviront plus aux suivants (à décider par le porteur) |
| Mineurs | **Non** | ajouter « réservé aux 18 ans et plus » ou un circuit parental |
| Mesures de sécurité | **Non** (facultatif) | une phrase suffit |
| Voix artificielle | **Oui** | bien couvert |
| Langue de l'information | **À améliorer** | texte en français ; prévoir une lecture/explication en Waci |

**Phrases à ajouter (proposition à faire valider par le porteur, puis par l'APDP si possible)** :
- « Le responsable du projet est [prénom nom ou nom du projet], joignable au [téléphone / e-mail]. »
- « Vos enregistrements sont stockés sur Google Drive et traités sur Google Colab, sur des serveurs situés hors du Bénin (Europe, États-Unis…). Ils peuvent aussi être partagés avec des chercheurs à l'étranger. J'accepte ce transfert. »
- « Ils sont gardés pendant la durée du projet MONIA et au plus tard jusqu'au [date], puis effacés ou rendus anonymes. »
- « Je peux demander une copie de mes enregistrements, corriger mes informations, ou demander leur effacement, en contactant le responsable. Réponse dans un délai de [45 jours maximum]. Je peux aussi me plaindre auprès de l'APDP (numéro vert 150). »
- « Un traducteur déjà entraîné avec mes enregistrements n'est pas modifié après mon retrait ; mes enregistrements ne serviront plus aux suivants. »
- « Je déclare avoir 18 ans ou plus. »
- Toute modification = nouvelle version **accord_v3**, à faire accepter de nouveau par les personnes déjà enregistrées.

## B.5 Ce qui est confirmé / incertain

**Confirmé par une source officielle**
- L'APDP indique que **tout responsable de traitement** doit faire une **déclaration** ; autorisation pour les données sensibles ; formulaires de **transfert** et de **biométrie** ; délai de réponse **2 mois** ([Procédures APDP](https://archive.apdp.bj/procedures/)).
- Contacts téléphoniques de l'APDP ([Contact APDP](https://archive.apdp.bj/contact/)).
- Aucun centre de données Google en Afrique ([Google](https://datacenters.google/locations/)).
- Togo : loi n° 2019-014 publiée au Journal officiel ([AFAPDP](https://www.afapdp.org/wp-content/uploads/2020/02/TOGO-JOS_29_10_2019-64E-ANNEE-N%C2%B026-TER.pdf)).

**Source secondaire seulement (à confirmer)**
- Numéros et contenu des articles 383, 391, 392, 405, 407, 408, 410, 426, 427, 435 ; inclusion du « son » dans la définition de donnée personnelle ; délai de 45 jours.

**Incertain / non trouvé**
- Un **particulier** est-il visé par l'article 405 ? L'exception « usage personnel » s'applique-t-elle ? (probablement non)
- La voix est-elle « biométrique » pour l'APDP quand on ne cherche pas à identifier la personne ?
- Le consentement exprès suffit-il pour le transfert vers Google, ou faut-il une autorisation ?
- Coût d'une déclaration ; formulaire en ligne ; règle pour les mineurs ; loi applicable aux locuteurs du Togo.

**Vers qui se tourner** : l'**APDP** (numéro vert 150, ou lettre au Président de l'APDP) pour une question écrite simple ; pour le Togo, l'**IPDCP** ; pour un avis juridique, un **avocat ou juriste béninois** spécialisé en données personnelles ; pour l'éthique, un **partenaire universitaire** (ex. UAC) si collaboration.

## B.6 Que faire (proposition)

**Obligatoire (d'après la page officielle de l'APDP, sous réserve de sa réponse)**
1. **Contacter l'APDP** (appel au 150 ou lettre) en décrivant MONIA en 5 lignes : particulier, non commercial, voix de volontaires adultes avec consentement, stockage Google hors du Bénin, partage possible avec des chercheurs. Demander : déclaration ? autorisation ? formulaire de transfert ? biométrie ? coût ?
2. Faire la **formalité** qu'elle indiquera (probablement déclaration, peut-être autorisation de transfert).
3. **Compléter l'accord** (accord_v3) avec les manques de B.4, surtout : contact du responsable, transfert hors du Bénin avec accord exprès, durée de conservation, droits d'accès/rectification/effacement, plainte APDP.
4. **Permettre l'effacement** à la demande d'une personne (adapter la règle « on ne supprime jamais », qui reste valable pour les fichiers ratés).

**Recommandé**
5. Réserver la collecte aux **18 ans et plus**.
6. Expliquer l'accord **oralement en Waci**.
7. Tenir un petit **registre** (une page) : quelles données, où, combien de temps, qui y a accès.
8. Pour tout partage avec un chercheur : **accord écrit** de réutilisation (pas de revente, pas de voix artificielle, pas de nouvelle diffusion, effacement à la fin).
9. Double authentification sur le compte Google qui reçoit les audios.
10. Envisager à terme une **association** : utile pour les financements (Lacuna Fund n'accepte pas les particuliers) et pour porter la responsabilité légale.
