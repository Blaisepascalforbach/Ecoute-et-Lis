# Écoute & Lis — V21 classe

Liseuse pédagogique inclusive et multilingue. Version de référence pour l’expérimentation en classe : V21, aide lexicale courte au survol, traduction volontaire du passage, lecture vocale française et personnalisation de l’affichage.

## Installation complète

Télécharger le ZIP du dépôt, puis utiliser les deux dossiers :
- [ecoute-lis-v11](./ecoute-lis-v11) : moteur V16 CTranslate2 INT8 et interface historique, port 8765. Lancer `bash Lancer.command` dans ce dossier.
- [ecoute-lis-v18](./ecoute-lis-v18) : interface V21 et passerelle classe, port 8767. Lancer `bash Lancer.command` dans un second Terminal, une fois le moteur V16 prêt.
- Ouvrir `http://127.0.0.1:8767/` dans Chrome. Voir le [guide V21 complet](./ecoute-lis-v18/README.md).

Pour un Mac déjà configuré, conserver les dossiers existants et l’environnement du moteur. Les anciens fichiers à la racine restent conservés à titre historique (V16) ; utiliser les deux dossiers ci-dessus pour la version V21.

## V22 web : assistant de compréhension (fichier `index.html` à la racine)

La version web autonome ajoute un assistant sous le texte : « Expliquer la phrase », « Mots difficiles », « Résumer le texte », « Questions sur le texte » (trois questions, correction bienveillante, indice qui relit la phrase, réponse après deux essais) et une question libre. Sur ordinateur, le texte et l’assistant sont côte à côte : l’élève lit, écoute et répond sans faire défiler la page. Sur tablette et téléphone, l’assistant est un tiroir en bas de l’écran qui laisse le texte visible. L’assistant lit à voix haute ses réponses et ses questions, avec surlignage mot à mot (bouton « Voix » pour couper), et l’élève peut répondre à voix haute avec le micro quand Chrome le permet. Chaque réponse peut aussi être réécoutée, traduite dans « Ma langue », et renvoie aux phrases du texte (« Voir la phrase 2 »).

L’assistant utilise pour l’instant l’API Gemini de Google (modèle conseillé `gemini-3.6-flash`, modifiable). L’enseignant colle une clé API créée dans Google AI Studio via « ⚙ Réglages » de l’assistant : elle est vérifiée puis enregistrée seulement dans le navigateur de cet ordinateur. Le texte et les questions des élèves sont envoyés à Google : utiliser seulement des textes non personnels, et une clé limitée (quota, restriction de site) sur un poste partagé. Sans clé ni connexion, la lecture, le surlignage et la traduction restent disponibles. Les réponses de l’IA peuvent contenir des erreurs. Le fournisseur est isolé dans l’objet `PROVIDERS` du script : on pourra ajouter Claude ou un autre service sans toucher au reste.

## Accès des élèves

GitHub conserve le code, ne fait pas tourner le moteur Python. Aucun abonnement ni Google Cloud dans la V21. Pour l’essai sur réseau local autorisé, suivre le guide V21 : lancer la passerelle avec `--classe IP_PRIVEE`, tester l’URL affichée dans le Terminal depuis un poste élève et créer un QR code pour cette URL exacte. Le jeton change à chaque lancement. Ne pas exposer le serveur à Internet. En réseau HTTP local, Chrome natif peut être indisponible : INT8 prend alors le relais. Textes non personnels et non confidentiels uniquement, après accord du responsable réseau.

## Limites

Prototype d’essai, pas un service public de production. Les onze langues et la charge simultanée restent à éprouver, et la précision lexicale et grammaticale est perfectible. Le modèle NLLB-200 est destiné à la recherche et sous licence CC-BY-NC 4.0 ; vérifier ses conditions d'utilisation avant tout déploiement. Aucun poids de modèle, clé ni document d’élève inclus.
