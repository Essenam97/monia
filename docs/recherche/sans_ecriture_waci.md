# MONIA – Construire les deux modèles SANS Waci écrit par un humain

Recherche faite le 5 décembre 2026. Suite de [etape1_recherche.md](etape1_recherche.md).
Contrainte : personne ne sait écrire le Waci. Données disponibles = phrase française (écrite, éventuellement dite) + la même phrase dite en Waci.

Conventions : chaque affirmation a un lien. « Non vérifié » = pas confirmé à la source. « Estimation » = mon calcul ou mon jugement, pas un chiffre publié.

---

## 0. En bref

| Piste | Sens | Verdict |
|---|---|---|
| **D.** Audio Waci → texte français direct | n°1 (Waci → français) | **Piste principale.** Bien documentée (fon, tamasheq). Faisable sur Colab gratuit avec de petits modèles (estimation). |
| **A.** Transcription automatique Omnilingual (`wci_Latn`) comme texte intermédiaire, puis TTS | n°2 (français → Waci), et aide pour n°1 | **Piste principale pour n°2, à tester tôt.** Précédents scientifiques réels, mais qualité de départ moyenne (CER 22,7 % publié pour le Waci). |
| **B.** Unités acoustiques discrètes (« sans texte ») | n°2 surtout | **Expérience de recherche, pas la base.** Les articles demandent des dizaines d'heures parallèles + des centaines/milliers d'heures non annotées. |
| **C.** Parole → parole direct | les deux | **Plus tard.** Ne demande pas forcément d'enregistrer le français à voix haute. |
| **Filet de sécurité** (pas une piste demandée, ajouté) | n°2 | Rejouer l'enregistrement humain de la phrase connue la plus proche. Qualité garantie sur les phrases couvertes. |

Fait nouveau confirmé : Meta publie le score de son modèle sur le Waci. Dans le fichier officiel [per_language_results_table_7B_llm_asr.csv](https://raw.githubusercontent.com/facebookresearch/omnilingual-asr/main/per_language_results_table_7B_llm_asr.csv) : ligne `wci_Latn,6.4,22.7` (en-tête `Language,Training Hours,CER`). Donc le modèle 7B a vu **6,4 h** de Waci et fait **22,7 % d'erreurs de caractères** (environ 1 lettre sur 4 à 5 fausse) sur le test de Meta. À comparer : `ewe_Latn,133.5,1.0` ; `gej_Latn,28.7,4.3` ; `fon_Latn,137.2,1.4` ; `ajg_Latn,29.5,6.5`. Le dépôt indique que ce fichier donne les CER par langue « plus training hours » ([README](https://github.com/facebookresearch/omnilingual-asr)). Ce score concerne le **modèle LLM 7B** (~17 Gio de mémoire GPU selon le README) ; les scores des petits modèles CTC sur le Waci : **non trouvés**.

---

## 1. Piste A – Transcription automatique comme « texte intermédiaire » non corrigé

### Principe (simple)
1. On fait écouter chaque enregistrement Waci à Omnilingual ASR, qui écrit ce qu'il entend en lettres latines (style éwé). Personne ne corrige.
2. Ce « Waci écrit par la machine » sert ensuite de texte :
   - sens n°2 : français écrit → (traducteur texte entraîné sur paires français / Waci-machine) → Waci-machine → (synthèse vocale entraînée sur Waci-machine + audio) → Waci parlé ;
   - sens n°1 (variante en cascade) : audio Waci → Omnilingual → Waci-machine → traducteur → français.

L'idée clé : une synthèse vocale n'a pas besoin d'une orthographe « correcte », elle a besoin que **les mêmes sons soient écrits à peu près de la même manière**. Le texte n'est jamais montré à l'utilisateur.

### Ce que dit la littérature
- **Synthèse vocale entraînée sur des transcriptions automatiques imparfaites : ça existe et ça marche en partie.**
  - Ni et al., « Unsupervised Text-to-Speech Synthesis by Unsupervised Automatic Speech Recognition », Interspeech 2022, [arXiv 2203.15796](https://arxiv.org/abs/2203.15796) : TTS entraînée sur du « pseudo-texte » produit automatiquement ; résultats « comparable performance to the supervised system in seven languages » avec environ **10 à 20 h de parole par langue** (résumé de l'article).
  - Liu et al., « Simple and Effective Unsupervised Speech Synthesis », [arXiv 2204.02524](https://arxiv.org/abs/2204.02524) (Meta/MIT) : reconnaissance non supervisée (wav2vec-U 2.0) qui étiquette l'audio, puis TTS entraînée sur ces étiquettes ; qualité jugée « similar to a supervised counterpart » par évaluation humaine (résumé). Des diapositives de cours ([UIUC ECE590](https://courses.grainger.illinois.edu/ece590sic/sp2022/ece590_unsup_tts_presentation.pdf)) rapportent que, pour l'allemand, la TTS obtenue était même plus intelligible que la reconnaissance qui l'avait étiquetée, mais que l'écart reste grand pour d'autres langues (non vérifié en détail dans l'article).
  - Limite importante : ces travaux sont sur des langues européennes bien connues ; **aucun travail trouvé** sur une langue gbe ni avec un taux d'erreur de départ de l'ordre de 20 %.
- **Hokkien taïwanais (langue sans écriture standard)** : Meta a utilisé un texte d'une langue proche (mandarin) comme cible auxiliaire et a produit des données « pseudo-étiquetées » automatiquement ([Chen et al., Findings ACL 2023](https://aclanthology.org/2023.findings-acl.307), [arXiv 2211.06474](https://arxiv.org/abs/2211.06474)). C'est la même philosophie : un texte intermédiaire imparfait mais utile.

### Outils et licences
| Outil | Rôle | Licence | Ce qu'elle autorise |
|---|---|---|---|
| [Omnilingual ASR](https://github.com/facebookresearch/omnilingual-asr) | transcription automatique `wci_Latn` | Apache 2.0 | tout usage, y compris commercial, avec mention |
| [facebook/mms-tts-ewe](https://huggingface.co/facebook/mms-tts-ewe), [mms-tts-gej](https://huggingface.co/facebook/mms-tts-gej) | point de départ de la synthèse (VITS, ~83 M paramètres) | CC-BY-NC 4.0 | non commercial, avec mention ; le modèle adapté hérite de cette licence |
| [ylacombe/finetune-hf-vits](https://github.com/ylacombe/finetune-hf-vits) | code pour adapter MMS-TTS / VITS | MIT | tout usage |
| [NLLB-200 distilled 600M](https://huggingface.co/facebook/nllb-200-distilled-600M) | traducteur texte français ↔ « Waci-machine » (en partant de l'éwé) | CC-BY-NC 4.0 | non commercial |

Le dépôt finetune-hf-vits annonce qu'un « bon » réglage peut s'obtenir en ~20 min d'entraînement avec 80 à 150 exemples ([README](https://github.com/ylacombe/finetune-hf-vits)) — mais c'est pour **changer de voix dans une langue déjà connue** du modèle, pas pour apprendre une nouvelle langue. Pour le Waci il faudra plus (estimation : plusieurs heures d'une même voix).

### Faisabilité
- Colab gratuit : adapter MMS-TTS (83 M paramètres, 1 GPU selon le README) = **faisable** (estimation). Transcrire avec Omnilingual **7B** (~17 Gio) dépasse probablement la mémoire du GPU gratuit de Colab (non vérifié) ; les modèles CTC 300M (~2 Gio) et 1B passent, mais leur score sur le Waci n'est pas publié. La transcription se fait une fois ; on pourrait louer un GPU quelques heures pour le 7B (à chiffrer avant, avec accord du porteur).
- Le texte n'a pas besoin d'être beau : il doit être **cohérent**. Risques précis :
  1. **Incohérence** : un même mot écrit de 3 façons différentes → la TTS apprend quand même (lettres → sons), mais le traducteur texte souffre davantage.
  2. **Tons** : les transcriptions de style éwé ne marquent généralement pas les tons (non vérifié pour le corpus Omnilingual Waci) ; la TTS devra deviner les tons d'après le contexte → risque de Waci « plat » ou faux.
  3. **Erreurs qui s'additionnent** dans le sens n°2 : erreur de traduction + erreur de transcription apprise + erreur de synthèse.
  4. Le Waci du Bénin du porteur peut différer de celui du corpus de Meta (origine des locuteurs non vérifiée) → le CER réel peut être pire que 22,7 %.
- Améliorations possibles sans écrire : faire transcrire **plusieurs enregistrements de la même phrase** (plusieurs locuteurs) et garder la transcription la plus fréquente/la plus proche des autres (estimation, idée non testée dans la littérature trouvée).

### Données nécessaires (estimations)
- TTS : 10–20 h par langue dans [Ni et al.](https://arxiv.org/abs/2203.15796) (chiffre publié, autre contexte). Pour MONIA : viser **5 à 10 h d'une même voix principale** pour un premier essai (estimation).
- Traducteur texte français → Waci-machine : quelques milliers de paires au minimum pour un résultat utilisable (estimation, aucune source pour ce cas).

### Verdict A
**Viable comme meilleure piste pratique pour n°2**, à tester dès le pilote (étape 3) : c'est la seule qui réutilise un modèle qui connaît déjà le Waci. Mais sa qualité finale est **incertaine** et le porteur sera le seul juge.

---

## 2. Piste B – Unités acoustiques discrètes (« textless »)

### Principe (simple)
Un modèle auto-supervisé (HuBERT, mHuBERT, XLS-R) écoute l'audio et le découpe en petits morceaux de 20 ms ; un regroupement (k-means) donne à chaque morceau un numéro (ex. 1 à 1000). Le Waci devient une suite de numéros (« unités »), une sorte d'écriture inventée par la machine. Ensuite :
- un **traducteur** apprend texte français → unités Waci ;
- un **vocodeur** (HiFi-GAN « à unités ») transforme les unités en voix.
Aucun humain n'écrit rien.

### Travaux et codes publics
| Travail | Ce qu'il montre | Données | Lien |
|---|---|---|---|
| Lee et al. 2021, S2UT | traduction parole → unités ; sans texte, résultats comparables aux systèmes avec texte (Fisher espagnol-anglais) | gros corpus | [arXiv 2107.05604](https://arxiv.org/abs/2107.05604) |
| Lee et al. 2022, « on real data » | « normaliseur » de parole entraîné avec **10 min** de données appariées → +3,2 BLEU en moyenne | VoxPopuli | [arXiv 2112.08352](https://arxiv.org/abs/2112.08352) |
| **Chen et al. 2023, Hokkien (langue non écrite)** | texte mandarin → unités hokkien (modèle « T2UT ») ; vocodeur entraîné sur **36 h** (4 locuteurs) ; données humaines ≈ **35 h** anglais→hokkien, + 1 000 h de feuilletons sous-titrés + 1 500 h de pseudo-données. **Avec les seules données humaines, anglais→hokkien : ASR-BLEU 0,4 (test) avec UnitY** ; avec les données faibles : 7,3. | [arXiv 2211.06474](https://arxiv.org/abs/2211.06474) ([version HTML](https://ar5iv.labs.arxiv.org/html/2211.06474)) |
| Diwan et al. 2024, « limited parallel data » | unités→unités avec **20 h** (en-de) ou **60 h** (en-mr, 30 h par sens) de parallèle, mais après pré-entraînement sur **~1 000 h** de parole marathi non annotée ; ASR-BLEU ≈ 8 à 10 ; 4 GPU A40 | [arXiv 2305.15405](https://arxiv.org/abs/2305.15405), code [ajd12342/textless-s2st](https://github.com/ajd12342/textless-s2st) (MIT) |
| UWSpeech (Microsoft, AAAI 2021) | parole→parole vers langue non écrite via jetons discrets (XL-VAE) | Fisher | [arXiv 2006.07926](https://arxiv.org/abs/2006.07926) |
| DUB (Findings ACL 2023) | rétro-traduction avec unités discrètes, utile en faibles ressources | MuST-C | [arXiv 2305.11411](https://arxiv.org/abs/2305.11411) |

Modèles pour extraire les unités :
- [utter-project/mHuBERT-147](https://huggingface.co/utter-project/mHuBERT-147) : 95 M paramètres, ~90 000 h, 147 langues **dont l'éwé (`ee`)** ([API](https://huggingface.co/api/models/utter-project/mHuBERT-147)) ; licence **CC-BY-NC-SA 4.0** (non commercial, et tout modèle dérivé doit garder la même licence). Article : [arXiv 2406.06371](https://arxiv.org/abs/2406.06371).
- mHuBERT de Meta (anglais/espagnol/français) + k-means 1000 + vocodeurs en/es/fr : [fairseq textless_s2st_real_data](https://github.com/facebookresearch/fairseq/blob/main/examples/speech_to_speech/docs/textless_s2st_real_data.md). Code fairseq sous [MIT](https://github.com/facebookresearch/fairseq/blob/main/LICENSE) ; **licence des poids non indiquée sur la page (non vérifié)**. Pas de vocodeur Waci, évidemment : il faudrait l'entraîner.
- [textlesslib](https://github.com/facebookresearch/textlesslib) (MIT) : outils, modèles anglais seulement.
- SeamlessM4T v2 ([fiche](https://huggingface.co/facebook/seamless-m4t-v2-large), CC-BY-NC 4.0) : sortie parole pour 35 langues seulement ; **ni éwé, ni fon** dans la table (vérifié). L'adapter pour produire de la parole Waci = travail lourd, aucun exemple public trouvé.

### Faisabilité pour MONIA
- **Texte français → unités Waci avec seulement nos données : très risqué.** Le cas le plus proche (Hokkien) donne un résultat quasi nul (0,4 ASR-BLEU) avec ~35 h de données humaines seules ; il a fallu ~1 000 h de données faibles pour atteindre 7,3. Diwan et al. montrent que 20–60 h de parallèle suffisent **à condition** d'avoir des centaines/milliers d'heures de parole de la langue (nous n'avons que le corpus Omnilingual, ~10 h estimées).
- Vocodeur Waci : quelques heures à des dizaines d'heures d'une voix (Hokkien : 36 h). Entraînable sur Colab gratuit ? **Incertain** (un HiFi-GAN demande normalement des centaines de milliers de pas ; sessions Colab limitées — non vérifié).
- Les unités contiennent aussi l'accent, la voix, le bruit : avec plusieurs locuteurs, la même phrase donne des unités différentes ; c'est pourquoi Meta ajoute un « normaliseur » (10 min de données appariées suffisent selon [arXiv 2112.08352](https://arxiv.org/abs/2112.08352)).
- Licences : mHuBERT-147 CC-BY-NC-SA (acceptable pour un projet non commercial, mais impose la même licence aux dérivés) ; codes MIT.

### Verdict B
**À garder comme expérience de recherche (comme prévu dans CLAUDE.md), pas comme base.** Petit avantage pratique : les unités peuvent servir à comparer deux enregistrements Waci entre eux (évaluation automatique sans texte).

---

## 3. Piste C – Parole → parole directe

### Principe
Un seul modèle : français parlé → Waci parlé (et inversement), sans texte au milieu. Techniquement c'est la piste B avec de la parole française en entrée (S2UT, UnitY, Translatotron).

### Ce que ça demanderait en plus
- Des enregistrements **français parlés**. Mais **pas obligatoirement par des humains** : beaucoup de travaux fabriquent la parole d'un côté par synthèse vocale (ex. Diwan et al. ont des jeux « Synth-EP-ST », « Synth-Shr-ST », [arXiv 2305.15405](https://arxiv.org/abs/2305.15405)). On peut donc générer le français parlé à partir du texte français (estimation : suffisant pour une expérience).
- Les mêmes volumes que B (dizaines d'heures parallèles + grosse quantité de parole non annotée), plus du calcul GPU.
- Dans le cas Hokkien, même avec 8 000 h minées et des données faibles, les meilleurs scores restent bas (12,5 ASR-BLEU Hokkien→anglais) ([arXiv 2211.06474](https://ar5iv.labs.arxiv.org/html/2211.06474)).

### Verdict C
**Pas maintenant.** L'architecture retenue (passer par le texte français) est plus sûre. Enregistrer le français à voix haute n'est utile que pour un **petit** sous-ensemble (voir §7).

---

## 4. Piste D – Audio Waci → texte français directement (modèle n°1)

### Principe
Le modèle écoute le Waci et écrit directement la phrase en français. C'est exactement le format de nos données (audio Waci + phrase française). Pas besoin de Waci écrit. On assemble : un **encodeur de parole** déjà pré-entraîné (qui « comprend » les sons) + un **décodeur de texte** déjà entraîné (qui « sait écrire le français »), puis on règle l'ensemble sur nos paires.

### Chiffres publiés pour des cas proches
| Corpus | Langue → français | Données | Meilleur résultat | Lien |
|---|---|---|---|---|
| FFSTC | fon → français | ~31 h, 16 447 phrases ; une partie enregistrée **exactement comme MONIA** (bénévoles lisant le français à l'écran et disant la traduction fon) | 8,96 BLEU (modèle entraîné de zéro, sans pré-entraînement) | [LREC-COLING 2024](https://aclanthology.org/2024.lrec-main.638), [HTML](https://ar5iv.labs.arxiv.org/html/2403.05488) |
| FFSTC 2 | fon → français | 61 h | bout-en-bout : **28,43 BLEU** (SAMU-XLSR + décodeur NLLB, avec augmentation) ; cascade avec transcription **humaine** : 39,60 | [IWSLT 2025](https://aclanthology.org/2025.iwslt-1.13) ; l'article Interspeech donne 26,32 pour AfriHuBERT-NLLB ([lien](https://www.isca-archive.org/interspeech_2025/kponou25_interspeech.html)) — écart entre versions, non résolu |
| IWSLT tamasheq | tamasheq → français | 17 h | 23,6 BLEU (NAVER LABS Europe, modèles pré-entraînés) | [arXiv 2306.07763](https://arxiv.org/abs/2306.07763) |

Leçons :
1. **Le pré-entraînement change tout** : 31 h sans pré-entraînement → ~9 BLEU ; 61 h avec encodeur pré-entraîné + NLLB → ~28 BLEU.
2. La cascade (transcription puis traduction) fait mieux **quand la transcription est humaine** — ce que MONIA n'aura pas. Avec la transcription automatique d'Omnilingual (CER 22,7 %), l'avantage de la cascade est **incertain**.
3. Rythme FFSTC : 16 447 phrases pour ~31 h, soit **~530 phrases par heure** d'audio (calcul à partir des chiffres publiés). 10 h ≈ 5 000 phrases ; 30 h ≈ 16 000 phrases.

### Briques possibles et licences
| Brique | Licence | Remarque |
|---|---|---|
| Encodeur Omnilingual ASR (300M/1B, a déjà vu du Waci) | Apache 2.0 | le plus prometteur sur le papier ; assemblage avec un décodeur = code à écrire (fairseq2), effort **non évalué** |
| [mHuBERT-147](https://huggingface.co/utter-project/mHuBERT-147) (contient l'éwé) | CC-BY-NC-SA 4.0 | petit (95 M), utilisé dans FFSTC 2 (« HuBERT147 ») |
| MMS-1B (encodeur) | CC-BY-NC 4.0 | gros pour Colab gratuit (estimation) |
| Décodeur NLLB-200 600M | CC-BY-NC 4.0 | utilisé dans FFSTC 2 |
| Whisper (OpenAI) | MIT (non revérifié dans cette recherche) | ne connaît pas l'éwé/fon ; sa tâche « translate » sort de l'anglais ; le forcer à écrire du français à partir du Waci = possible en théorie, **aucun résultat publié trouvé pour une langue gbe** |
| SeamlessM4T v2 | CC-BY-NC 4.0 | ni éwé ni fon en entrée ([table](https://huggingface.co/facebook/seamless-m4t-v2-large)) ; gros modèle |

### Astuce venant du Hokkien
Meta a amélioré ses modèles en ajoutant un **texte auxiliaire** (mandarin) que le modèle apprend à produire en même temps ([arXiv 2211.06474](https://arxiv.org/abs/2211.06474)). Pour MONIA, la transcription automatique Omnilingual (piste A) pourrait jouer ce rôle de cible auxiliaire (idée, **non testée**).

### Faisabilité
- Colab gratuit : mHuBERT-147 (95 M) + petit décodeur = **faisable** (estimation). Omnilingual 1B + NLLB 600M : probablement limite (estimation).
- Évaluation simple : BLEU/chrF contre la phrase française d'origine + jugement du porteur. Aucun texte Waci nécessaire.

### Verdict D
**Piste principale pour le modèle n°1.** Données (estimation fondée sur FFSTC/tamasheq) : premiers signes avec ~5 h (pilote), résultat « utilisable » plutôt vers **20–60 h**.

---

## 5. Filet de sécurité pour le sens n°2 (ajouté, simple et sûr)

Pour un traducteur oral destiné à des situations connues (santé, marché, famille…), on peut **rejouer l'enregistrement humain** de la phrase du corpus la plus proche de ce qui a été dit en français. Proximité mesurée par un modèle de « sens des phrases » comme [LaBSE](https://huggingface.co/sentence-transformers/LaBSE) (Apache 2.0, couvre le français).
- Avantage : Waci parfait sur les phrases couvertes, faisable sur téléphone, utile dès 500 phrases.
- Limite : ne traduit pas les phrases nouvelles ; doit afficher/annoncer quand la correspondance est mauvaise.
- C'est une solution d'ingénierie, pas un résultat de recherche publié pour le Waci.

---

## 6. Recommandation

1. **Modèle n°1 (Waci → français)** : piste **D** (encodeur pré-entraîné + décodeur NLLB, réglé sur nos paires). En parallèle, tester la **cascade A** (Omnilingual → Waci-machine → NLLB) et garder la meilleure.
2. **Modèle n°2 (français → Waci)** : piste **A** (traducteur français → Waci-machine + MMS-TTS éwé/mina adapté sur Waci-machine), avec le **filet de sécurité** (§5) dans l'application. Piste **B** en expérience seulement.
3. **Premier test à faire au pilote (étape 3), avant de s'engager** : transcrire 30 à 50 enregistrements du porteur avec Omnilingual ASR et lui faire réécouter une synthèse rudimentaire ; vérifier si un même mot est transcrit de façon stable. Si les transcriptions sont trop instables, la piste A s'affaiblit et il faudra envisager B ou une aide extérieure (une personne sachant écrire l'éwé, par exemple au Togo — piste hors entourage, non explorée ici).
4. Ne pas investir dans C avant d'avoir des dizaines d'heures.

---

## 7. Conséquences pour l'outil de collecte (étape 2)

| Question | Recommandation | Pourquoi |
|---|---|---|
| Enregistrer aussi la phrase française dite ? | **Non pour la majorité.** Oui seulement pour un petit lot de test (ex. 200–300 phrases, estimation), de préférence par des locuteurs béninois. Prévoir l'option dans l'outil mais désactivée par défaut. | Pas nécessaire pour A, B, D ; pour C on peut synthétiser le français. Le petit lot sert à tester Whisper sur l'accent local et une future expérience C. |
| Un ou plusieurs locuteurs par phrase ? | **Les deux, organisés** : une **voix principale** (un locuteur) enregistre le maximum de phrases (base de la synthèse, piste A/B) ; 2–3 autres locuteurs enregistrent **les mêmes** phrases sur une partie du corpus. | La TTS veut beaucoup d'une même voix (Hokkien : vocodeur 36 h, 4 locuteurs). Le modèle n°1 veut de la variété de voix. Plusieurs versions d'une phrase permettent de comparer/voter les transcriptions automatiques et donnent plusieurs traductions de référence. |
| Qualité audio | Pièce calme, même micro/téléphone pour la voix principale, pas d'écho, silence court au début et à la fin. WAV mono 16 kHz (déjà prévu ; MMS-TTS produit du 16 kHz). | La synthèse reproduit le bruit. |
| Longueur | Phrases courtes, < 15 s (Omnilingual accepte < 40 s selon son README). | Facilite tout l'entraînement. |
| Rejouer avant de valider | Le locuteur réécoute et peut refaire ; on garde toutes les prises (règle « on ne supprime jamais »). | Qualité. |
| Champ « traduction libre / mot à mot » et « hésitation » | Optionnel, une case à cocher. | Aide à filtrer. |
| Vérification orale croisée | Option : un 2e locuteur écoute l'audio Waci (sans voir le français) et dit le sens en français ; le porteur compare. | Contrôle qualité sans écrire le Waci ; donne aussi des données d'évaluation. |
| Ne PAS demander de Waci écrit | Aucun champ de saisie Waci. | Contrainte confirmée. |

---

## 8. Ce qui reste non vérifié
- Score d'Omnilingual sur le Waci pour les petits modèles CTC (300M/1B) ; seul le 7B LLM est publié (22,7 % CER).
- Pays d'origine des locuteurs Waci du corpus Omnilingual (Bénin ou Togo) ; marquage des tons dans ses transcriptions.
- Licence des poids mHuBERT/vocodeurs fairseq (page muette).
- Licence et disponibilité du jeu FFSTC.
- Possibilité de faire tenir Omnilingual 7B sur le GPU gratuit de Colab.
- Poids d'Omnilingual MT : aucune publication officielle trouvée ([article](https://arxiv.org/abs/2603.16309)) ; un commentaire de forum dit qu'ils ne sont pas publiés (non officiel).
- Aucun article trouvé sur la synthèse vocale d'une langue gbe à partir de transcriptions automatiques.
